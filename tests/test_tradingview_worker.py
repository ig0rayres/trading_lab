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

from signal_copy import sign
from gate_b_test_clock import patch_worker_gate_b_session
from n102_fixtures import apply_n102_fixtures
from tradingview_worker import BASE, process_one


class TradingviewWorkerDeferTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.queue = Path(self.tmp.name) / 'pending'
        self.queue.mkdir(parents=True)
        self.env_patch = patch.dict(
            os.environ,
            {
                'TV_QUEUE_DIR': str(self.queue),
                'LIVE_TRADING_ENABLED': 'false',
                'SIGNAL_COPY_SECRET': 'w' * 32,
                'USD_BRL_REFERENCE': '5',
                'ALPACA_PAPER_TRADE': 'true',
                'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
                'ALPACA_API_KEY': 'k',
                'ALPACA_SECRET_KEY': 's',
                'UPSTREAM_DIR': os.environ.get(
                    'UPSTREAM_DIR',
                    '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
                ),
                'DASHBOARD_ROOT': os.environ.get('DASHBOARD_ROOT', '/tmp/tv-worker-dashboard'),
            },
            clear=False,
        )
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        import tradingview_worker as tw

        tw.BASE = self.queue

    def _signed(self, **overrides):
        body = {
            'provider': 'tv',
            'signal_id': 'worker-sig-123456',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': datetime.now(timezone.utc).isoformat(),
            'entry': '100',
            'stop': '99',
            'target': '102',
            'quantity': 1,
            'ttl_seconds': 30,
        }
        body.update(overrides)
        body['provider_signature'] = sign(body, os.environ['SIGNAL_COPY_SECRET'])
        path = self.queue / 'one.json'
        path.write_text(json.dumps(body), encoding='utf-8')
        return path

    def test_closed_market_defers_without_gate_b(self):
        path = self._signed()
        posts: list[str] = []

        def forbidden_post(*_a, **_k):
            posts.append('post')
            return {'status': 'PAPER_SUBMITTED', 'orders_sent': 1}

        with patch('tradingview_worker.is_us_market_open', return_value=False):
            with patch('tradingview_worker.process_after_gate_b', side_effect=forbidden_post) as gate:
                result = process_one(path)
        gate.assert_not_called()
        self.assertEqual(posts, [])
        self.assertEqual(result['status'], 'DEFERRED_UNTIL_OPEN')
        self.assertEqual(result['orders_sent'], 0)
        defer = self.queue.parent / 'deferred' / 'one.json'
        self.assertTrue(defer.is_file())

    def test_open_market_calls_gate_b(self):
        path = self._signed()
        with patch_worker_gate_b_session():
            with patch('tradingview_worker.is_us_market_open', return_value=True):
                with patch(
                    'tradingview_worker.process_after_gate_b',
                    return_value={'status': 'BLOCKED', 'reasons': ['RISK'], 'orders_sent': 0},
                ) as gate:
                    process_one(path)
        gate.assert_called_once()

    def test_criteria_exception_fail_open_without_minimum(self):
        path = self._signed()
        with patch_worker_gate_b_session():
            with patch('tradingview_worker.is_us_market_open', return_value=True):
                with patch(
                    'timesfm_scan.load_snapshot',
                    side_effect=RuntimeError('criteria-boom'),
                ):
                    with patch(
                        'tradingview_worker.process_after_gate_b',
                        return_value={'status': 'QUEUED', 'orders_sent': 0},
                    ) as gate:
                        result = process_one(path)
        gate.assert_called_once()
        self.assertNotEqual(result.get('reasons'), ['TIMESFM_CRITERIA_UNAVAILABLE'])

    def test_criteria_exception_rejects_when_minimum_armed(self):
        import timesfm_scan as scan

        path = self._signed()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scan.save_settings(root, {'min_criteria': 2, 'criteria_mode': 'contagem'})
            with patch.dict(os.environ, {'DASHBOARD_ROOT': str(root)}, clear=False):
                with patch('tradingview_worker.is_us_market_open', return_value=True):
                    with patch(
                        'timesfm_criteria.evaluate_signal_criteria',
                        side_effect=RuntimeError('criteria-boom'),
                    ):
                        with patch('tradingview_worker.process_after_gate_b') as gate:
                            result = process_one(path)
        gate.assert_not_called()
        self.assertEqual(result.get('reasons'), ['TIMESFM_CRITERIA_UNAVAILABLE'])

    def test_main_continues_when_deferred_release_raises(self):
        import io
        import contextlib
        import tradingview_worker as tw

        path = self._signed()
        calls: list[str] = []

        def track_process(p):
            calls.append(p.name)
            return {'status': 'BLOCKED', 'reasons': ['TEST'], 'orders_sent': 0}

        ns = type('Args', (), {'once': True})()
        with patch.object(tw, 'release_deferred_when_open', side_effect=RuntimeError('boom')):
            with patch.object(tw, 'process_one', side_effect=track_process):
                with patch.object(tw.argparse, 'ArgumentParser') as mock_ap:
                    mock_ap.return_value.parse_args.return_value = ns
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        tw.main()
        self.assertEqual(calls, ['one.json'])
        journal = (self.queue.parent / 'journal.jsonl').read_text(encoding='utf-8')
        self.assertIn('DEFERRED_RELEASE_ERROR', journal)
        out = json.loads(buf.getvalue().strip().splitlines()[-1])
        self.assertEqual(out.get('deferred_release_error'), 'RuntimeError')


if __name__ == '__main__':
    unittest.main()