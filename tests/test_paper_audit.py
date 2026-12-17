import os
import sys
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from paper_audit import audit, validate_env, get_json  # noqa: E402
from v4_equity_feed import FX_MAX_BRL_PER_USD, FX_MIN_BRL_PER_USD  # noqa: E402

BASE = dict(
    ALPACA_BASE_URL='https://paper-api.alpaca.markets',
    ALPACA_PAPER_TRADE='true',
    LIVE_TRADING_ENABLED='false',
    ALPACA_API_KEY='example',
    ALPACA_SECRET_KEY='example',
    USD_BRL_REFERENCE='5.00',
)

BASE_NO_FX = {k: v for k, v in BASE.items() if k != 'USD_BRL_REFERENCE'}

class PaperTests(unittest.TestCase):
    def test_environment(self):
        with patch('v4_equity_feed.fetch_usd_brl_quote', return_value={'status': 'FX_MISSING', 'source': 'yahoo'}):
            self.assertEqual(validate_env(BASE), Decimal('5.00'))
    def test_live_rejected(self):
        with self.assertRaises(ValueError): validate_env({**BASE, 'LIVE_TRADING_ENABLED':'true'})
    def test_live_endpoint_rejected(self):
        with self.assertRaises(ValueError): validate_env({**BASE, 'ALPACA_BASE_URL':'https://api.alpaca.markets'})
    def test_missing_fx_rejected(self):
        with patch('v4_equity_feed.fetch_usd_brl_quote', return_value={'status': 'FX_MISSING', 'source': 'yahoo'}):
            with self.assertRaisesRegex(ValueError, 'FX_MISSING'):
                validate_env({**BASE, 'USD_BRL_REFERENCE': ''})

    def test_live_quote_preferred_over_env_reference(self):
        quote = {'status': 'ok', 'rate': 5.80, 'as_of_utc': '2026-12-17T12:00:00+00:00', 'source': 'yahoo'}

        with patch('v4_equity_feed.fetch_usd_brl_quote', return_value=quote):
            fx = validate_env(BASE)
        self.assertEqual(fx, Decimal('5.80'))

    def test_env_fx_fallback_when_quote_fails(self):
        with patch('v4_equity_feed.fetch_usd_brl_quote', return_value={'status': 'FX_STALE', 'source': 'yahoo'}):
            fx = validate_env(BASE)
        self.assertEqual(fx, Decimal('5.00'))

    def test_out_of_range_env_falls_through_to_quote_error(self):
        with patch('v4_equity_feed.fetch_usd_brl_quote', return_value={'status': 'FX_STALE', 'source': 'yahoo'}):
            with self.assertRaisesRegex(ValueError, 'FX_STALE'):
                validate_env({**BASE, 'USD_BRL_REFERENCE': str(FX_MAX_BRL_PER_USD + Decimal('0.01'))})

    def test_validate_env_fetches_when_reference_missing(self):
        now = int(datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc).timestamp())
        quote = {
            'status': 'ok',
            'rate': 5.75,
            'as_of_utc': datetime.fromtimestamp(now - 120, timezone.utc).isoformat(),
            'source': 'yahoo',
        }

        def fake_fetch(**_kwargs):
            return quote

        with patch('v4_equity_feed.fetch_usd_brl_quote', side_effect=fake_fetch):
            fx = validate_env({**BASE_NO_FX, 'USD_BRL_REFERENCE': ''}, now_seconds=now)
        self.assertEqual(fx, Decimal('5.75'))

    def test_validate_env_raises_quote_error_code(self):
        now = int(datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc).timestamp())

        def stale_fetch(**_kwargs):
            return {'status': 'FX_STALE', 'source': 'yahoo'}

        with patch('v4_equity_feed.fetch_usd_brl_quote', side_effect=stale_fetch):
            with self.assertRaisesRegex(ValueError, 'FX_STALE'):
                validate_env(BASE_NO_FX, now_seconds=now)
    def test_disallowed_request_rejected(self):
        with self.assertRaises(ValueError): get_json('/v2/orders', BASE)
    def test_readonly_does_not_authorize(self):
        r=audit({'status':'ACTIVE','currency':'USD','equity':'5000','cash':'5000'}, [], [], Decimal('5'))
        self.assertFalse(r['paper_execution_authorized'])
        self.assertEqual(r['capital_ceiling_usd'],'1000.00')
        self.assertEqual(r['planned_risk_per_trade_usd'],'10.00')
    def test_overexposure_blocked(self):
        r=audit({'status':'ACTIVE','currency':'USD','equity':'5000','cash':'0'},
                [{'side':'long','symbol':'AAPL','market_value':'1500'}], [],Decimal('5'))
        self.assertIn('CAPITAL_LIMIT_EXCEEDED',r['flags'])
    def test_short_and_orders_detected(self):
        r=audit({'status':'ACTIVE','currency':'USD','equity':'5000','cash':'5000'},
                [{'side':'short','symbol':'TSLA','market_value':'-20'}],[{'id':'x'}],Decimal('5'))
        self.assertNotIn('SHORT_POSITION_FOUND', r['flags'])
        self.assertTrue(any('SHORT_POSITION_FOUND' in n for n in r['notes']))
        self.assertIn('OPEN_ORDERS_REQUIRE_REVIEW',r['flags'])

    def test_assets_endpoint_allowlisted(self):
        import io

        def opener(_req, timeout=15):
            return io.BytesIO(b'{"shortable": true, "easy_to_borrow": true}')

        payload = get_json('/v2/assets/AAPL', BASE, opener=opener)
        self.assertTrue(payload['shortable'])

    def test_short_sell_asset_block_fail_closed(self):
        from paper_audit import short_sell_asset_block

        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
            'USD_BRL_REFERENCE': '5',
        }

        def boom(*_a, **_k):
            raise TimeoutError()

        self.assertEqual(short_sell_asset_block('AAPL', env, broker_get=boom), 'ASSET_FETCH_FAILED')

if __name__=='__main__':unittest.main()
