"""N100.3 — momentum buy/sell tickets from lab rules (offline)."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from lab import build_momentum_ticket, momentum_short_signal, signal  # noqa: E402


def _bar(day: str, k: int, c: float, v: float = 100.0) -> dict:
    return {
        'timestamp': f'{day}T{9 + k // 30:02d}:{(k % 30) * 2:02d}:00-04:00',
        'session': day,
        'open': c,
        'high': c + 0.5,
        'low': c - 0.5,
        'close': c,
        'volume': v,
    }


def _momentum_fixture(swing: bool = True, tail=None) -> list[dict]:
    path1 = (
        [100, 99, 98, 97, 96, 95, 96, 97, 98, 99, 100, 101, 102, 101, 100, 99, 100, 101, 102, 103]
        if swing
        else [80.0 + i for i in range(20)]
    )
    bars = [_bar('2026-10-19', k, c) for k, c in enumerate(path1)]
    base = 103.0 if swing else 100.0
    path2 = [base] * 8 + [base + 2] + (tail if tail is not None else [base + 2.5] * 7)
    bars += [_bar('2026-10-20', k, c, 300.0 if k == 8 else 100.0) for k, c in enumerate(path2)]
    return bars


def _upstream_ready() -> bool:
    root = Path(os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root / 'trader-exit' / 'exit.py').is_file()


def _production_momentum_day_bars(side: str = 'buy') -> list[dict]:
    """Signal on last completed bar of 2026-10-20 (native producer path)."""
    prefix = [b for b in _momentum_fixture() if b['session'] == '2026-10-19']
    day = '2026-10-20'
    if side == 'buy':
        sess = [_bar(day, k, 100.0 + k * 0.1, 100.0) for k in range(14)]
        sess.append(_bar(day, 14, 106.0, 500.0))
        sess.append(_bar(day, 15, 106.5, 100.0))
    else:
        sess = [_bar(day, k, 110.0 - k * 0.1, 100.0) for k in range(14)]
        sess.append(_bar(day, 14, 94.0, 500.0))
        sess.append(_bar(day, 15, 93.5, 100.0))
    return prefix + sess


def _short_momentum_fixture(*, swing: bool = True) -> list[dict]:
    """Mirror of _momentum_fixture: rally then breakdown with volume."""
    if swing:
        path1 = [100, 101, 102, 103, 104, 105, 104, 103, 102, 101, 100, 99, 98, 97, 96, 97, 98, 99, 100, 101]
    else:
        path1 = [120.0 - i for i in range(20)]
    bars = [_bar('2026-10-19', k, c) for k, c in enumerate(path1)]
    base = 97.0 if swing else 100.0
    path2 = [base] * 8 + [base - 2] + [base - 2.5] * 7
    bars += [_bar('2026-10-20', k, c, 300.0 if k == 8 else 100.0) for k, c in enumerate(path2)]
    return bars


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class MomentumTicketTests(unittest.TestCase):
    def setUp(self) -> None:
        from original import load_original

        self.exit = load_original().exit

    def test_long_uses_existing_rule_and_next_open(self):
        bars = _momentum_fixture()
        session = [b for b in bars if b['session'] == '2026-10-20']
        signal_idx = 8
        self.assertTrue(signal('momentum', session, signal_idx))
        out = build_momentum_ticket(bars, side='buy', exit_mod=self.exit)
        self.assertTrue(out.get('ok'), out)
        ticket = out['ticket']
        self.assertEqual(ticket['strategy_key'], 'momentum')
        self.assertEqual(ticket['side'], 'buy')
        self.assertEqual(ticket['levels_source'], 'lab_momentum')
        self.assertEqual(ticket['ticket_entry'], session[signal_idx + 1]['open'])
        risk = ticket['ticket_entry'] - ticket['ticket_stop']
        self.assertAlmostEqual(ticket['ticket_target'], ticket['ticket_entry'] + 1.5 * risk)
        self.assertNotIn('orders_sent', ticket)

    def test_short_mirrors_close_volume_and_swing_high(self):
        bars = _short_momentum_fixture()
        session = [b for b in bars if b['session'] == '2026-10-20']
        signal_idx = 8
        self.assertTrue(momentum_short_signal(session, signal_idx))
        self.assertFalse(signal('momentum', session, signal_idx))
        out = build_momentum_ticket(bars, side='sell', exit_mod=self.exit)
        self.assertTrue(out.get('ok'), out)
        ticket = out['ticket']
        self.assertEqual(ticket['side'], 'sell')
        self.assertGreater(ticket['ticket_stop'], ticket['ticket_entry'])
        self.assertLess(ticket['ticket_target'], ticket['ticket_entry'])
        risk = ticket['ticket_stop'] - ticket['ticket_entry']
        self.assertAlmostEqual(ticket['ticket_target'], ticket['ticket_entry'] - 1.5 * risk)

    def test_missing_structure_refuses_both_sides(self):
        for side in ('buy', 'sell'):
            fixture = _momentum_fixture(swing=False) if side == 'buy' else _short_momentum_fixture(swing=False)
            out = build_momentum_ticket(fixture, side=side, exit_mod=self.exit)
            self.assertFalse(out.get('ok'))
            self.assertEqual(out.get('reason'), 'NO_STRUCTURE')

    def test_production_path_last_bar_today_buy_and_sell(self):
        day = '2026-10-20'
        for side in ('buy', 'sell'):
            bars = _production_momentum_day_bars(side)
            session = [b for b in bars if b['session'] == day]
            signal_idx = len(session) - 2
            out = build_momentum_ticket(
                bars,
                side=side,
                exit_mod=self.exit,
                session_day=day,
                last_completed_bar_only=True,
            )
            self.assertTrue(out.get('ok'), out)
            ticket = out['ticket']
            self.assertEqual(ticket['side'], side)
            self.assertEqual(ticket['ticket_entry'], session[signal_idx + 1]['open'])
            risk = (
                (ticket['ticket_entry'] - ticket['ticket_stop'])
                if side == 'buy'
                else (ticket['ticket_stop'] - ticket['ticket_entry'])
            )
            expected_target = (
                ticket['ticket_entry'] + 1.5 * risk
                if side == 'buy'
                else ticket['ticket_entry'] - 1.5 * risk
            )
            self.assertAlmostEqual(ticket['ticket_target'], expected_target)