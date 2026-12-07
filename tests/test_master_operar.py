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


class EpicCloseoutBannerTests(unittest.TestCase):
    def test_sinais_shows_epic_closeout_line(self):
        from panel_ops_data import PLATFORM_EPIC_CLOSEOUT
        from panel_ops_html import render_signals_page

        bundle = {
            'copy': {'preapproval': {}},
            'signals': [],
            'platform_epic': dict(PLATFORM_EPIC_CLOSEOUT),
        }
        html = render_signals_page(bundle, None)
        self.assertIn('epic-closeout', html)
        self.assertIn('PLATAFORMA-RESTRUCT', html)
        self.assertIn('finalizada', html.lower())
        self.assertIn('Pérola — centro da plataforma', html)


class PaperObservabilityTests(unittest.TestCase):
    def test_tv_queue_count(self):
        from panel_ops_data import tv_pending_queue_summary

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'reports' / 'webhooks' / 'pending'
            pending.mkdir(parents=True)
            (pending / 'a.json').write_text('{}', encoding='utf-8')
            summary = tv_pending_queue_summary(root)
            self.assertEqual(summary['pending_count'], 1)

    def test_destination_counts_and_html(self):
        from panel_ops_data import signal_destination_counts
        from panel_ops_html import render_orders_page, render_central_page

        signals = [
            {'destination': 'blocked'},
            {'destination': 'queue'},
            {'destination': 'order'},
        ]
        counts = signal_destination_counts(signals)
        self.assertEqual(counts['blocked'], 1)
        bundle = {
            'open_orders': [
                {
                    'client_order_id': 'c1',
                    'symbol': 'AAPL',
                    'side': 'buy',
                    'status': 'queued_intent',
                    'strategy_key': 'signal_copy',
                },
            ],
            'order_history': [],
            'paper_observability': {
                'demo_operation_on': True,
                'kill_switch_on': False,
                'tv_queue': {'pending_count': 2},
                'signal_destinations': counts,
                'open_orders_count': 1,
                'open_order_status_counts': {'queued_intent': 1},
                'ledger': {
                    'ledger_connected': True,
                    'paper_queued_intent': 2,
                    'paper_fills': 0,
                },
            },
        }
        orders_html = render_orders_page(bundle)
        self.assertIn('paper-observability', orders_html)
        self.assertIn('fila TV pendente', orders_html)
        self.assertIn('queued_intent (Gate B)', orders_html)
        self.assertIn('queued_intent ≠ fill', orders_html)
        central_html = render_central_page(bundle, {})
        self.assertIn('Caminho paper', central_html)
        self.assertIn('ledger queued_intent', central_html)

    def test_order_status_counts(self):
        from panel_ops_data import order_status_counts

        rows = [{'status': 'queued_intent'}, {'status': 'new'}]
        self.assertEqual(order_status_counts(rows)['queued_intent'], 1)


class DemoOperationalStatusTests(unittest.TestCase):
    def test_ok_with_external_c2(self):
        from panel_ops_data import build_demo_operational_status

        status = build_demo_operational_status(
            flags={'demo_operation_on': True, 'kill_switch_on': False},
            copy={
                'preapproval': {'adopted_queue': [{'provider_id': '1'}]},
                'c2_active_orders_snapshot': {'note': 'C2_API_HTTP_403'},
                'demo_loop_status': {'approved_ids': ['1']},
            },
            paper_obs={
                'ledger': {'ledger_connected': True},
            },
        )
        self.assertTrue(status['internal_ok'])
        self.assertFalse(status['c2_poll_ok'])
        self.assertEqual(status['level'], 'ok_with_external')


class RawC2IdsCacheTests(unittest.TestCase):
    def test_discover_cache_reuses_list(self):
        from panel_ops_data import _RAW_C2_IDS_CACHE, discover_c2_strategy_ids_from_raw

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw = root / 'providers' / 'raw'
            raw.mkdir(parents=True)
            (raw / '99_closed_trades.json').write_text('[]', encoding='utf-8')
            _RAW_C2_IDS_CACHE.clear()
            first = discover_c2_strategy_ids_from_raw(root)
            second = discover_c2_strategy_ids_from_raw(root)
            self.assertEqual(first, ['99'])
            self.assertEqual(second, ['99'])


if __name__ == '__main__':
    unittest.main()