"""N98.6 — contract over the strategy catalog: a ticket declares entry, stop, target and
levels_source; anything without a ticket declares a refusal reason.

Declarations below mirror docs/STRATEGY-LEVELS.md (N98.4). Gaps are listed explicitly so a
new one fails the test instead of slipping in.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from strategy_catalog import KNOWN_STRATEGY_KEYS

LEVELS_SOURCES_ALLOWED = frozenset({'signal', 'structure_1h', 'structure_target', 'orb_upstream'})
TICKET_FIELDS = ('ticket_entry', 'ticket_stop', 'ticket_target')
REFUSAL_REASONS_ALLOWED = frozenset({
    'STRATEGY_KEY_REQUIRED',
    'STRATEGY_UNKNOWN',
    'STRATEGY_NOT_PAPER',
    'STRATEGY_PHASE_BLOCKED',
    'STRATEGY_PHASE_UNKNOWN',
    'STRUCTURE_PARAMS_UNSET',
    'STRUCTURE_ATR_K_UNSET',
    'STRUCTURE_ZIGZAG_M_UNSET',
    'STRUCTURE_QUEUE_DISABLED',
    'NO_STRUCTURE',
    'REWARD_RISK_BELOW_MIN',
    'STOP_IN_MODEL_BAND',
    'NO_STRUCTURE_BARS',
})

# key -> how it produces levels today (N98.4 inventory)
CONTRACT: dict[str, dict] = {
    'signal_copy': {
        'ticket': True,
        'levels_source_gap': False,
        'producers': ('tradingview_worker', 'timesfm_scan', 'c2_demo_ingest'),
    },
    'prodigy_15d': {
        'ticket': True,
        # operator ticket: entry/stop/target sent on the body, no levels_source set
        'levels_source_gap': True,
        'producers': ('prodigy_paper_ingest',),
    },
    'news_first': {
        'ticket': True,
        # manual paper gateway: operator bracket, no levels_source set
        'levels_source_gap': True,
        'producers': ('paper_gateway (manual)',),
    },
    'momentum': {'ticket': False, 'refusal': 'STRATEGY_PHASE_BLOCKED', 'producers': ()},
    'ta_barato': {'ticket': False, 'refusal': 'STRATEGY_PHASE_BLOCKED', 'producers': ()},
    'orb': {'ticket': False, 'refusal': 'STRATEGY_NOT_PAPER', 'producers': ()},
    'mean_reversion': {'ticket': False, 'refusal': 'STRATEGY_NOT_PAPER', 'producers': ()},
}

KNOWN_LEVELS_SOURCE_GAPS = frozenset({'prodigy_15d', 'news_first'})


def validate_ticket(ticket: dict) -> list[str]:
    """Missing fields for a ticket that claims to be complete. Empty list = contract holds."""
    missing = [f for f in TICKET_FIELDS if ticket.get(f) in (None, '')]
    if str(ticket.get('levels_source') or '') not in LEVELS_SOURCES_ALLOWED:
        missing.append('levels_source')
    return missing


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _triangle_bars(n: int = 60) -> list[dict[str, float]]:
    bars, price, step, direction = [], 100.0, 2.0, 1
    for _ in range(n):
        price += direction * step
        if price >= 110.0:
            price, direction = 110.0, -1
        elif price <= 100.0:
            price, direction = 100.0, 1
        bars.append({'h': price + 0.5, 'l': price - 0.5, 'c': price})
    return bars


class N986CatalogCoverageTests(unittest.TestCase):
    def test_every_catalog_key_is_declared_and_no_extra(self):
        self.assertEqual(set(CONTRACT), set(KNOWN_STRATEGY_KEYS))

    def test_every_key_either_ticket_or_refusal_reason(self):
        for key, spec in CONTRACT.items():
            if spec['ticket']:
                self.assertTrue(spec['producers'], key)
            else:
                self.assertIn(spec['refusal'], REFUSAL_REASONS_ALLOWED, key)

    def test_levels_source_gaps_are_exactly_the_declared_ones(self):
        gaps = {k for k, spec in CONTRACT.items() if spec['ticket'] and spec['levels_source_gap']}
        self.assertEqual(gaps, KNOWN_LEVELS_SOURCE_GAPS)

    def test_momentum_and_ta_barato_are_research_only(self):
        for key in ('momentum', 'ta_barato'):
            self.assertFalse(CONTRACT[key]['ticket'], key)
            self.assertEqual(CONTRACT[key]['refusal'], 'STRATEGY_PHASE_BLOCKED', key)


class N986ValidatorTests(unittest.TestCase):
    def test_complete_ticket_passes(self):
        t = {'ticket_entry': 1, 'ticket_stop': 0.9, 'ticket_target': 1.2, 'levels_source': 'structure_1h'}
        self.assertEqual(validate_ticket(t), [])

    def test_ticket_without_stop_is_reported(self):
        t = {'ticket_entry': 1, 'ticket_target': 1.2, 'levels_source': 'structure_1h'}
        self.assertEqual(validate_ticket(t), ['ticket_stop'])

    def test_ticket_without_levels_source_is_reported(self):
        t = {'ticket_entry': 1, 'ticket_stop': 0.9, 'ticket_target': 1.2}
        self.assertEqual(validate_ticket(t), ['levels_source'])


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N986RealSignalCopyProducerTests(unittest.TestCase):
    """signal_copy via TimesFM structural row: ticket with levels, or a refusal with a reason."""

    def _row(self):
        return {'symbol': 'TEST', 'direction': 'up', 'last_close': 105.0, 'stop_ref': None, 'q90_max': None}

    def test_zigzag_configured_gives_complete_ticket_or_reason(self):
        from operation_params import save_settings
        from timesfm_scan import _attach_structural_ticket

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(root, {
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.5,
            })
            row = self._row()
            _attach_structural_ticket(row, _triangle_bars(), root)
            if row.get('structure_reason'):
                self.assertIn(row['structure_reason'], REFUSAL_REASONS_ALLOWED)
            else:
                self.assertEqual(validate_ticket({**row, 'levels_source': 'structure_1h'}), [])

    def test_no_settings_refused_with_reason_and_no_ticket(self):
        from timesfm_scan import _attach_structural_ticket

        with tempfile.TemporaryDirectory() as d:
            row = self._row()
            _attach_structural_ticket(row, _triangle_bars(), Path(d))
            self.assertEqual(row.get('structure_reason'), 'STRUCTURE_PARAMS_UNSET')
            self.assertNotIn('ticket_stop', row)


if __name__ == '__main__':
    unittest.main()
