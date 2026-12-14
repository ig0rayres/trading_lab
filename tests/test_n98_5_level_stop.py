"""N98.5 — research level strategies: stop = broken level - K x daily ATR (K=1), not pct:1.

Before: pct:1 (percent under entry). After: price:X computed from the level and prior-session ATR.
Research only; no paper path touched.
"""

from __future__ import annotations

import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import history
import multistrategy as ms

NY = ZoneInfo('America/New_York')


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


class _EntryFake:
    @staticmethod
    def session(d):
        return (dt.time(9, 30), dt.time(16, 0)) if d.weekday() < 5 else None

    @staticmethod
    def evaluate(chart, now_utc, **kwargs):
        return {
            'status': 'triggered',
            'trigger': {'close_time': '09:50'},
            'opening_range': {'high': 101.0, 'low': 99.0, 'complete': True, 'bars': 3},
        }


class _BudgetFake:
    @staticmethod
    def size_trade(plan, cfg, **kw):
        return {'qty': 10, 'refusal': None}

    @staticmethod
    def bracket_order(x):
        return {'symbol': 'TEST', 'qty': '10'}


class _RiskFake:
    @staticmethod
    def check(orders, cfg, **kw):
        return {'results': [{'verdict': 'PASS', 'reasons': []}]}


def _session_chart(date: dt.date) -> dict:
    bars = []
    for i in range(78):
        t = dt.datetime.combine(date, dt.time(9, 30), NY) + dt.timedelta(minutes=5 * i)
        hi = 103.0 if i >= 3 else 101.0
        lo = 102.0 if i >= 3 else 99.0
        op = 102.5 if i >= 3 else 100.0
        close = 102.7 if i >= 3 else 100.0
        if i == 3:
            hi, lo, op, close = 102.5, 100.0, 101.5, 102.0
        bars.append({'t': int(t.timestamp()), 'o': op, 'h': hi, 'l': lo, 'c': close, 'v': 100})
    return {'symbol': 'TEST', 'bars': bars}


def _completed(n_days: int, end: dt.date, high: float = 101.0, low: float = 99.0) -> dict:
    out = {}
    for k in range(n_days, 0, -1):
        day = end - dt.timedelta(days=k)
        out[day] = [
            {'high': high + (k % 3) * 0.5, 'low': low - (k % 2) * 0.5, 'close': 100.0 + (k % 4) * 0.25}
            for _ in range(3)
        ]
    return out


class N985StrategyDeclarationTests(unittest.TestCase):
    def test_no_percent_stop_rule_left_in_research_strategies(self):
        for name, cfg in ms.STRATEGIES.items():
            self.assertNotIn('pct', cfg['stop_rule'], name)

    def test_level_strategies_use_level_katr(self):
        level_keys = [n for n, c in ms.STRATEGIES.items() if c.get('lookback')]
        self.assertEqual(len(level_keys), 5)
        for name in level_keys:
            self.assertEqual(ms.STRATEGIES[name]['stop_rule'], ms.LEVEL_STOP_RULE, name)
        self.assertEqual(ms.LEVEL_ATR_K, 1.0)

    def test_orb_stop_rules_unchanged(self):
        self.assertEqual(ms.STRATEGIES['orb_15_mid']['stop_rule'], 'or-mid')
        self.assertEqual(ms.STRATEGIES['orb_15_low']['stop_rule'], 'or-low')


class N985LevelStopTokenTests(unittest.TestCase):
    def test_level_minus_k_atr(self):
        self.assertEqual(ms.level_stop_token(102.0, 2.0, 1.0), 'price:100.0000')

    def test_missing_level_refused_with_reason(self):
        self.assertEqual(ms.level_stop_token(None, 2.0), 'INSUFFICIENT_PAST_COMPLETE_SESSIONS')

    def test_missing_atr_refused_with_reason(self):
        self.assertEqual(ms.level_stop_token(102.0, None), 'NO_DAILY_ATR')

    def test_non_positive_stop_refused_with_reason(self):
        self.assertEqual(ms.level_stop_token(1.0, 5.0), 'STOP_NON_POSITIVE')


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N985PriorDailyAtrTests(unittest.TestCase):
    def setUp(self):
        from original import load_original

        self.orig = load_original()

    def test_no_look_ahead_from_future_session(self):
        date = dt.date(2026, 10, 19)
        completed = _completed(20, date)
        base = ms.prior_daily_atr(self.orig, completed, date)
        self.assertIsNotNone(base)
        completed_future = dict(completed)
        completed_future[date] = [{'high': 999.0, 'low': 1.0, 'close': 500.0}]
        completed_future[date + dt.timedelta(days=1)] = [{'high': 999.0, 'low': 1.0, 'close': 500.0}]
        self.assertEqual(ms.prior_daily_atr(self.orig, completed_future, date), base)

    def test_too_few_sessions_is_none(self):
        date = dt.date(2026, 10, 19)
        self.assertIsNone(ms.prior_daily_atr(self.orig, _completed(5, date), date))


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N985ReplayBeforeAfterTests(unittest.TestCase):
    """Same session, real upstream exit: the stop moves from entry*(1-1%) to the level-based price."""

    def setUp(self):
        from original import load_original

        real = load_original()
        self.orig = SimpleNamespace(
            entry=_EntryFake(),
            exit=real.exit,
            budget=_BudgetFake(),
            risk=_RiskFake(),
            commit='test',
        )
        self.date = dt.date(2026, 10, 19)
        self.chart = _session_chart(self.date)
        self.bars, err = history.session_bars(self.orig, self.chart, self.date)
        self.assertIsNone(err)

    def test_percent_rule_is_no_longer_accepted(self):
        with self.assertRaisesRegex(ValueError, 'UNSUPPORTED_STOP_RULE'):
            history.simulate_day(self.orig, self.chart, self.bars, self.date, 2, stop_rule='pct:1')

    def test_before_percent_vs_after_level_stop(self):
        # Before (removed rule), computed by the same upstream exit module for reference.
        before_plan = self.orig.exit.compute(
            102.5,
            *self.orig.exit.parse_stop('pct:1'),
            *self.orig.exit.parse_target('2R'),
        )
        # After: level 102.0 minus 1 x daily ATR 2.0 -> 100.00 stop.
        token = ms.level_stop_token(102.0, 2.0, 1.0)
        row = history.simulate_day(
            self.orig, self.chart, self.bars, self.date, 2, stop_rule=token,
        )
        self.assertIsNotNone(row)
        self.assertAlmostEqual(float(row['stop']), 100.0, places=2)
        self.assertNotAlmostEqual(float(before_plan['stop']), float(row['stop']), places=2)

    def test_variants_emits_level_minus_atr_stop(self):
        completed = _completed(20, self.date)
        rows, skips = ms.variants(
            self.orig, self.chart, self.bars, self.date, completed,
            ['prev_high_breakout'], [2.0], 5, 5, 5000,
        )
        self.assertEqual(skips, [])
        self.assertEqual(len(rows), 1)
        level = ms.previous_level(completed, self.date, 1)
        atr = ms.prior_daily_atr(self.orig, completed, self.date)
        self.assertAlmostEqual(float(rows[0]['stop']), level - atr, places=1)

    def test_variants_refuses_with_reason_without_past_sessions(self):
        rows, skips = ms.variants(
            self.orig, self.chart, self.bars, self.date, {},
            ['prev_high_breakout'], [2.0], 5, 5, 5000,
        )
        self.assertEqual(rows, [])
        self.assertEqual(skips[0]['reason'], 'INSUFFICIENT_PAST_COMPLETE_SESSIONS')


if __name__ == '__main__':
    unittest.main()
