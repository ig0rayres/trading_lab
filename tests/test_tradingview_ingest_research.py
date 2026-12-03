import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from tradingview_ingest_research import origin_metrics


class TradingViewIngestResearchTests(unittest.TestCase):
    def test_counts_ingested_rows(self):
        signals = [
            {
                'origin': 'tradingview',
                'source': 'tradingview',
                'symbol': 'AAPL',
                'destination': 'paper',
                'received_at': '2026-12-03T12:00:00+00:00',
            },
            {
                'origin': 'tradingview',
                'symbol': 'MSFT',
                'destination': 'blocked',
                'received_at': '2026-12-02T12:00:00+00:00',
            },
        ]
        out = origin_metrics(signals, 'tradingview')
        self.assertEqual(out['status'], 'TV_INGEST_RESEARCH_ONLY')
        self.assertEqual(out['score'], 2)
        self.assertEqual(out['reported_pnl_sum'], 2)


if __name__ == '__main__':
    unittest.main()