import unittest

from us_equity_symbol import normalize_us_symbol, yahoo_chart_symbol


class UsEquitySymbolTests(unittest.TestCase):
    def test_brk_dot_b_canonical(self):
        self.assertEqual(normalize_us_symbol('BRK.B'), 'BRK.B')
        self.assertEqual(yahoo_chart_symbol('BRK.B'), 'BRK-B')

    def test_plain_four_letter_ticker_ok(self):
        self.assertEqual(normalize_us_symbol('BRKB'), 'BRKB')

    def test_exchange_prefix(self):
        self.assertEqual(normalize_us_symbol('NYSE:AAPL'), 'AAPL')


if __name__ == '__main__':
    unittest.main()