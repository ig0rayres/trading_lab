import unittest

from timesfm_series import closes_for


class TimesFmSeriesTests(unittest.TestCase):
    def test_forex_unsupported(self):
        closes, reason = closes_for('FOREX', 'EURUSD')
        self.assertIsNone(closes)
        self.assertEqual(reason, 'MARKET_UNSUPPORTED')

    def test_equity_feed_error(self):
        def _boom(**_kwargs):
            raise RuntimeError('net')

        closes, reason = closes_for('US_EQUITY', 'AAPL', equity_fetch=_boom)
        self.assertIsNone(closes)
        self.assertEqual(reason, 'FEED_ERROR:RuntimeError')

    def test_insufficient_series(self):
        def _few(**_kwargs):
            return {'bars': [{'close': '1'}, {'close': '2'}]}

        closes, reason = closes_for('US_EQUITY', 'AAPL', equity_fetch=_few)
        self.assertIsNone(closes)
        self.assertEqual(reason, 'INSUFFICIENT_SERIES')

    def test_equity_closes_ok(self):
        bars = [{'close': str(i)} for i in range(1, 6)]

        def _ok(**_kwargs):
            return {'bars': bars}

        closes, reason = closes_for('US_EQUITY', 'MSFT', equity_fetch=_ok)
        self.assertIsNone(reason)
        self.assertEqual(closes, [1.0, 2.0, 3.0, 4.0, 5.0])

    def test_crypto_uses_close_brl(self):
        bars = [{'close_brl': str(i)} for i in range(4, 9)]

        def _ok(**_kwargs):
            return {'bars': bars}

        closes, reason = closes_for('CRYPTO', 'BTCBRL', crypto_fetch=_ok)
        self.assertIsNone(reason)
        self.assertEqual(len(closes), 5)


    def test_cache_hit_skips_second_fetch(self):
        calls = {'n': 0}

        def _ok(**_kwargs):
            calls['n'] += 1
            return {'bars': [{'close': str(i)} for i in range(1, 6)]}

        cache = {}
        closes_for('US_EQUITY', 'AAPL', equity_fetch=_ok, cache=cache, clock=lambda: 1000.0)
        closes_for('US_EQUITY', 'AAPL', equity_fetch=_ok, cache=cache, clock=lambda: 1100.0)
        self.assertEqual(calls['n'], 1)

    def test_rate_limit_flag(self):
        state = {}

        def _limit(**_kwargs):
            raise RuntimeError('HTTP 429')

        closes, reason = closes_for(
            'US_EQUITY', 'AAPL', equity_fetch=_limit, fetch_state=state,
        )
        self.assertIsNone(closes)
        self.assertEqual(reason, 'YAHOO_RATE_LIMIT')
        self.assertTrue(state.get('rate_limited'))


if __name__ == '__main__':
    unittest.main()