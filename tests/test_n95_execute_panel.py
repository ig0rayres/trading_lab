"""N95 — Análise Google ticket columns and POST /api/timesfm/execute."""

import json
import os
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from panel_ops_data import build_panel_bundle
from panel_ops_html import _criteria_reason_pt, render_analise_google_page
from timesfm_scan import save_settings
from v4_web_dashboard import make_handler

SECRET = 'p' * 32
COLUMN_HEADER = 'Critérios (atendidos/total (não se aplicam))'


def _post_execute(url, body, *, session=None, origin=None, referer=None, bearer=None):
    headers = {'Content-Type': 'application/json'}
    if session:
        headers['Cookie'] = 'trading_lab_session=' + session
    if origin is not None:
        headers['Origin'] = origin
    if referer is not None:
        headers['Referer'] = referer
    if bearer:
        headers['Authorization'] = 'Bearer ' + bearer
    return Request(
        url,
        data=json.dumps(body).encode('utf-8'),
        headers=headers,
        method='POST',
    )


def _seed_disk(root: Path, *, stop_pct: float | None = 1.25) -> None:
    intel = root / 'intelligence'
    intel.mkdir(parents=True, exist_ok=True)
    (intel / 'timesfm_forecasts_latest.json').write_text(
        json.dumps(
            {
                'status': 'OK',
                'as_of': datetime.now(timezone.utc).isoformat(),
                'forecasts': [
                    {
                        'market': 'US_EQUITY',
                        'symbol': 'AAPL',
                        'direction': 'up',
                        'expected_move_pct': 6.0,
                        'band_pct': 2.0,
                        'last_close': 100.0,
                    },
                    {
                        'market': 'US_EQUITY',
                        'symbol': 'MSFT',
                        'direction': 'down',
                        'expected_move_pct': -6.0,
                        'band_pct': 2.0,
                        'last_close': 200.0,
                    },
                ],
            }
        ),
        encoding='utf-8',
    )
    save_settings(
        root,
        {
            'signal_source_on': False,
            'min_expected_move_pct': 1.0,
            'max_band_pct': 20.0,
            'max_symbols': None,
            'stop_pct': stop_pct,
            'min_criteria': None,
            'criteria_mode': 'contagem',
            'momentum_vote_on': False,
        },
    )
    if stop_pct is not None:
        (intel / 'operation_settings.json').write_text(
            json.dumps({'stop_pct': stop_pct, 'target_r': 2.0, 'min_reward_risk': 2.0}),
            encoding='utf-8',
        )


def _pending_glob(root: Path):
    d = root / 'webhooks' / 'pending'
    d.mkdir(parents=True, exist_ok=True)
    return d


class N95ExecutePanelHtmlTests(unittest.TestCase):
    def setUp(self):
        keep = {
            'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
            'PATH': os.environ.get('PATH', ''),
            'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
            'USD_BRL_REFERENCE': '5.0',
        }
        self._ledger = patch.dict(os.environ, keep, clear=True)
        self._ledger.start()

    def tearDown(self):
        self._ledger.stop()

    def test_criteria_reason_pt_covers_known_codes(self):
        cases = {
            'NOT_DIRECTIONAL': 'direção indefinida',
            'MARKET_NOT_PAPER': 'mercado fora do paper',
            'BELOW_MIN_MOVE': 'movimento abaixo do mínimo',
            'BAND_TOO_WIDE': 'faixa larga demais',
            'EXIT_COMPUTE_FAILED': 'não foi possível calcular a saída',
            'OK': 'elegível',
            'UNKNOWN_CODE_X': 'UNKNOWN_CODE_X',
        }
        for code, expected in cases.items():
            with self.subTest(code=code):
                self.assertEqual(_criteria_reason_pt(code), expected)

    def test_analise_google_translations_and_reload_script(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root)
            snap_path = root / 'intelligence' / 'timesfm_forecasts_latest.json'
            snap = json.loads(snap_path.read_text(encoding='utf-8'))
            snap['forecasts'].append(
                {
                    'market': 'US_EQUITY',
                    'symbol': 'FLAT',
                    'direction': 'flat',
                    'expected_move_pct': 1.0,
                    'band_pct': 2.0,
                    'last_close': 50.0,
                },
            )
            snap_path.write_text(json.dumps(snap), encoding='utf-8')
            html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('direção indefinida', html)
            self.assertNotIn('>NOT_DIRECTIONAL<', html)
            self.assertIn('<td class="mono">AAPL</td>', html)
            self.assertIn('<td>alta</td>', html)
            self.assertNotIn('<td>up</td>', html)
            script = html
            op_save = re.search(
                r'async function saveOperationSettings\(ev\)\{(.*?)\}\nasync function saveTimesfmCriteria',
                script,
                re.DOTALL,
            )
            crit_save = re.search(
                r'async function saveTimesfmCriteria\(ev\)\{(.*?)\}\nasync function saveTimesfmSettings',
                script,
                re.DOTALL,
            )
            self.assertIsNotNone(op_save)
            self.assertIsNotNone(crit_save)
            for body_fn in (op_save, crit_save):
                body = body_fn.group(1)
                self.assertRegex(
                    body,
                    r'if\(!res\.ok\)\{[^}]*return;\s*\}\s*location\.reload\(\);',
                )

    def test_eligible_ok_motivo_not_duplicated(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root)
            html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertNotIn('elegível · elegível', html)
            self.assertRegex(html, r'elegível(?! · elegível)')

    def test_suggestion_tables_show_ticket_columns_and_motivo(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root)
            bundle = build_panel_bundle(root, conn_factory=None)
            html = render_analise_google_page(bundle)
            for label in (
                'Lado',
                'Entrada',
                'SL',
                'TP',
                'R:R',
                'Quantidade',
                'Motivo',
                'Situação',
                COLUMN_HEADER,
                'Força',
                'Detalhe',
            ):
                self.assertIn(label, html)
            self.assertIn('Compra (LONG)', html)
            self.assertIn('Venda (SHORT)', html)
            reason = _criteria_reason_pt('MIN_MOVE')
            if reason:
                self.assertRegex(html, r'elegível|não elegível')
            self.assertIn('Executar ordem', html)
            self.assertIn('Na fila não é execução na corretora', html)

    def test_missing_structure_params_show_reason_and_disabled_buttons(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root, stop_pct=None)
            html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('parâmetros de estrutura não definidos', html)
            self.assertNotIn('preencha Stop (%)', html)
            self.assertIn('—', html)
            self.assertRegex(html, r'Executar ordem.*?disabled|disabled[^>]*>Executar ordem', re.DOTALL)

    def test_stop_pct_alone_does_not_enable_execute_button(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root, stop_pct=1.25)
            html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('data-symbol="AAPL"', html)
            self.assertNotIn('data-entry=', html)
            self.assertRegex(
                html,
                r'<button[^>]*disabled[^>]*title="[^"]*parâmetros de estrutura não definidos',
            )

    def test_analise_google_drops_candidatos_entrada_table(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root)
            html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertNotIn('Candidatos de entrada', html)

    def test_confirm_script_posts_symbol_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root)
            html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn("/api/timesfm/execute", html)
            self.assertIn('JSON.stringify({symbol', html.replace(' ', ''))
            for label in ('Lado', 'Entrada', 'SL', 'TP', 'Quantidade', 'R:R'):
                self.assertIn(label, html)
            self.assertTrue('confirm(' in html or '<dialog' in html.lower())


class N95ExecuteEndpointHttpTests(unittest.TestCase):
    def _server(self, root: Path, *, session='panel-secret', operator_session='panel-secret'):
        handler = make_handler(root, operator_session=operator_session)
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_port
        base = 'http://127.0.0.1:' + str(port)
        return server, thread, base, base

    def _shutdown(self, server, thread):
        server.shutdown()
        server.server_close()
        thread.join(3)

    def test_auth_and_same_host_gates(self):
        cases = [
            ('no_cookie', {}, None, None, None, 401),
            ('bearer_only', {}, 'tok' + 'x' * 20, None, None, 401),
            ('unset_session', {}, None, None, None, 401),
            ('cross_origin', {'session': 'panel-secret'}, None, 'http://evil.test', None, 403),
            ('missing_origin_referer', {'session': 'panel-secret'}, None, None, None, 403),
            ('origin_null', {'session': 'panel-secret'}, None, 'null', None, 403),
            ('cross_referer', {'session': 'panel-secret'}, None, None, 'http://evil.test', 403),
        ]
        for name, kw, bearer, bad_origin, bad_referer, code in cases:
            with self.subTest(name=name):
                with tempfile.TemporaryDirectory() as d:
                    root = Path(d)
                    _seed_disk(root)
                    _pending_glob(root)
                    op_sess = None if name == 'unset_session' else 'panel-secret'
                    env = {
                        'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                        'PATH': os.environ.get('PATH', ''),
                        'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
                        'LIVE_TRADING_ENABLED': 'false',
                        'SIGNAL_COPY_SECRET': SECRET,
                        'USD_BRL_REFERENCE': '5.0',
                        'DASHBOARD_ROOT': str(root),
                    }
                    extra = {'DASHBOARD_OPERATOR_SESSION': op_sess} if name != 'unset_session' else {}
                    with patch.dict(os.environ, {**env, **extra}, clear=True):
                        server, thread, base, origin = self._server(
                            root, operator_session=op_sess,
                        )
                        try:
                            before = len(list((root / 'webhooks' / 'pending').glob('*.json')))
                            req = _post_execute(
                                base + '/api/timesfm/execute',
                                {'symbol': 'AAPL', 'entry': '1', 'quantity': 9},
                                session=kw.get('session'),
                                bearer=bearer,
                                origin=bad_origin if bad_origin else (
                                    origin if name not in ('missing_origin_referer', 'cross_referer') else None
                                ),
                                referer=bad_referer,
                            )
                            with patch('timesfm_scan.size_with_upstream', return_value=(1, None)):
                                with self.assertRaises(HTTPError) as err:
                                    urlopen(req, timeout=5)
                            self.assertEqual(err.exception.code, code)
                            after = len(list((root / 'webhooks' / 'pending').glob('*.json')))
                            self.assertEqual(before, after)
                        finally:
                            self._shutdown(server, thread)

    def test_operation_settings_invalid_number_returns_400(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            op_path = intel / 'operation_settings.json'
            baseline = json.dumps(
                {'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0, 'risk_pct': None},
                indent=2,
            )
            op_path.write_text(baseline, encoding='utf-8')
            env = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'DASHBOARD_ROOT': str(root),
                'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            }
            with patch.dict(os.environ, env, clear=True):
                server, thread, base, origin = self._server(root)
                try:
                    req = Request(
                        base + '/api/operation/settings',
                        data=json.dumps({'target_r': None}).encode('utf-8'),
                        headers={
                            'Content-Type': 'application/json',
                            'Cookie': 'trading_lab_session=panel-secret',
                            'Origin': origin,
                        },
                        method='POST',
                    )
                    with self.assertRaises(HTTPError) as err:
                        urlopen(req, timeout=5)
                    self.assertEqual(err.exception.code, 400)
                    self.assertEqual(op_path.read_text(encoding='utf-8'), baseline)
                finally:
                    self._shutdown(server, thread)

    def test_operation_settings_invalid_utf8_returns_422(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            op_path = intel / 'operation_settings.json'
            baseline = json.dumps(
                {'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0, 'risk_pct': None},
                indent=2,
            )
            op_path.write_text(baseline, encoding='utf-8')
            env = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'DASHBOARD_ROOT': str(root),
                'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            }
            with patch.dict(os.environ, env, clear=True):
                server, thread, base, origin = self._server(root)
                try:
                    req = Request(
                        base + '/api/operation/settings',
                        data=b'\xff\xfe{"target_r": 2}',
                        headers={
                            'Content-Type': 'application/json',
                            'Cookie': 'trading_lab_session=panel-secret',
                            'Origin': origin,
                        },
                        method='POST',
                    )
                    with self.assertRaises(HTTPError) as err:
                        urlopen(req, timeout=5)
                    self.assertEqual(err.exception.code, 422)
                    self.assertEqual(op_path.read_text(encoding='utf-8'), baseline)
                finally:
                    self._shutdown(server, thread)

    def test_operation_settings_json_nan_and_infinity_return_400(self):
        cases = [b'{"target_r": NaN}', b'{"target_r": Infinity}']
        for raw in cases:
            with self.subTest(raw=raw):
                with tempfile.TemporaryDirectory() as d:
                    root = Path(d)
                    intel = root / 'intelligence'
                    intel.mkdir(parents=True, exist_ok=True)
                    op_path = intel / 'operation_settings.json'
                    baseline = json.dumps(
                        {
                            'stop_pct': 1.25,
                            'target_r': 2.0,
                            'min_reward_risk': 2.0,
                            'risk_pct': None,
                        },
                        indent=2,
                    )
                    op_path.write_text(baseline, encoding='utf-8')
                    env = {
                        'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                        'PATH': os.environ.get('PATH', ''),
                        'DASHBOARD_ROOT': str(root),
                        'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
                    }
                    with patch.dict(os.environ, env, clear=True):
                        server, thread, base, origin = self._server(root)
                        try:
                            req = Request(
                                base + '/api/operation/settings',
                                data=raw,
                                headers={
                                    'Content-Type': 'application/json',
                                    'Cookie': 'trading_lab_session=panel-secret',
                                    'Origin': origin,
                                },
                                method='POST',
                            )
                            with self.assertRaises(HTTPError) as err:
                                urlopen(req, timeout=5)
                            self.assertEqual(err.exception.code, 400)
                            self.assertEqual(op_path.read_text(encoding='utf-8'), baseline)
                        finally:
                            self._shutdown(server, thread)

    def test_operation_settings_non_object_body_returns_400_and_creates_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            op_path = intel / 'operation_settings.json'
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'stop_pct': 1.25}),
                encoding='utf-8',
            )
            env = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'DASHBOARD_ROOT': str(root),
                'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            }
            cases = [
                (json.dumps([]).encode('utf-8'), 'list', 'INVALID_BODY'),
                (json.dumps(5).encode('utf-8'), 'number', 'INVALID_BODY'),
                (json.dumps({'target_r': None}).encode('utf-8'), 'invalid_object', None),
            ]
            with patch.dict(os.environ, env, clear=True):
                server, thread, base, origin = self._server(root)
                try:
                    for raw, label, expect_code in cases:
                        with self.subTest(body=label):
                            self.assertFalse(op_path.is_file())
                            req = Request(
                                base + '/api/operation/settings',
                                data=raw,
                                headers={
                                    'Content-Type': 'application/json',
                                    'Cookie': 'trading_lab_session=panel-secret',
                                    'Origin': origin,
                                },
                                method='POST',
                            )
                            with self.assertRaises(HTTPError) as err:
                                urlopen(req, timeout=5)
                            self.assertEqual(err.exception.code, 400)
                            payload = json.loads(err.exception.read().decode('utf-8'))
                            if expect_code is not None:
                                self.assertEqual(payload.get('reject_code'), expect_code)
                            self.assertFalse(op_path.is_file())
                finally:
                    self._shutdown(server, thread)

    def test_same_origin_execute_rejects_without_structure_params(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _seed_disk(root)
            q = _pending_glob(root)
            env = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
                'LIVE_TRADING_ENABLED': 'false',
                'SIGNAL_COPY_SECRET': SECRET,
                'USD_BRL_REFERENCE': '5.0',
                'DASHBOARD_ROOT': str(root),
                'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            }
            with patch.dict(os.environ, env, clear=True):
                server, thread, base, origin = self._server(root)
                try:
                    from urllib.error import HTTPError

                    req = _post_execute(
                        base + '/api/timesfm/execute',
                        {'symbol': 'AAPL'},
                        session='panel-secret',
                        origin=origin,
                    )
                    with self.assertRaises(HTTPError) as err:
                        urlopen(req, timeout=5)
                    self.assertEqual(err.exception.code, 422)
                    payload = json.loads(err.exception.read().decode('utf-8'))
                    self.assertEqual(payload.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
                    self.assertEqual(len(list(q.glob('*.json'))), 0)
                finally:
                    self._shutdown(server, thread)

    def test_dashboard_handler_has_no_process_after_gate_b(self):
        src = (Path(__file__).resolve().parents[1] / 'src' / 'v4_web_dashboard.py').read_text(
            encoding='utf-8',
        )
        self.assertIn('/api/timesfm/execute', src)
        block = src.split('/api/timesfm/execute', 1)[-1].split('def ', 2)[0]
        self.assertNotIn('process_after_gate_b', block)
        for name in ('panel_ops_html.py', 'panel_ops_data.py'):
            text = (Path(__file__).resolve().parents[1] / 'src' / name).read_text(encoding='utf-8')
            self.assertNotIn('process_after_gate_b', text)


if __name__ == '__main__':
    unittest.main()