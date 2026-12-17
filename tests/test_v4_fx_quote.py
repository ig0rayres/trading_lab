import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from v4_equity_feed import (  # noqa: E402
    FX_MAX_BRL_PER_USD,
    FX_MIN_BRL_PER_USD,
    FX_STALE_AFTER_SEC,
    fetch_usd_brl_quote,
    parse_chart,
)


def fx_yahoo_payload(*, price, market_time, instrument_type='CURRENCY'):
    return {
        'chart': {
            'error': None,
            'result': [
                {
                    'meta': {
                        'currency': 'BRL',
                        'symbol': 'USDBRL=X',
                        'instrumentType': instrument_type,
                        'regularMarketPrice': price,
                        'regularMarketTime': market_time,
                    },
                },
            ],
        },
    }


def _opener_from_payload(payload):
    raw = json.dumps(payload).encode()

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size):
            return raw

    def open_req(request, timeout=10):
        return Response()

    return open_req


class FetchUsdBrlQuoteTests(unittest.TestCase):
    def setUp(self):
        self.now = int(datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc).timestamp())
        self.recent_ts = self.now - 600

    def test_ok_within_sanity_range(self):
        opener = _opener_from_payload(fx_yahoo_payload(price=5.42, market_time=self.recent_ts))
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'ok')
        self.assertAlmostEqual(quote['rate'], 5.42)
        self.assertIn('as_of_utc', quote)
        self.assertEqual(quote['source'], 'yahoo')

    def test_boundary_rates_accepted(self):
        for price in (float(FX_MIN_BRL_PER_USD), float(FX_MAX_BRL_PER_USD)):
            with self.subTest(price=price):
                opener = _opener_from_payload(fx_yahoo_payload(price=price, market_time=self.recent_ts))
                quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
                self.assertEqual(quote['status'], 'ok')

    def test_fx_out_of_range_low(self):
        opener = _opener_from_payload(fx_yahoo_payload(price=1.99, market_time=self.recent_ts))
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'FX_OUT_OF_RANGE')

    def test_fx_out_of_range_high(self):
        opener = _opener_from_payload(fx_yahoo_payload(price=12.01, market_time=self.recent_ts))
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'FX_OUT_OF_RANGE')

    def test_fx_stale_when_older_than_hour(self):
        stale_ts = self.now - FX_STALE_AFTER_SEC - 1
        opener = _opener_from_payload(fx_yahoo_payload(price=5.5, market_time=stale_ts))
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'FX_STALE')

    def test_fx_stale_when_market_time_missing(self):
        payload = fx_yahoo_payload(price=5.5, market_time=self.recent_ts)
        del payload['chart']['result'][0]['meta']['regularMarketTime']
        opener = _opener_from_payload(payload)
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'FX_STALE')

    def test_unsupported_instrument_type(self):
        opener = _opener_from_payload(
            fx_yahoo_payload(price=5.5, market_time=self.recent_ts, instrument_type='EQUITY'),
        )
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'UNSUPPORTED_INSTRUMENT')

    def test_fx_missing_when_price_absent(self):
        payload = fx_yahoo_payload(price=5.5, market_time=self.recent_ts)
        del payload['chart']['result'][0]['meta']['regularMarketPrice']
        opener = _opener_from_payload(payload)
        quote = fetch_usd_brl_quote(opener=opener, now_seconds=self.now, env={'LIVE_TRADING_ENABLED': 'false'})
        self.assertEqual(quote['status'], 'FX_MISSING')

    def test_live_trading_blocks_fetch(self):
        def boom(*_a, **_k):
            raise AssertionError('network must not be called when LIVE is enabled')

        quote = fetch_usd_brl_quote(
            opener=boom,
            now_seconds=self.now,
            env={'LIVE_TRADING_ENABLED': 'true'},
        )
        self.assertNotEqual(quote['status'], 'ok')
        self.assertNotIn('rate', quote)

    def test_parse_chart_still_rejects_currency(self):
        reg_ts = int(datetime(2024, 11, 20, 14, 35, tzinfo=timezone.utc).timestamp())
        meta = {
            'currency': 'USD',
            'symbol': 'AAPL',
            'instrumentType': 'CURRENCY',
            'regularMarketPrice': 5.5,
            'regularMarketTime': reg_ts,
        }
        payload = {
            'chart': {
                'error': None,
                'result': [
                    {
                        'meta': meta,
                        'timestamp': [1700000000, 1700086400],
                        'indicators': {
                            'quote': [{'open': [10, 11], 'high': [12, 12], 'low': [9, 10], 'close': [11, 11]}],
                        },
                    },
                ],
            },
        }
        with self.assertRaisesRegex(ValueError, 'UNSUPPORTED_INSTRUMENT'):
            parse_chart(payload, market='US_EQUITY', symbol='AAPL', interval='1d', now_seconds=1700500000)


if __name__ == '__main__':
    unittest.main()