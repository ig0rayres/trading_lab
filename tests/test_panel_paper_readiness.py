"""N100.2 — paper readiness section on /estrategias (offline)."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from panel_ops_data import load_paper_audit_snapshot, paper_readiness  # noqa: E402
from panel_ops_html import _STRATEGY_PHASE_CONTROL_SCRIPT, render_strategies_page  # noqa: E402

SECRET = 'super_secret_paper_key_planted_for_test'
ACK_PHRASE = 'I_AUTHORIZE_ALPACA_PAPER_ONLY'
NOW = datetime(2026, 10, 20, 17, 0, tzinfo=timezone.utc)


def _catalog() -> dict:
    return {
        'status': 'OK',
        'never_paper_keys': [],
        'strategies': [
            {'strategy_key': 'momentum', 'phase': 'paper_limited', 'paper_allowed': True},
            {'strategy_key': 'ta_barato', 'phase': 'paper_limited', 'paper_allowed': True},
            {'strategy_key': 'mean_reversion', 'phase': 'shadow', 'paper_allowed': False},
        ],
    }


def _settings(*, structure_on: bool = True, signal_on: bool = False) -> dict:
    return {'structure_queue_enabled': structure_on, 'signal_source_on': signal_on}


class PaperReadinessTests(unittest.TestCase):
    def test_secret_absent_from_html(self):
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_API_KEY': 'key-id-only',
            'ALPACA_SECRET_KEY': SECRET,
            'PAPER_SIGNAL_ACCOUNT_ACK': ACK_PHRASE,
        }
        bundle = {
            'strategy_catalog': _catalog(),
            'paper_readiness': paper_readiness(env, _catalog(), _settings(), None, now=NOW),
        }
        html = render_strategies_page(bundle)
        self.assertIn('Prontidão paper', html)
        self.assertNotIn(SECRET, html)
        self.assertNotIn(ACK_PHRASE, html)
        self.assertIn('present', html)

    def test_market_short_limit_visible(self):
        ready = paper_readiness({}, _catalog(), _settings(), None, now=NOW)
        html = render_strategies_page({'strategy_catalog': _catalog(), 'paper_readiness': ready})
        self.assertIn('INVALID_TICKET', html)
        self.assertIn('só compra', html)
        by_key = {row['strategy_key']: row for row in ready['strategies']}
        self.assertEqual(by_key['ta_barato']['markets'], ['US_EQUITY'])

    def test_shorting_from_audit_file_or_explicit_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audit_path = root / 'paper' / 'paper-audit.json'
            audit_path.parent.mkdir(parents=True)
            audit_path.write_text(
                json.dumps({'account_shorting_enabled': True, 'status': 'READ_ONLY_DIAGNOSTIC_NO_ORDERS'}),
                encoding='utf-8',
            )
            loaded = load_paper_audit_snapshot(root)
            self.assertIsNotNone(loaded)
            ready = paper_readiness({}, _catalog(), _settings(), loaded, root=root, now=NOW)
            self.assertTrue(ready['account_shorting_enabled'])
        ready_none = paper_readiness({}, _catalog(), _settings(), None, now=NOW)
        self.assertEqual(ready_none['account_shorting_enabled'], 'audit_not_recorded')
        self.assertIn('auditoria paper', (ready_none['account_shorting_note_pt'] or '').lower())

    def test_live_flag_off_is_shown(self):
        ready = paper_readiness(
            {'LIVE_TRADING_ENABLED': 'false'},
            _catalog(),
            _settings(),
            None,
            now=NOW,
        )
        self.assertEqual(ready['live_trading_enabled'], 'off')
        ready_absent = paper_readiness({}, _catalog(), _settings(), None, now=NOW)
        self.assertEqual(ready_absent['live_trading_enabled'], 'off (padrão)')
        html = render_strategies_page({'strategy_catalog': _catalog(), 'paper_readiness': ready_absent})
        self.assertIn('padrão', html)

    def test_no_env_write_control(self):
        self.assertNotIn('process.env', _STRATEGY_PHASE_CONTROL_SCRIPT)
        self.assertNotIn('ALPACA_SECRET', _STRATEGY_PHASE_CONTROL_SCRIPT)

    def test_native_blocker_and_phase_in_readiness(self):
        ready_phase = paper_readiness(os.environ, _catalog(), _settings(structure_on=True), None, now=NOW)
        by_key = {row['strategy_key']: row for row in ready_phase['strategies']}
        self.assertEqual(by_key['mean_reversion']['blocker'], 'STRATEGY_PHASE_BLOCKED')
        ready_struct = paper_readiness(os.environ, _catalog(), _settings(structure_on=False), None, now=NOW)
        off = {row['strategy_key']: row for row in ready_struct['strategies']}
        self.assertEqual(off['momentum']['blocker'], 'STRUCTURE_QUEUE_DISABLED')

    def test_scan_notes_and_criteria_rendered(self):
        ready = paper_readiness(os.environ, _catalog(), _settings(structure_on=True), None, now=NOW)
        html = render_strategies_page({'strategy_catalog': _catalog(), 'paper_readiness': ready})
        self.assertIn('DAY_SYMBOLS', html)
        self.assertIn('max_symbols', html)
        self.assertIn('TIMESFM_CRITERIA', html)
        self.assertIn('Critérios mínimo', html)

    def test_criteria_note_says_native_tickets_skip_minimum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'min_criteria': 4, 'criteria_mode': 'contagem'}),
                encoding='utf-8',
            )
            ready = paper_readiness(os.environ, _catalog(), _settings(), None, root=root, now=NOW)
        self.assertIn('só para sinais externos', ready['worker_criteria_note_pt'])
        html = render_strategies_page({'strategy_catalog': _catalog(), 'paper_readiness': ready})
        self.assertIn('só para sinais externos', html)


if __name__ == '__main__':
    unittest.main()