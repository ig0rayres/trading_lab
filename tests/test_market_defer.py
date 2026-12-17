import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

_tests_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(_tests_dir.parent / 'src'))
sys.path.insert(0, str(_tests_dir))

from n102_fixtures import apply_n102_fixtures
from market_defer import (
    defer_signal_record,
    deferred_dir,
    entry_still_valid,
    is_us_market_open,
    release_deferred_when_open,
)
from signal_copy import sign, validate
from paper_audit import amount


class MarketDeferTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_entry_geometry_long(self):
        sig = {'side': 'buy', 'stop': '99', 'target': '102'}
        self.assertIsNone(entry_still_valid(sig, 100.0))
        self.assertEqual(entry_still_valid(sig, 98.0), 'STOP_BREACHED')
        self.assertEqual(entry_still_valid(sig, 103.0), 'TARGET_ALREADY_HIT')

    def test_entry_geometry_short(self):
        sig = {'side': 'sell', 'stop': '102', 'target': '96'}
        self.assertIsNone(entry_still_valid(sig, 100.0))
        self.assertEqual(entry_still_valid(sig, 103.0), 'STOP_BREACHED')
        self.assertEqual(entry_still_valid(sig, 95.0), 'TARGET_ALREADY_HIT')

    def test_defer_writes_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            sig = {'symbol': 'AAPL', 'side': 'buy', 'signal_id': 's1'}
            out = defer_signal_record(queue, 'file1', sig)
            self.assertEqual(out['status'], 'DEFERRED_UNTIL_OPEN')
            path = deferred_dir(queue) / 'file1.json'
            self.assertTrue(path.is_file())

    def test_release_reissues_with_fresh_ttl(self):
        secret = 'z' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
            'USD_BRL_REFERENCE': '5',
            'SIGNAL_COPY_SECRET': secret,
        }
        old_time = datetime.now(timezone.utc) - __import__('datetime').timedelta(minutes=5)
        signal = {
            'provider': 'tv',
            'signal_id': 'sig-old-123456',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': old_time.isoformat(),
            'entry': '100',
            'stop': '99',
            'target': '104',
            'quantity': 1,
            'ttl_seconds': 30,
        }
        signal['provider_signature'] = sign(signal, secret)
        self.assertIn('EXPIRED_OR_FUTURE_SIGNAL', validate(signal, secret, amount('5')))
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'old1', signal)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(100.5, None)):
                    with patch('market_defer._resize_qty', return_value=(1, None)):
                        outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'released')
            pending = list(queue.glob('*.json'))
            self.assertEqual(len(pending), 1)
            body = json.loads(pending[0].read_text(encoding='utf-8'))
            self.assertTrue(body['signal_id'].endswith('-r' + body['signal_id'].split('-r')[-1]))
            self.assertEqual(body['entry'], '100.5')
            self.assertFalse(validate(body, secret, amount('5')))

    def test_rr_below_min_discards_non_timesfm(self):
        secret = 'z' * 32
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
            'provider': 'tv',
            'signal_id': 'sig-rr-below',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': datetime.now(timezone.utc).isoformat(),
            'entry': '100',
            'stop': '99',
            'target': '100.5',
            'quantity': 1,
            'ttl_seconds': 30,
        }
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'rr1', signal)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(100.2, None)):
                    outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'discarded')
            self.assertEqual(outcomes[0]['reason'], 'RR_BELOW_MIN')

    def test_timesfm_stop_pct_prefers_operation_over_timesfm_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 2.0, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'stop_pct': 0.5}),
                encoding='utf-8',
            )
            from market_defer import _timesfm_stop_pct_from_dashboard

            with patch.dict(os.environ, {'DASHBOARD_ROOT': str(root)}, clear=False):
                pct = _timesfm_stop_pct_from_dashboard()
            self.assertAlmostEqual(float(pct), 2.0)

    def test_timesfm_stop_falls_back_to_timesfm_when_operation_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'stop_pct': 1.3}),
                encoding='utf-8',
            )
            from market_defer import _timesfm_stop_pct_from_dashboard

            with patch.dict(os.environ, {'DASHBOARD_ROOT': str(root)}, clear=False):
                pct = _timesfm_stop_pct_from_dashboard()
            self.assertAlmostEqual(float(pct), 1.3)

    def test_timesfm_recomputes_levels_at_open(self):
        secret = 'z' * 32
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
            'provider': 'timesfm',
            'signal_id': 'tfm-defer-open',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': datetime.now(timezone.utc).isoformat(),
            'entry': '187.37',
            'stop': '184.93',
            'target': '192.25',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
            'levels_source': 'structure_1h',
        }
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'tfm1', signal, stop_pct=1.3)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(188.0, None)):
                    with patch('market_defer._resize_qty', return_value=(1, None)):
                        outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'released')
            body = json.loads(list(queue.glob('*.json'))[0].read_text(encoding='utf-8'))
            self.assertEqual(body['entry'], '188.0')
            self.assertEqual(body['stop'], '184.93')
            self.assertEqual(body['target'], '192.25')

    def test_validate_failure_discards_at_open(self):
        secret = 'z' * 32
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
            'provider': 'tv',
            'signal_id': 'sig-cap-fail',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': datetime.now(timezone.utc).isoformat(),
            'entry': '100',
            'stop': '99',
            'target': '104',
            'quantity': 1,
            'ttl_seconds': 30,
        }
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'cap1', signal)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(100.0, None)):
                    with patch('market_defer._resize_qty', return_value=(None, 'NO_SIZE')):
                        outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'discarded')
            self.assertEqual(outcomes[0]['reason'], 'NO_SIZE')

    def test_stale_price_discards_deferred(self):
        secret = 'z' * 32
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
            'provider': 'tv',
            'signal_id': 'sig-stale-123456',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': datetime.now(timezone.utc).isoformat(),
            'entry': '100',
            'stop': '99',
            'target': '104',
            'quantity': 1,
            'ttl_seconds': 30,
        }
        signal['provider_signature'] = sign(signal, secret)
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'stale1', signal)
            with patch('market_defer.is_us_market_open', return_value=True):
                outcomes = release_deferred_when_open(
                    queue,
                    env=env,
                    price_fn=lambda _s: (None, 'PRICE_STALE'),
                )
            self.assertEqual(outcomes[0]['status'], 'discarded')
            self.assertEqual(outcomes[0]['reason'], 'PRICE_STALE')
            self.assertEqual(list(queue.glob('*.json')), [])

    def test_release_returns_empty_when_env_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / 'pending'
            queue.mkdir()
            with patch('market_defer.is_us_market_open', return_value=True):
                self.assertEqual(
                    release_deferred_when_open(queue, env={'SIGNAL_COPY_SECRET': 'short'}),
                    [],
                )

    def test_market_open_uses_clock_stub(self):
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
            'USD_BRL_REFERENCE': '5',
        }
        with patch('market_defer._alpaca_clock_configured', return_value=True):
            self.assertFalse(
                is_us_market_open(env=env, clock_get=lambda _e, _env: {'is_open': False}),
            )
            self.assertTrue(
                is_us_market_open(env=env, clock_get=lambda _e, _env: {'is_open': True}),
            )


if __name__ == '__main__':
    unittest.main()