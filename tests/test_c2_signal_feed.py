import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from c2_signal_feed import fetch_orders, snapshot, snapshot_paper_copy_ids

class Context(io.BytesIO):
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

class C2FeedTests(unittest.TestCase):
    def test_poll_baseline_and_change(self):
        state=[{'Id':1,'StrategyId':44,'OrderStatus':'Open'}]
        def opener(req,timeout=0):
            self.assertIn('Bearer secret',req.get_header('Authorization'))
            return Context(json.dumps({'Results':state,'ResponseStatus':{'ErrorCode':'200'}}).encode())
        with tempfile.TemporaryDirectory() as d:
            a=snapshot([44],'secret',d,opener=opener)
            self.assertTrue(a['first_snapshot']); self.assertEqual(a['new_or_changed_count'],0)
            b=snapshot([44],'secret',d,opener=opener)
            self.assertEqual(b['new_or_changed_count'],0)
            state.append({'Id':2,'StrategyId':44,'OrderStatus':'Open'})
            c=snapshot([44],'secret',d,opener=opener)
            self.assertEqual(c['new_or_changed_count'],1)
            self.assertEqual(c['orders_sent'],0)
            self.assertFalse(json.loads(Path(d,'active-orders-latest.json').read_text())['execution_authorized'])
    def test_api_errors_fail_closed(self):
        def opener(req,timeout=0):return Context(json.dumps({'Results':[],'ResponseStatus':{'ErrorCode':'403'}}).encode())
        with self.assertRaises(ValueError):fetch_orders([1],'secret',opener)
    def test_empty_key(self):
        with self.assertRaises(ValueError):fetch_orders([1],'')

    def test_paper_copy_writes_stub_when_key_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / 'providers' / 'signals'
            with patch.dict(os.environ, {'C2_API4_KEY': ''}, clear=False):
                result = snapshot_paper_copy_ids(root, str(out), conn_factory=lambda: None)
            self.assertEqual(result.get('reject_code'), 'C2_API4_KEY_missing')
            path = out / 'active-orders-latest.json'
            self.assertTrue(path.is_file())
            body = json.loads(path.read_text())
            self.assertEqual(body.get('note'), 'C2_API4_KEY_missing')

if __name__=='__main__':unittest.main()
