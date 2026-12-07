import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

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