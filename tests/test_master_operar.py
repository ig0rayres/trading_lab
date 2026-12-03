import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import c2_demo_ingest as c2ingest
from v4_web_dashboard import _order_c2_closed_trades_collect_ids


class C2CollectIdOrderTests(unittest.TestCase):
    def test_adopted_ids_first(self):
        ordered = _order_c2_closed_trades_collect_ids(
            ['200', '114146885', '300', '100'],
            approved_ids=['114146885'],
            pending_ids=['100'],
        )
        self.assertEqual(ordered[0], '114146885')
        self.assertEqual(ordered[1], '100')
        self.assertIn('200', ordered)
        self.assertEqual(len(ordered), 4)


class DemoIngestStatusPersistTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            payload = {'status': 'OK', 'enqueued': 0, 'mode': 'C2_DEMO_INGEST'}
            c2ingest.persist_run_status(root, payload)
            loaded = c2ingest.load_run_status(root)
            assert loaded is not None
            self.assertEqual(loaded['enqueued'], 0)
            self.assertIn('recorded_at_utc', loaded)


if __name__ == '__main__':
    unittest.main()