"""N97.6 — structural SL/TP coverage on fixed ~1mo hourly fixtures (pivot 24, no network)."""

from __future__ import annotations

import unittest

from structural_levels import (
    REASON_NO_STRUCTURE,
    REASON_PARAMS_UNSET,
    confirmed_swing_highs,
    confirmed_swing_lows,
    structure_coverage_summary,
    structure_levels,
)

# ~147 one-hour bars in a 1mo equity window (operator decision: keep 1mo, not 3mo).
ONE_MONTH_HOURLY_BAR_COUNT = 147
STRUCTURE_PIVOT_BARS = 24
FIXTURE_ATR_K = 0.5
FIXTURE_ATR = 2.0


def _bar(h: float, low: float, c: float) -> dict[str, float]:
    return {"h": h, "l": low, "c": c}


def _month_flat_baseline() -> list[dict[str, float]]:
    return [
        _bar(102.0, 100.0, 101.0) for _ in range(ONE_MONTH_HOURLY_BAR_COUNT)
    ]


def _month_with_confirmed_swings() -> list[dict[str, float]]:
    bars = _month_flat_baseline()
    for pivot_idx in (55, 85, 110):
        bars[pivot_idx] = _bar(102.0, 80.0, 91.0)
        peak_idx = pivot_idx + 8
        if peak_idx < ONE_MONTH_HOURLY_BAR_COUNT - STRUCTURE_PIVOT_BARS:
            bars[peak_idx] = _bar(125.0, 100.0, 112.5)
    return bars


def _month_trend_no_pivots() -> list[dict[str, float]]:
    return [
        _bar(100.0 + i * 0.3, 99.0 + i * 0.3, 99.5 + i * 0.3)
        for i in range(ONE_MONTH_HOURLY_BAR_COUNT)
    ]


def _month_long_target_fallback() -> list[dict[str, float]]:
    bars = _month_flat_baseline()
    bars[72] = _bar(102.0, 70.0, 86.0)
    return bars


def _row(
    bars: list[dict[str, float]],
    *,
    side: str,
    entry: float,
    pivot_bars: int | None = STRUCTURE_PIVOT_BARS,
) -> dict[str, object]:
    return {
        "bars": bars,
        "side": side,
        "entry": entry,
        "pivot_bars": pivot_bars,
        "atr_k": FIXTURE_ATR_K,
        "atr": FIXTURE_ATR,
    }


def _replay_rows_rich() -> list[dict[str, object]]:
    swing = _month_with_confirmed_swings()
    fallback = _month_long_target_fallback()
    trend = _month_trend_no_pivots()
    entry = swing[-1]["c"]
    trend_entry = trend[-1]["c"]
    return [
        _row(swing, side="long", entry=entry),
        _row(swing, side="short", entry=entry),
        _row(fallback, side="long", entry=entry),
        _row(trend, side="long", entry=trend_entry),
        _row(trend, side="short", entry=trend_entry),
        _row(swing, side="long", entry=entry, pivot_bars=None),
    ]


def _replay_rows_sparse() -> list[dict[str, object]]:
    trend = _month_trend_no_pivots()
    return [_row(trend, side="long", entry=101.0) for _ in range(5)]


class StructuralCoverageReplayTests(unittest.TestCase):
    def test_fixture_matches_one_month_hourly_length(self):
        self.assertEqual(len(_month_flat_baseline()), ONE_MONTH_HOURLY_BAR_COUNT)
        self.assertEqual(len(_month_with_confirmed_swings()), ONE_MONTH_HOURLY_BAR_COUNT)

    def test_confirmed_swings_pivot_24_on_month_fixture(self):
        bars = _month_with_confirmed_swings()
        lows = confirmed_swing_lows(bars, STRUCTURE_PIVOT_BARS)
        highs = confirmed_swing_highs(bars, STRUCTURE_PIVOT_BARS)
        self.assertEqual(len(lows), 3)
        self.assertEqual(len(highs), 3)
        self.assertGreater(lows[-1][0], lows[0][0])
        self.assertGreater(highs[-1][0], highs[0][0])

    def test_structure_long_short_and_target_fallback_on_fixture(self):
        bars = _month_with_confirmed_swings()
        entry = bars[-1]["c"]
        long_out = structure_levels(
            bars,
            side="long",
            entry=entry,
            pivot_bars=STRUCTURE_PIVOT_BARS,
            atr_k=FIXTURE_ATR_K,
            atr=FIXTURE_ATR,
        )
        short_out = structure_levels(
            bars,
            side="short",
            entry=entry,
            pivot_bars=STRUCTURE_PIVOT_BARS,
            atr_k=FIXTURE_ATR_K,
            atr=FIXTURE_ATR,
        )
        self.assertIsNone(long_out.reason)
        self.assertIsNotNone(long_out.stop)
        self.assertIsNotNone(long_out.target)
        self.assertFalse(long_out.target_fallback)
        self.assertIsNone(short_out.reason)
        self.assertIsNotNone(short_out.stop)
        self.assertIsNotNone(short_out.target)

        fallback_bars = _month_long_target_fallback()
        fb_out = structure_levels(
            fallback_bars,
            side="long",
            entry=entry,
            pivot_bars=STRUCTURE_PIVOT_BARS,
            atr_k=FIXTURE_ATR_K,
            atr=FIXTURE_ATR,
        )
        self.assertTrue(fb_out.target_fallback)
        self.assertIsNone(fb_out.target)
        self.assertIsNotNone(fb_out.stop)

    def test_replay_rich_fixture_reports_coverage_pct(self):
        summary = structure_coverage_summary(_replay_rows_rich())
        self.assertEqual(summary["total"], 6)
        self.assertEqual(summary["valid"], 3)
        self.assertAlmostEqual(summary["coverage_pct"], 50.0)
        self.assertEqual(summary["reasons"][REASON_NO_STRUCTURE], 2)
        self.assertEqual(summary["reasons"][REASON_PARAMS_UNSET], 1)

    def test_replay_sparse_trend_fixture_has_zero_coverage(self):
        summary = structure_coverage_summary(_replay_rows_sparse())
        self.assertEqual(summary["total"], 5)
        self.assertEqual(summary["valid"], 0)
        self.assertEqual(summary["coverage_pct"], 0.0)
        self.assertEqual(summary["reasons"], {REASON_NO_STRUCTURE: 5})

    def test_trend_fixture_has_no_confirmed_swings_at_pivot_24(self):
        bars = _month_trend_no_pivots()
        self.assertEqual(confirmed_swing_lows(bars, STRUCTURE_PIVOT_BARS), [])
        self.assertEqual(confirmed_swing_highs(bars, STRUCTURE_PIVOT_BARS), [])


if __name__ == "__main__":
    unittest.main()