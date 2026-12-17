"""N95 — manual ticket through worker, defer family, Gate B paper proof."""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tradingview_worker as tvw
from gate_b_test_clock import patch_worker_gate_b_session
from market_defer import defer_signal_record, release_deferred_when_open
from timesfm_scan import save_settings


def _enqueue_manual_ticket(*args, **kwargs):
    from timesfm_scan import enqueue_manual_ticket

    return enqueue_manual_ticket(*args, **kwargs)


from n102_fixtures import apply_n102_fixtures
from tradingview_worker import process_one

SECRET = 'w' * 32
BROKER_AUTO_ENV = {
    'PAPER_SIGNAL_AUTO_ENABLED': 'true',
    'PAPER_EXECUTION_ENABLED': 'true',
    'PAPER_SIGNAL_ACCOUNT_ACK': 'I_AUTHORIZE_ALPACA_PAPER_ONLY',
}


def _env_no_ledger(root: Path, **extra) -> dict:
    env = {
        'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
        'PATH': os.environ.get('PATH', ''),
        'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
        'TV_QUEUE_DIR': str(root.parent / 'webhooks' / 'pending'),
        'DASHBOARD_ROOT': str(root),
        'LIVE_TRADING_ENABLED': 'false',
        'SIGNAL_COPY_SECRET': SECRET,
        'USD_BRL_REFERENCE': '5.0',
        'ALPACA_PAPER_TRADE': 'true',
        'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
        'ALPACA_API_KEY': 'k',
        'ALPACA_SECRET_KEY': 's',
    }
    env.update(extra)
    return env


def _seed_intel(dashboard: Path) -> Path:
    intel = dashboard / 'intelligence'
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
                    }
                ],
            }
        ),
        encoding='utf-8',
    )
    save_settings(
        dashboard,
        {
            'signal_source_on': False,
            'min_expected_move_pct': 1.0,
            'max_band_pct': 20.0,
            'max_symbols': None,
            'stop_pct': 1.25,
            'min_criteria': None,
            'criteria_mode': 'contagem',
            'momentum_vote_on': False,
        },
    )
    (intel / 'operation_settings.json').write_text(
        json.dumps({'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0}),
        encoding='utf-8',
    )
    return intel


def _size_one(_row, *, fx, load=None, dashboard_root=None):
    return 1, None


def _enqueue_manual(dashboard: Path, wh: Path) -> Path:
    from signal_copy import sign

    q = wh / 'pending'
    q.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    body = {
        'provider': 'timesfm_manual',
        'levels_source': 'timesfm_manual',
        'strategy_key': 'signal_copy',
        'signal_id': 'tfmm-AAPL-B-fixture',
        'symbol': 'AAPL',
        'side': 'buy',
        'asset_class': 'us_equity',
        'market': 'US_EQUITY',
        'sent_at_utc': now.isoformat(),
        'entry': '100.0',
        'stop': '98.75',
        'target': '102.5',
        'quantity': 1,
        'ttl_seconds': 30,
        'provider_signature': sign(
            {
                'provider': 'timesfm_manual',
                'levels_source': 'timesfm_manual',
                'strategy_key': 'signal_copy',
                'signal_id': 'tfmm-AAPL-B-fixture',
                'symbol': 'AAPL',
                'side': 'buy',
                'asset_class': 'us_equity',
                'market': 'US_EQUITY',
                'sent_at_utc': now.isoformat(),
                'entry': '100.0',
                'stop': '98.75',
                'target': '102.5',
                'quantity': 1,
                'ttl_seconds': 30,
            },
            SECRET,
        ),
    }
    path = q / 'fixture-manual.json'
    path.write_text(json.dumps(body), encoding='utf-8')
    return path


class N95ExecuteWorkerTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def _layout(self):
        tmp = Path(tempfile.mkdtemp())
        dashboard = tmp / 'dash'
        wh = tmp / 'webhooks'
        wh.mkdir()
        (wh / 'journal.jsonl').write_text('', encoding='utf-8')
        pending = wh / 'pending'
        pending.mkdir()
        tvw.BASE = pending
        _seed_intel(dashboard)
        return dashboard, wh, pending

    def test_process_one_paper_allowed_real_gate_b(self):
        dashboard, wh, pending = self._layout()
        path = _enqueue_manual(dashboard, wh)
        paper_calls = []

        def _tripwire(*_a, **_k):
            paper_calls.append(1)
            raise AssertionError('paper_run')

        env = _env_no_ledger(dashboard)
        with patch.dict(os.environ, env, clear=True):
            with patch('strategy_catalog.resolve_strategy_phase', return_value='paper_limited'):
                with patch('tradingview_worker.is_us_market_open', return_value=True):
                    with patch('tradingview_worker.broker_open_positions', return_value=[]):
                        with patch_worker_gate_b_session():
                            with patch(
                                'paper_gateway_queue.paper_run',
                                side_effect=_tripwire,
                            ):
                                result = process_one(path)
        journal = (wh / 'journal.jsonl').read_text(encoding='utf-8')
        self.assertEqual(paper_calls, [])
        self.assertEqual(result.get('orders_sent', 0), 0)
        self.assertIn('paper_allowed', journal)

    def test_without_phase_patch_fails_closed_strategy_phase_unknown(self):
        dashboard, wh, pending = self._layout()
        path = _enqueue_manual(dashboard, wh)
        env = _env_no_ledger(dashboard)
        with patch.dict(os.environ, env, clear=True):
            with patch('tradingview_worker.is_us_market_open', return_value=True):
                with patch('tradingview_worker.broker_open_positions', return_value=[]):
                    with patch_worker_gate_b_session():
                        result = process_one(path)
        self.assertEqual(result.get('orders_sent', 0), 0)
        code = result.get('reject_code') or (result.get('reasons') or [None])[0]
        self.assertEqual(code, 'STRATEGY_PHASE_UNKNOWN')

    def test_closed_market_defers_timesfm_manual_stores_stop_pct(self):
        dashboard, wh, pending = self._layout()
        path = _enqueue_manual(dashboard, wh)
        env = _env_no_ledger(dashboard)
        gate_calls = []

        def _forbidden(*_a, **_k):
            gate_calls.append(1)

        with patch.dict(os.environ, env, clear=True):
            with patch('tradingview_worker.is_us_market_open', return_value=False):
                with patch('tradingview_worker.process_after_gate_b', side_effect=_forbidden):
                    result = process_one(path)
        self.assertEqual(gate_calls, [])
        self.assertEqual(result['status'], 'DEFERRED_UNTIL_OPEN')
        defer_path = pending.parent / 'deferred' / (path.stem + '.json')
        self.assertTrue(defer_path.is_file())
        stored = json.loads(defer_path.read_text(encoding='utf-8'))
        self.assertEqual(stored.get('provider'), 'timesfm_manual')
        self.assertIsNotNone(stored.get('stop_pct'))

    def test_deferred_manual_reissues_at_fresh_price(self):
        secret = SECRET
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
            'USD_BRL_REFERENCE': '5',
            'SIGNAL_COPY_SECRET': secret,
        }
        signal = {
            'provider': 'timesfm_manual',
            'signal_id': 'tfmm-AAPL-B-defer',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': '2026-10-28T14:00:00+00:00',
            'entry': '100',
            'stop': '98.75',
            'target': '102.5',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
            'levels_source': 'timesfm_manual',
        }
        with tempfile.TemporaryDirectory() as d:
            queue = Path(d) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'm1', signal, stop_pct=1.25)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(188.0, None)):
                    with patch('market_defer._resize_qty', return_value=(1, None)):
                        outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'discarded')
            self.assertEqual(outcomes[0]['reason'], 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(list(queue.glob('*.json')), [])

    def test_kill_switch_rejects_without_broker(self):
        dashboard, wh, pending = self._layout()
        path = _enqueue_manual(dashboard, wh)
        env = _env_no_ledger(dashboard, TRADING_LAB_KILL_SWITCH='true')
        trips: list[int] = []

        with patch.dict(os.environ, env, clear=True):
            with patch('tradingview_worker.is_us_market_open', return_value=True):
                with patch('tradingview_worker.broker_open_positions', return_value=[]):
                    with patch_worker_gate_b_session():
                        with patch(
                            'paper_gateway_queue.paper_run',
                            side_effect=lambda *_a, **_k: trips.append(1),
                        ):
                            result = process_one(path)
        self.assertEqual(trips, [])
        self.assertEqual(result.get('orders_sent', 0), 0)
        reasons = result.get('reasons') or []
        self.assertTrue('KILL_SWITCH' in reasons or result.get('reject_code') == 'KILL_SWITCH')

    def test_demo_off_with_broker_auto_flags_no_paper_run(self):
        dashboard, wh, pending = self._layout()
        path = _enqueue_manual(dashboard, wh)
        env = _env_no_ledger(dashboard, **BROKER_AUTO_ENV)
        trips = []

        with patch.dict(os.environ, env, clear=True):
            with patch('strategy_catalog.resolve_strategy_phase', return_value='paper_limited'):
                with patch('tradingview_worker.is_us_market_open', return_value=True):
                    with patch('tradingview_worker.broker_open_positions', return_value=[]):
                        with patch_worker_gate_b_session():
                            with patch(
                                'paper_gateway_queue.paper_run',
                                side_effect=lambda *_: trips.append(1),
                            ):
                                result = process_one(path)
        self.assertEqual(trips, [])
        self.assertEqual(result.get('orders_sent', 0), 0)
        self.assertIn(
            'DEMO_OPERATION_OFF',
            result.get('reasons') or [result.get('reject_code')],
        )

    def test_panel_modules_untouched_no_gateway_import(self):
        repo = Path(__file__).resolve().parents[1] / 'src'
        for name in ('panel_ops_html.py', 'panel_ops_data.py', 'v4_web_dashboard.py'):
            text = (repo / name).read_text(encoding='utf-8')
            self.assertNotIn('process_after_gate_b', text)


if __name__ == '__main__':
    unittest.main()