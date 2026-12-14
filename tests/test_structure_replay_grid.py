"""N98.2 — offline grid measurement (no network)."""

from __future__ import annotations

import copy
import unittest
from typing import Any

from structural_levels import StructureOutcome
from structure_replay_grid import (
    FRACTAL_ATR_KS,
    FRACTAL_PIVOT_NS,
    ZIGZAG_ATR_KS,
    ZIGZAG_M_MULTS,
    all_setting_keys,
    fractal_setting_keys,
    is_valid_coverage,
    levels_at_prefix,
    measure_series,
    sample_indices,
    zigzag_setting_keys,
)


def _synthetic_bars(n: int) -> list[dict[str, float]]:
    bars: list[dict[str, float]] = []
    price = 100.0
    for i in range(n):
        wobble = (i % 7) - 3
        c = price + wobble * 0.5
        h = c + 2.0
        l = c - 2.0
        bars.append({'h': h, 'l': l, 'c': c})
        price += 0.1 if i % 5 else -0.05
    return bars


class _StubExit:
    ATR_BARS = 14

    @staticmethod
    def atr_of(bars: list[dict[str, float]], n: int = 14) -> tuple[float, int]:
        trs: list[float] = []
        prev: float | None = None
        for b in bars:
            tr = float(b['h']) - float(b['l'])
            if prev is not None:
                tr = max(tr, abs(float(b['h']) - prev), abs(float(b['l']) - prev))
            trs.append(tr)
            prev = float(b['c'])
        use = trs[-n:]
        return sum(use) / len(use), len(use)


class StructureReplayGridTests(unittest.TestCase):
    def test_sample_indices_stride_and_min_prior(self):
        idx = sample_indices(250)
        self.assertTrue(all(i >= 100 for i in idx))
        self.assertEqual(idx[0], 100)
        self.assertEqual(idx[1], 112)

    def test_grid_covers_declared_n_m_k(self):
        fractal = fractal_setting_keys()
        zigzag = zigzag_setting_keys()
        self.assertEqual(len(fractal), len(FRACTAL_PIVOT_NS) * len(FRACTAL_ATR_KS))
        self.assertEqual(len(zigzag), len(ZIGZAG_M_MULTS) * len(ZIGZAG_ATR_KS))
        labels = {k.label() for k in all_setting_keys()}
        self.assertEqual(len(labels), len(fractal) + len(zigzag))

    def test_coverage_counts_target_fallback(self):
        ok = StructureOutcome(99.0, None, None, target_fallback=True)
        bad = StructureOutcome(None, None, 'NO_STRUCTURE')
        self.assertTrue(is_valid_coverage(ok))
        self.assertFalse(is_valid_coverage(bad))

    def test_no_look_ahead_at_sample_bar(self):
        bars = _synthetic_bars(180)
        stub = _StubExit()
        t = 100
        prefix = bars[: t + 1]
        key = all_setting_keys()[0]
        entry = float(prefix[-1]['c'])
        before = levels_at_prefix(prefix, side='long', entry=entry, key=key, exit_mod=stub)
        mutated = copy.deepcopy(bars)
        mutated[t + 1]['c'] = 1.0
        mutated[t + 1]['h'] = 5.0
        mutated[t + 1]['l'] = 0.5
        if t + 2 < len(mutated):
            mutated[t + 2]['c'] = 2.0
        after = levels_at_prefix(
            mutated[: t + 1],
            side='long',
            entry=entry,
            key=key,
            exit_mod=stub,
        )
        self.assertEqual(before, after)

    def test_measure_series_returns_buckets_for_all_settings(self):
        bars = _synthetic_bars(200)
        buckets, _dist = measure_series(bars, _StubExit())
        self.assertEqual(len(buckets), len(all_setting_keys()))
        for label, bucket in buckets.items():
            self.assertGreater(int(bucket['points']), 0)
            self.assertIn('coverage_pct', bucket)


if __name__ == '__main__':
    unittest.main()