"""N100.4 — Tá Barato long/short tickets (offline)."""
from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from market_opportunities import build_ta_barato_ticket, inspect  # noqa: E402


def _upstream_ready() -> bool:
    root = Path(os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root / 'trader-exit' / 'exit.py').is_file()


def _series_bars(closes: list[float]) -> list[dict]:
    start = datetime(2026, 1, 2, 15, 0, tzinfo=timezone.utc)
    bars = []
    for i, close in enumerate(closes):
        at = (start + timedelta(minutes=i)).isoformat()
        bars.append(
            {
                'at': at,
                'close': close,
                'high': close + 0.6,
                'low': close - 0.6,
                'volume': 1000.0,
            },
        )
    return bars


def _long_item() -> dict:
    swing = []
    price = 100.0
    direction = 1
    for _ in range(30):
        price += direction * 2.0
        if price >= 118:
            price, direction = 118.0, -1
        elif price <= 92:
            price, direction = 92.0, 1
        swing.append(price)
    closes = swing + [100.0, 100.0, 100.0, 100.0, 100.0, 93.0, 94.0]
    return {
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'bars': _series_bars(closes),
        'quality_verified': True,
        'event_reviewed': False,
    }


def _short_item() -> dict:
    swing = []
    price = 100.0
    direction = 1
    for _ in range(30):
        price += direction * 2.0
        if price >= 118:
            price, direction = 118.0, -1
        elif price <= 92:
            price, direction = 92.0, 1
        swing.append(price)
    closes = swing + [100.0, 100.0, 100.0, 100.0, 100.0, 107.5, 105.0]
    return {
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'bars': _series_bars(closes),
        'quality_verified': True,
        'event_reviewed': True,
    }


def _operation_params() -> dict:
    return {
        'structure_detector': 'zigzag',
        'structure_pivot_bars': None,
        'structure_zigzag_m': 2.0,
        'structure_atr_k': 1.0,
        'target_r': 2.0,
        'min_reward_risk': 0.1,
    }


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class TaBaratoTicketTests(unittest.TestCase):
    def test_long_drop_and_rebound_calls_structural_levels(self):
        out = build_ta_barato_ticket(_long_item(), side='buy', operation_params=_operation_params())
        self.assertTrue(out.get('ok'), out)
        ticket = out['ticket']
        self.assertEqual(ticket['strategy_key'], 'ta_barato')
        self.assertEqual(ticket['side'], 'buy')
        self.assertEqual(ticket['levels_source'], 'structure_1h')
        self.assertLess(ticket['ticket_stop'], ticket['ticket_entry'])

    def test_short_rise_and_rejection_mirrors_thresholds(self):
        out = build_ta_barato_ticket(_short_item(), side='sell', operation_params=_operation_params())
        self.assertTrue(out.get('ok'), out)
        ticket = out['ticket']
        self.assertEqual(ticket['side'], 'sell')
        self.assertGreater(ticket['ticket_stop'], ticket['ticket_entry'])
        self.assertLess(ticket['ticket_target'], ticket['ticket_entry'])

    def test_unset_structure_params_refuse(self):
        out = build_ta_barato_ticket(_long_item(), side='buy', operation_params={'structure_detector': 'zigzag'})
        self.assertFalse(out.get('ok'))
        self.assertIn(out.get('reason'), ('STRUCTURE_PARAMS_UNSET', 'STRUCTURE_ZIGZAG_M_UNSET', 'STRUCTURE_ATR_K_UNSET'))

    def test_catalyst_flag_does_not_block_under_recommendation(self):
        item = _long_item()
        item['event_reviewed'] = False
        screen = inspect(item)
        self.assertIn('CATALYST_NOT_REVIEWED', screen['issues'])
        out = build_ta_barato_ticket(item, side='buy', operation_params=_operation_params())
        self.assertTrue(out.get('ok'), out)

    def test_d_tb_flags_block_both_sides(self):
        for code in ('VOLATILITY_UNAVAILABLE', 'REVERSAL_UNCONFIRMED', 'DROP_BELOW_RADAR_THRESHOLD'):
            for side, target, item in (
                ('buy', 'market_opportunities.inspect', _long_item()),
                ('sell', 'market_opportunities.screen_ta_barato_short', _short_item()),
            ):
                with self.subTest(code=code, side=side):
                    with patch(target, return_value={'issues': ['CATALYST_NOT_REVIEWED', code]}):
                        out = build_ta_barato_ticket(item, side=side, operation_params=_operation_params())
                    self.assertFalse(out.get('ok'), out)
                    self.assertEqual(out.get('reason'), code)

    def test_inspect_stays_shadow_orders_sent_zero(self):
        screen = inspect(_long_item())
        self.assertEqual(screen['orders_sent'], 0)
        self.assertEqual(screen['mode'], 'SHADOW_ONLY')
