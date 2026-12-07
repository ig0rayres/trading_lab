import json
import tempfile
import unittest
from pathlib import Path

from sp500_universe import load_config, normalized_symbols, universe_rows


class Sp500UniverseTests(unittest.TestCase):
    def test_fixture_load_and_brk(self):
        cfg = load_config()
        syms = normalized_symbols(cfg)
        self.assertIn('BRK.B', syms)
        self.assertGreaterEqual(len(syms), 400)

    def test_invalid_ticker_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sp500.json'
            path.write_text(json.dumps({
                'as_of': '2026-01-01',
                'source': 'https://example.com',
                'source_retrieved_at': '2026-01-01',
                'symbols': ['AAPL', 'bad!', 'BRK.B'],
            }))
            out = normalized_symbols(load_config(path))
            self.assertEqual(out, ['AAPL', 'BRK.B'])

    def test_empty_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sp500.json'
            path.write_text(json.dumps({
                'as_of': 'x', 'source': 'y', 'source_retrieved_at': 'z', 'symbols': ['!!!'],
            }))
            with self.assertRaises(ValueError):
                normalized_symbols(load_config(path))

    def test_universe_rows_market(self):
        rows = universe_rows()
        self.assertTrue(rows)
        self.assertEqual(rows[0]['market'], 'US_EQUITY')


if __name__ == '__main__':
    unittest.main()