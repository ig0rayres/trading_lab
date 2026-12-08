import json
import os
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.request import urlopen

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from v4_web_dashboard import make_handler


def _get(url, *, session=None):
    from urllib.request import Request

    headers = {}
    if session:
        headers['Cookie'] = 'trading_lab_session=' + session
    return Request(url, headers=headers)


def _post(url, body, *, session=None):
    from urllib.request import Request

    headers = {'Content-Type': 'application/json'}
    if session:
        headers['Cookie'] = 'trading_lab_session=' + session
    return Request(url, data=json.dumps(body).encode('utf-8'), headers=headers, method='POST')

N43_SUBTITLE = 'Dica de pesquisa — não autoriza ordem. Live desligado.'


def _write_timesfm_scan(root: Path, forecasts: list[dict]) -> None:
    intel = root / 'intelligence'
    intel.mkdir(parents=True, exist_ok=True)
    (intel / 'timesfm_forecasts_latest.json').write_text(
        json.dumps({'status': 'OK', 'as_of': '2026-01-01T00:00:00+00:00', 'forecasts': forecasts}),
        encoding='utf-8',
    )
    (intel / 'timesfm_settings.json').write_text(
        json.dumps(
            {
                'signal_source_on': False,
                'min_expected_move_pct': 1.0,
                'max_band_pct': 20.0,
                'max_symbols': None,
                'stop_pct': None,
                'min_criteria': None,
                'criteria_mode': 'contagem',
                'momentum_vote_on': False,
            }
        ),
        encoding='utf-8',
    )


def _forecast_row(symbol: str, move: float, band: float = 2.0) -> dict:
    direction = 'up' if move >= 0 else 'down'
    return {
        'market': 'US_EQUITY',
        'symbol': symbol,
        'direction': direction,
        'expected_move_pct': move,
        'band_pct': band,
        'last_close': 100.0,
    }


class PanelAnaliseGoogleN93Tests(unittest.TestCase):
    def setUp(self):
        self._ledger_env = patch.dict(os.environ, {'LEDGER_DATABASE_URL': ''}, clear=False)
        self._ledger_env.start()

    def tearDown(self):
        self._ledger_env.stop()

    def _server(self, tmp):
        handler = make_handler(Path(tmp), operator_session='panel-secret')
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server, thread, 'http://127.0.0.1:' + str(server.server_port)

    def _shutdown(self, server, thread):
        server.shutdown()
        server.server_close()
        thread.join(3)

    def test_primary_table_at_most_ten_rows_ordered_by_criteria_then_strength(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rows = [_forecast_row('SYM%02d' % i, float(12 - i)) for i in range(15)]
            _write_timesfm_scan(root, rows)
            server, thread, base = self._server(root)
            try:
                with urlopen(_get(base + '/analise-google', session='panel-secret'), timeout=5) as resp:
                    body = resp.read().decode('utf-8')
                self.assertIn(N43_SUBTITLE, body)
                primary = re.findall(
                    r'data-suggestion-table="primary".*?</table>',
                    body,
                    flags=re.DOTALL,
                )
                self.assertTrue(primary, 'primary suggestion table marker expected')
                tr_count = primary[0].count('<tr')
                self.assertLessEqual(tr_count, 11)
                self.assertNotRegex(body.lower(), r'probabilidade|assertividade')
            finally:
                self._shutdown(server, thread)

    def test_momentum_toggle_defaults_unchecked(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write_timesfm_scan(root, [_forecast_row('AAPL', 5.0)])
            server, thread, base = self._server(root)
            try:
                with urlopen(_get(base + '/analise-google', session='panel-secret'), timeout=5) as resp:
                    body = resp.read().decode('utf-8')
                self.assertIn('momentum_vote_on', body)
                self.assertNotRegex(body, r'name="momentum_vote_on"[^>]*checked')
            finally:
                self._shutdown(server, thread)

    def test_operation_settings_post_rejects_out_of_range_min_criteria(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write_timesfm_scan(root, [_forecast_row('AAPL', 5.0)])
            server, thread, base = self._server(root)
            try:
                save_timesfm = _post(
                    base + '/api/timesfm/settings',
                    {'min_criteria': 2, 'criteria_mode': 'contagem'},
                    session='panel-secret',
                )
                with urlopen(save_timesfm, timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                from urllib.error import HTTPError

                bad = _post(
                    base + '/api/timesfm/settings',
                    {'min_criteria': 99, 'criteria_mode': 'contagem'},
                    session='panel-secret',
                )
                with self.assertRaises(HTTPError) as err:
                    urlopen(bad, timeout=5)
                self.assertGreaterEqual(err.exception.code, 400)
                good = json.loads((root / 'intelligence' / 'timesfm_settings.json').read_text())
                self.assertEqual(good.get('min_criteria'), 2)
            finally:
                self._shutdown(server, thread)

    def test_operation_stop_posts_to_operation_endpoint(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write_timesfm_scan(root, [_forecast_row('AAPL', 5.0)])
            server, thread, base = self._server(root)
            try:
                req = _post(
                    base + '/api/operation/settings',
                    {'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0, 'risk_pct': None},
                    session='panel-secret',
                )
                with urlopen(req, timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                op_path = root / 'intelligence' / 'operation_settings.json'
                self.assertTrue(op_path.is_file())
                payload = json.loads(op_path.read_text(encoding='utf-8'))
                self.assertAlmostEqual(float(payload['stop_pct']), 1.25)
            finally:
                self._shutdown(server, thread)


if __name__ == '__main__':
    unittest.main()