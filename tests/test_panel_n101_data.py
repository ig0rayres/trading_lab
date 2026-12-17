"""N101.5 — panel bundle exposes disk-backed readiness data (offline)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n102_fixtures import offline_fx_missing  # noqa: E402
from panel_ops_data import (  # noqa: E402
    build_panel_bundle,
    build_risk_limits_view,
    build_timesfm_auto_queue_state,
    build_validation_funnel,
    load_native_board,
)

NOW = datetime(2026, 12, 15, 18, 0, tzinfo=timezone.utc)
PROD_FLAGS = {
    'capital_cents': 500_000,
    'max_risk_per_trade_cents': 5_000,
    'max_daily_loss_cents': 20_000,
    'max_weekly_loss_cents': 50_000,
    'max_aggregate_risk_cents': 20_000,
    'max_open_positions': 3,
    'prodigy_risk_cents': 2_000,
}


def _write_native_fixtures(root: Path) -> None:
    intel = root / 'intelligence'
    intel.mkdir(parents=True, exist_ok=True)
    (intel / 'native_strategy_opportunities.json').write_text(
        json.dumps(
            {
                'as_of_utc': '2026-12-15T17:55:00+00:00',
                'opportunities': [
                    {
                        'strategy_key': 'momentum',
                        'symbol': 'AAPL',
                        'side': 'buy',
                        'ticket': {
                            'ticket_entry': 105.0,
                            'ticket_stop': 98.0,
                            'ticket_target': 115.5,
                        },
                    },
                ],
                'collect_errors': [
                    {'strategy_key': 'ta_barato', 'symbol': 'MSFT', 'reason': 'FX_MISSING'},
                ],
            },
        ),
        encoding='utf-8',
    )
    (intel / 'native_strategy_scan.json').write_text(
        json.dumps(
            {
                'status': 'OK',
                'skipped': [{'symbol': 'AMD', 'reason': 'ALREADY_QUEUED'}],
                'recorded_at_utc': '2026-12-15T17:56:00+00:00',
            },
        ),
        encoding='utf-8',
    )


def _write_journal_reject(root: Path, *, signal_id: str) -> None:
    wh = root / 'webhooks'
    wh.mkdir(parents=True, exist_ok=True)
    row = {
        'received_at': '2026-12-15T17:50:00+00:00',
        'file_id': 'fid-aapl',
        'payload': {'signal_id': signal_id, 'symbol': 'AAPL', 'provider': 'native_strategy'},
        'result': {
            'status': 'BLOCKED',
            'reject_code': 'DAILY_LOSS',
            'reasons': ['daily loss cap'],
        },
    }
    (wh / 'journal.jsonl').write_text(json.dumps(row), encoding='utf-8')


class PanelN101DataTests(unittest.TestCase):
    def test_risk_limits_view_with_fx_and_equity(self):
        audit = {'account_equity_usd': '5000'}
        env = {'USD_BRL_REFERENCE': '5'}
        flags = {
            **PROD_FLAGS,
            'us_max_risk_per_trade_cents': 500,
            'us_max_daily_loss_cents': 4000,
            'us_max_weekly_loss_cents': 10_000,
            'us_max_aggregate_risk_cents': 2000,
            'us_prodigy_risk_cents': 200,
        }
        view = build_risk_limits_view(flags, audit, env)
        self.assertTrue(view['fx_configured'])
        self.assertEqual(view['limits_currency'], 'USD')
        self.assertEqual(view['capital_source'], 'broker_equity')
        self.assertEqual(view['capital_usd'], '5000')
        self.assertEqual(view['max_daily_loss_usd'], '40')

    def test_risk_limits_view_without_fx_nulls_usd_fields(self):
        with offline_fx_missing():
            view = build_risk_limits_view(PROD_FLAGS, None, {})
        self.assertFalse(view['fx_configured'])
        self.assertEqual(view['limits_currency'], 'unconfirmed')
        self.assertIsNone(view['capital_usd'])
        self.assertIsNone(view['max_loss_per_trade_usd'])

    def test_timesfm_auto_queue_off_when_minimum_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'min_criteria': None, 'criteria_mode': 'contagem'}),
                encoding='utf-8',
            )
            self.assertEqual(build_timesfm_auto_queue_state(root), 'off_minimum_empty')

    def test_timesfm_auto_queue_minimum_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'min_criteria': 4, 'criteria_mode': 'contagem'}),
                encoding='utf-8',
            )
            self.assertEqual(build_timesfm_auto_queue_state(root), 'minimum_set')

    def test_native_board_reads_opportunities_errors_and_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_native_fixtures(root)
            board = load_native_board(root)
            self.assertFalse(board['missing'])
            self.assertEqual(len(board['opportunities']), 1)
            row = board['opportunities'][0]
            self.assertEqual(row['symbol'], 'AAPL')
            self.assertEqual(row['entry'], 105.0)
            self.assertEqual(row['stop'], 98.0)
            self.assertEqual(board['collect_errors'][0]['reason'], 'FX_MISSING')
            self.assertEqual(board['skipped'][0]['reason'], 'ALREADY_QUEUED')
            self.assertEqual(board['as_of_utc'], '2026-12-15T17:55:00+00:00')
            self.assertEqual(board['recorded_at_utc'], '2026-12-15T17:56:00+00:00')

    def test_native_board_missing_file_is_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = load_native_board(Path(tmp))
            self.assertTrue(board['missing'])
            self.assertEqual(board['opportunities'], [])
            self.assertEqual(board['collect_errors'], [])

    def test_validation_funnel_native_decision_and_order_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_native_fixtures(root)
            _write_journal_reject(root, signal_id='nat-aapl-1')
            open_orders = [
                {
                    'symbol': 'AAPL',
                    'side': 'buy',
                    'strategy_key': 'momentum',
                    'signal_id': 'nat-aapl-1',
                    'paper_status': 'queued_intent',
                    'broker_order_id': '',
                    'client_order_id': 'cid-1',
                },
            ]
            board = load_native_board(root)
            funnel = build_validation_funnel(
                root,
                timesfm_candidates=[],
                native_board=board,
                open_orders=open_orders,
                order_history=[],
            )
            native_rows = [r for r in funnel if r['kind'] == 'native']
            self.assertEqual(len(native_rows), 1)
            row = native_rows[0]
            self.assertEqual(row['decided']['reject_code'], 'DAILY_LOSS')
            self.assertEqual(row['decided']['status'], 'BLOCKED')
            self.assertEqual(row['broker_order_id'], '')
            self.assertEqual(row['fill_status'], 'queued_intent')

    def test_build_panel_bundle_includes_n101_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_native_fixtures(root)
            audit_path = root / 'paper' / 'paper-audit.json'
            audit_path.parent.mkdir(parents=True)
            audit_path.write_text(
                json.dumps(
                    {
                        'timestamp_utc': '2026-12-15T17:40:00+00:00',
                        'account_shorting_enabled': False,
                        'account_equity_usd': '5000',
                    },
                ),
                encoding='utf-8',
            )
            intel = root / 'intelligence'
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'min_criteria': None, 'criteria_mode': 'contagem'}),
                encoding='utf-8',
            )
            env = {
                'LIVE_TRADING_ENABLED': 'false',
                'USD_BRL_REFERENCE': '5',
            }
            with patch.dict(os.environ, env, clear=False):
                bundle = build_panel_bundle(root, conn_factory=None)
            self.assertIn('risk_limits_view', bundle)
            self.assertEqual(bundle['timesfm_auto_queue'], 'off_minimum_empty')
            self.assertEqual(bundle['paper_audit_timestamp_utc'], '2026-12-15T17:40:00+00:00')
            self.assertIn('native_board', bundle)
            self.assertIn('validation_funnel', bundle)
            self.assertIsNone(bundle['last_tradingview_received_at'])


if __name__ == '__main__':
    unittest.main()