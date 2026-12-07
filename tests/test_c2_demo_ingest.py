import json
import os
import sys
import tempfile
import unittest
import unittest.mock
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import c2_demo_ingest as c2ingest
from panel_ops_data import resolve_c2_paper_copy_approved_ids, upsert_signal_provider_approval

SECRET = 'x' * 32


def _approvals_store():
    return {'signal_provider_approvals': {}}


class _ApprovalsMemoryCursor:
    def __init__(self, store):
        self._store = store
        self._all = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=None):
        params = params or ()
        normalized = ' '.join(sql.split())
        if 'FROM signal_provider_approvals ORDER' in normalized:
            self._all = [
                (
                    row['platform'],
                    row['provider_id'],
                    row['status'],
                    row['source'],
                    None,
                )
                for row in self._store['signal_provider_approvals'].values()
            ]
            return
        if normalized.startswith('INSERT INTO signal_provider_approvals'):
            platform, provider_id, status = params[:3]
            key = (platform, provider_id)
            self._store['signal_provider_approvals'][key] = {
                'platform': platform,
                'provider_id': provider_id,
                'status': status,
                'source': 'panel',
            }

    def fetchall(self):
        return self._all or []


class _ApprovalsMemoryConn:
    def __init__(self, store):
        self._store = store

    def cursor(self):
        return _ApprovalsMemoryCursor(self._store)

    def commit(self):
        return None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _conn_factory(store):
    def connect():
        return _ApprovalsMemoryConn(store)
    return connect


class C2DemoIngestTests(unittest.TestCase):
    def test_map_requires_stop_and_symbol(self):
        row = {'StrategyId': '114146885', 'ExchangeSymbol': 'NASDAQ:AAPL', 'LimitPrice': '100'}
        body, err = c2ingest.map_c2_active_order_to_ticket(row, strategy_id='114146885')
        self.assertIsNone(body)
        self.assertEqual(err, 'C2_PRICES_INCOMPLETE')

    def test_map_ok(self):
        row = {
            'StrategyId': '114146885',
            'ExchangeSymbol': 'NASDAQ:AAPL',
            'LimitPrice': '100',
            'StopPrice': '99',
            'Quantity': 1,
            'SignalId': 'sig-1',
        }
        body, err = c2ingest.map_c2_active_order_to_ticket(
            row,
            strategy_id='114146885',
            now=datetime(2026, 12, 3, tzinfo=timezone.utc),
        )
        self.assertIsNone(err)
        assert body is not None
        self.assertEqual(body['symbol'], 'AAPL')
        self.assertEqual(body['strategy_key'], 'signal_copy')

    def test_map_sto_short_geometry(self):
        row = {
            'Action': 'STO',
            'ExchangeSymbol': 'NYSE:MSFT',
            'LimitPrice': '100',
            'StopPrice': '105',
            'Quantity': 1,
            'SignalId': 'sig-s',
        }
        body, err = c2ingest.map_c2_active_order_to_ticket(row, strategy_id='114146885')
        self.assertIsNone(err)
        assert body is not None
        self.assertEqual(body['side'], 'sell')

    def test_map_brk_keeps_dot(self):
        row = {
            'Action': 'BUY',
            'ExchangeSymbol': 'NYSE:BRK.B',
            'LimitPrice': '100',
            'StopPrice': '99',
            'Quantity': 1,
            'SignalId': 'brk',
        }
        body, err = c2ingest.map_c2_active_order_to_ticket(row, strategy_id='114146885')
        self.assertIsNone(err)
        assert body is not None
        self.assertEqual(body['symbol'], 'BRK.B')

    def test_stc_is_exit_not_entry(self):
        row = {'Action': 'STC', 'ExchangeSymbol': 'AAPL', 'LimitPrice': '100', 'StopPrice': '99',
               'Quantity': 1, 'SignalId': 'x'}
        body, err = c2ingest.map_c2_active_order_to_ticket(row, strategy_id='114146885')
        self.assertIsNone(body)
        self.assertEqual(err, 'C2_EXIT_NOT_ENTRY')

    def test_resolve_ids_include_pearl_adoption(self):
        store = _approvals_store()
        cf = _conn_factory(store)
        upsert_signal_provider_approval(cf, 'prodigy', '114146885', 'approve')
        with tempfile.TemporaryDirectory() as d:
            ids = resolve_c2_paper_copy_approved_ids(Path(d), cf)
        self.assertIn('114146885', ids)

    def test_run_without_conn_factory_misses_ledger_adoption(self):
        store = _approvals_store()
        cf = _conn_factory(store)
        upsert_signal_provider_approval(cf, 'prodigy', '114146885', 'approve')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with unittest.mock.patch(
                'c2_demo_ingest.fetch_control_flags',
                return_value={'demo_operation_on': True, 'kill_switch_on': False},
            ):
                with unittest.mock.patch.dict(
                    os.environ,
                    {'LIVE_TRADING_ENABLED': 'false', 'SIGNAL_COPY_SECRET': SECRET},
                    clear=False,
                ):
                    out_none = c2ingest.run_once(root, conn_factory=None)
                    out_db = c2ingest.run_once(root, conn_factory=cf)
            self.assertEqual(out_none.get('note'), 'no_pearl_adopted_c2_ids')
            self.assertIn('114146885', out_db.get('approved_ids') or [])

    def test_run_blocks_when_demo_off(self):
        store = _approvals_store()
        cf = _conn_factory(store)
        upsert_signal_provider_approval(cf, 'prodigy', '114146885', 'approve')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with unittest.mock.patch.dict(
                os.environ,
                {
                    'LIVE_TRADING_ENABLED': 'false',
                    'SIGNAL_COPY_SECRET': SECRET,
                },
                clear=False,
            ):
                with unittest.mock.patch(
                    'c2_demo_ingest.fetch_control_flags',
                    return_value={'demo_operation_on': False, 'kill_switch_on': False},
                ):
                    out = c2ingest.run_once(root, conn_factory=cf)
            self.assertEqual(out['reject_code'], 'DEMO_OPERATION_OFF')

    def test_enqueues_for_adopted_on_new_or_changed(self):
        store = _approvals_store()
        cf = _conn_factory(store)
        upsert_signal_provider_approval(cf, 'prodigy', '114146885', 'approve')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sig_dir = root / 'providers' / 'signals'
            sig_dir.mkdir(parents=True)
            report = {
                'new_or_changed': [
                    {
                        'StrategyId': '114146885',
                        'ExchangeSymbol': 'NASDAQ:AAPL',
                        'LimitPrice': '100',
                        'StopPrice': '99',
                        'Quantity': 1,
                        'SignalId': 'sig-99',
                    },
                    {
                        'StrategyId': '999',
                        'ExchangeSymbol': 'NASDAQ:MSFT',
                        'LimitPrice': '50',
                        'StopPrice': '49',
                        'Quantity': 1,
                        'SignalId': 'other',
                    },
                ],
            }
            (sig_dir / 'active-orders-latest.json').write_text(
                json.dumps(report), encoding='utf-8'
            )
            queue = root / 'pending'
            with unittest.mock.patch.dict(
                os.environ,
                {
                    'LIVE_TRADING_ENABLED': 'false',
                    'SIGNAL_COPY_SECRET': SECRET,
                    'TV_QUEUE_DIR': str(queue),
                },
                clear=False,
            ):
                with unittest.mock.patch(
                    'c2_demo_ingest.fetch_control_flags',
                    return_value={'demo_operation_on': True, 'kill_switch_on': False},
                ):
                    out = c2ingest.run_once(root, conn_factory=cf, dry_run=False, queue_dir=queue)
            self.assertEqual(out['enqueued'], 1)
            self.assertEqual(len(list(queue.glob('*.json'))), 1)

    def test_skips_duplicate_signal_id(self):
        store = _approvals_store()
        cf = _conn_factory(store)
        upsert_signal_provider_approval(cf, 'prodigy', '114146885', 'approve')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sig_dir = root / 'providers' / 'signals'
            sig_dir.mkdir(parents=True)
            report = {
                'new_or_changed': [
                    {
                        'StrategyId': '114146885',
                        'ExchangeSymbol': 'NASDAQ:AAPL',
                        'LimitPrice': '100',
                        'StopPrice': '99',
                        'Quantity': 1,
                        'SignalId': 'dup-1',
                    },
                ],
            }
            (sig_dir / 'active-orders-latest.json').write_text(
                json.dumps(report), encoding='utf-8'
            )
            queue = root / 'pending'
            with unittest.mock.patch.dict(
                os.environ,
                {
                    'LIVE_TRADING_ENABLED': 'false',
                    'SIGNAL_COPY_SECRET': SECRET,
                    'TV_QUEUE_DIR': str(queue),
                },
                clear=False,
            ):
                with unittest.mock.patch(
                    'c2_demo_ingest.fetch_control_flags',
                    return_value={'demo_operation_on': True, 'kill_switch_on': False},
                ):
                    c2ingest.run_once(root, conn_factory=cf, dry_run=False, queue_dir=queue)
                    out2 = c2ingest.run_once(root, conn_factory=cf, dry_run=False, queue_dir=queue)
            self.assertEqual(out2['enqueued'], 0)
            self.assertEqual(len(list(queue.glob('*.json'))), 1)


if __name__ == '__main__':
    unittest.main()