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
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n102_fixtures import apply_n102_fixtures
from strategy_catalog import KNOWN_STRATEGY_KEYS

LEVELS_SOURCES_ALLOWED = frozenset({
    'signal', 'structure_1h', 'structure_target', 'orb_upstream', 'operator_ticket', 'lab_momentum',
})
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
        # operator ticket: entry/stop/target sent on the body, levels_source operator_ticket
        'levels_source_gap': False,
        'producers': ('prodigy_paper_ingest',),
    },
    'news_first': {
        'ticket': True,
        # manual paper gateway: operator bracket, levels_source operator_ticket
        'levels_source_gap': False,
        'producers': ('paper_gateway (manual)',),
    },
    'momentum': {
        'ticket': True,
        'levels_source_gap': False,
        'producers': ('native_strategy_scan (lab_momentum)',),
        'levels_source': 'lab_momentum',
    },
    'ta_barato': {
        'ticket': True,
        'levels_source_gap': False,
        'producers': ('native_strategy_scan (structure_1h)',),
        'levels_source': 'structure_1h',
    },
    # N99.14: TimesFM ORB overlay tickets carry strategy_key 'orb' and levels_source orb_upstream
    'orb': {'ticket': True, 'levels_source_gap': False, 'producers': ('timesfm_scan (orb overlay)',)},
    'mean_reversion': {
        'ticket': True,
        'levels_source_gap': False,
        'producers': ('native_strategy_scan (structure_1h)',),
        'levels_source': 'structure_1h',
    },
}

KNOWN_LEVELS_SOURCE_GAPS: frozenset[str] = frozenset()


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

    def test_n100_native_families_declare_ticket_producers(self):
        for key in ('momentum', 'ta_barato', 'mean_reversion'):
            spec = CONTRACT[key]
            self.assertTrue(spec['ticket'], key)
            self.assertIn(spec['levels_source'], LEVELS_SOURCES_ALLOWED, key)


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


class N993OperatorTicketProducerTests(unittest.TestCase):
    """N99.3 (F-033): operator-priced tickets declare levels_source; missing prices are refused."""

    def setUp(self):
        apply_n102_fixtures(self)

    def test_prodigy_ticket_declares_operator_levels_source(self):
        from prodigy_paper_ingest import map_rank_to_signal

        body, err = map_rank_to_signal(
            {'provider_id': 'prov-1'},
            {'symbol': 'AAPL', 'side': 'buy', 'entry': '100', 'stop': '98', 'target': '104', 'quantity': 1},
            's' * 32,
        )
        self.assertIsNone(err)
        self.assertEqual(body['levels_source'], 'operator_ticket')
        self.assertIn(body['levels_source'], LEVELS_SOURCES_ALLOWED)

    def test_prodigy_ticket_without_stop_refused_and_no_body(self):
        from prodigy_paper_ingest import map_rank_to_signal

        body, err = map_rank_to_signal(
            {'provider_id': 'prov-1'},
            {'symbol': 'AAPL', 'side': 'buy', 'entry': '100', 'target': '104', 'quantity': 1},
            's' * 32,
        )
        self.assertIsNone(body)
        self.assertEqual(err, 'TICKET_FIELDS_REQUIRED')

    def test_prodigy_signed_ticket_with_levels_source_passes_signature(self):
        from prodigy_paper_ingest import map_rank_to_signal
        from signal_copy import canonical_payload, sign

        secret = 's' * 32
        body, _ = map_rank_to_signal(
            {'provider_id': 'prov-1'},
            {'symbol': 'AAPL', 'side': 'buy', 'entry': '100', 'stop': '98', 'target': '104', 'quantity': 1},
            secret,
        )
        unsigned = {k: v for k, v in body.items() if k != 'provider_signature'}
        self.assertEqual(body['provider_signature'], sign(unsigned, secret))
        self.assertTrue(canonical_payload(body))

    def _news_first_ticket(self):
        return {
            'symbol': 'AAPL', 'side': 'buy', 'asset_class': 'us_equity', 'event_id': 'sec-123',
            'primary_source_url': 'https://www.sec.gov/a',
            'event_verified_at_utc': '2026-10-28T16:00:00+00:00',
            'price_observed_at_utc': '2026-10-28T16:59:45+00:00',
            'entry': '100', 'stop': '98', 'target': '104', 'quantity': 2,
            'event_verified': True, 'reaction_confirmed': True, 'news_first': True,
        }

    def _gateway_env(self):
        return {
            'ALPACA_PAPER_TRADE': 'true', 'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'LIVE_TRADING_ENABLED': 'false', 'ALPACA_API_KEY': 'mock', 'ALPACA_SECRET_KEY': 'mock',
            'USD_BRL_REFERENCE': '5.0', 'PAPER_EXECUTION_ENABLED': 'false',
        }

    def test_news_first_preview_declares_operator_levels_source(self):
        from datetime import datetime, timezone

        from paper_gateway import process

        now = datetime(2026, 10, 28, 17, 0, tzinfo=timezone.utc)
        result = process(self._news_first_ticket(), self._gateway_env(), now=now)
        self.assertEqual(result['status'], 'PREVIEW_ONLY')
        self.assertEqual(result['orders_sent'], 0)
        self.assertEqual(result['levels_source'], 'operator_ticket')
        preview = result['order_preview']
        self.assertEqual(validate_ticket({
            'ticket_entry': preview['limit_price'],
            'ticket_stop': preview['stop_loss']['stop_price'],
            'ticket_target': preview['take_profit']['limit_price'],
            'levels_source': result['levels_source'],
        }), [])

    def test_news_first_without_stop_blocked_without_levels(self):
        from datetime import datetime, timezone

        from paper_gateway import process

        now = datetime(2026, 10, 28, 17, 0, tzinfo=timezone.utc)
        ticket = self._news_first_ticket()
        del ticket['stop']
        result = process(ticket, self._gateway_env(), now=now)
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertNotIn('levels_source', result)
        self.assertEqual(result['orders_sent'], 0)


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
