import os
import sys
import time
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import paper_audit as pa  # noqa: E402
from paper_audit import resolve_usd_brl, validate_env  # noqa: E402

BASE_ENV = {
    'LIVE_TRADING_ENABLED': 'false',
    'ALPACA_PAPER_TRADE': 'true',
    'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
    'ALPACA_API_KEY': 'example',
    'ALPACA_SECRET_KEY': 'example',
}


def _ok_quote(rate=5.75, *, age_sec=120):
    now = int(datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc).timestamp())
    return {
        'status': 'ok',
        'rate': rate,
        'as_of_utc': datetime.fromtimestamp(now - age_sec, timezone.utc).isoformat(),
        'source': 'yahoo',
    }


class ResolveUsdBrlTests(unittest.TestCase):
    def setUp(self):
        pa._FX_RESOLVE_CACHE = None

    def test_live_quote_ok_preferred_over_env(self):
        env = {**BASE_ENV, 'USD_BRL_REFERENCE': '5.00'}

        def fetch(**_kwargs):
            return _ok_quote(6.10)

        out = resolve_usd_brl(env, now_seconds=1700000000, fetch=fetch)
        self.assertEqual(out['status'], 'ok')
        self.assertEqual(out['source'], 'live_quote')
        self.assertEqual(Decimal(str(out['rate'])), Decimal('6.10'))

    def test_env_fallback_when_quote_fails(self):
        env = {**BASE_ENV, 'USD_BRL_REFERENCE': '5.25'}

        def fetch(**_kwargs):
            return {'status': 'FX_STALE', 'source': 'yahoo'}

        out = resolve_usd_brl(env, fetch=fetch)
        self.assertEqual(out['status'], 'ok')
        self.assertEqual(out['source'], 'env_fallback')
        self.assertEqual(Decimal(str(out['rate'])), Decimal('5.25'))
        self.assertIsNone(out['as_of_utc'])

    def test_both_missing_returns_quote_error(self):
        env = dict(BASE_ENV)

        def fetch(**_kwargs):
            return {'status': 'FX_MISSING', 'source': 'yahoo'}

        out = resolve_usd_brl(env, fetch=fetch)
        self.assertEqual(out['status'], 'FX_MISSING')
        self.assertIsNone(out['rate'])

    def test_env_out_of_range_after_quote_fail(self):
        env = {**BASE_ENV, 'USD_BRL_REFERENCE': '99'}

        def fetch(**_kwargs):
            return {'status': 'FX_STALE', 'source': 'yahoo'}

        out = resolve_usd_brl(env, fetch=fetch)
        self.assertEqual(out['status'], 'FX_STALE')
        self.assertIsNone(out['rate'])

    def test_cache_ttl_skips_second_fetch(self):
        env = {**BASE_ENV, 'FX_QUOTE_TTL_SEC': '60'}
        calls = {'n': 0}

        def fetch(**_kwargs):
            calls['n'] += 1
            return _ok_quote(5.5)

        resolve_usd_brl(env, fetch=fetch)
        resolve_usd_brl(env, fetch=fetch)
        self.assertEqual(calls['n'], 1)

    def test_invalid_ttl_means_no_cache(self):
        env = {**BASE_ENV, 'FX_QUOTE_TTL_SEC': 'not-a-number'}
        calls = {'n': 0}

        def fetch(**_kwargs):
            calls['n'] += 1
            return _ok_quote(5.5)

        resolve_usd_brl(env, fetch=fetch)
        resolve_usd_brl(env, fetch=fetch)
        self.assertEqual(calls['n'], 2)

    def test_validate_env_uses_live_rate_when_both_present(self):
        env = {**BASE_ENV, 'USD_BRL_REFERENCE': '5.00'}

        def fetch(**_kwargs):
            return _ok_quote(5.80)

        fx = validate_env(env, now_seconds=1700000000, fetch=fetch)
        self.assertEqual(fx, Decimal('5.80'))

    def test_validate_env_raises_when_unresolved(self):
        env = dict(BASE_ENV)

        def fetch(**_kwargs):
            return {'status': 'FX_MISSING', 'source': 'yahoo'}

        with patch('v4_equity_feed.fetch_usd_brl_quote', side_effect=fetch):
            with self.assertRaisesRegex(ValueError, 'FX_MISSING'):
                validate_env(env)


if __name__ == '__main__':
    unittest.main()