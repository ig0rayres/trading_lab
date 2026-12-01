import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from backtest_research import load_last_backtest_summary, run_panel_backtest


class BacktestResearchTests(unittest.TestCase):
    def test_run_panel_backtest_writes_last_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'config').mkdir()
            uni = Path(__file__).resolve().parents[1] / 'config' / 'universe.json'
            (root / 'config' / 'universe.json').write_text(
                uni.read_text(encoding='utf-8'),
                encoding='utf-8',
            )
            summary = run_panel_backtest(root, period_days=15, mode='feed_strategy')
            self.assertEqual(summary['orders_sent'], 0)
            self.assertFalse(summary.get('execution_authorized'))
            self.assertIn('status', summary)
            loaded = load_last_backtest_summary(root)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded['period_days'], 15)


if __name__ == '__main__':
    unittest.main()