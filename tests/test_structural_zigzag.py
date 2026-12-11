import math
import unittest

from structural_levels import (
    REASON_NO_STRUCTURE,
    REASON_PARAMS_UNSET,
    structure_levels_zigzag,
    zigzag_pivots,
)


def _bar(h: float, low: float, c: float) -> dict[str, float]:
    return {'h': h, 'l': low, 'c': c}


class ZigZagPivotsTests(unittest.TestCase):
    def test_uptrend_then_reversal_confirms_high_then_low(self):
        bars = [_bar(101, 100, 100.5)]
        for i in range(1, 8):
            base = 100 + i * 2
            bars.append(_bar(base + 1, base, base + 0.5))
        peak = bars[-1]
        bars.append(_bar(peak['h'] - 2, peak['l'] - 8, peak['c'] - 5))
        for j in range(3):
            prev = bars[-1]
            bars.append(_bar(prev['h'] - 2, prev['l'] - 2, prev['c'] - 2))
        pivots = zigzag_pivots(bars, threshold=5.0)
        types = [p[2] for p in pivots]
        self.assertIn('high', types)
        self.assertIn('low', types)
        high_px = next(p[1] for p in pivots if p[2] == 'high')
        low_px = next(p[1] for p in pivots if p[2] == 'low')
        self.assertGreater(high_px, low_px)
        self.assertEqual(sorted(p[0] for p in pivots), [p[0] for p in pivots])

    def test_chop_below_threshold_yields_no_pivots(self):
        bars = [
            _bar(100.5, 99.5, 100),
            _bar(101.0, 99.0, 100),
            _bar(100.5, 99.5, 100),
            _bar(101.0, 99.0, 100),
            _bar(100.5, 99.5, 100),
        ]
        self.assertEqual(zigzag_pivots(bars, threshold=5.0), [])

    def test_spike_reversal_under_threshold_ignored(self):
        bars = [
            _bar(101, 100, 100.5),
            _bar(101, 100, 100.5),
            _bar(103, 100, 101),
            _bar(101, 100, 100.5),
            _bar(101, 100, 100.5),
        ]
        self.assertEqual(zigzag_pivots(bars, threshold=5.0), [])

    def test_larger_threshold_fewer_pivots_monotone(self):
        bars = [_bar(101, 100, 100.5)]
        for i in range(1, 20):
            if i % 2 == 1:
                base = 100 + i
                bars.append(_bar(base + 3, base, base + 1))
            else:
                base = 100 + i
                bars.append(_bar(base + 1, base - 6, base - 3))
        small = zigzag_pivots(bars, threshold=4.0)
        large = zigzag_pivots(bars, threshold=8.0)
        self.assertGreaterEqual(len(small), len(large))

    def test_invalid_threshold_raises(self):
        bars = [_bar(11, 10, 10.5)]
        with self.assertRaises(ValueError):
            zigzag_pivots(bars, threshold=0)
        with self.assertRaises(ValueError):
            zigzag_pivots(bars, threshold=-1)
        with self.assertRaises(ValueError):
            zigzag_pivots(bars, threshold=math.nan)

    def test_empty_returns_empty(self):
        self.assertEqual(zigzag_pivots([], threshold=1.0), [])


class StructureLevelsZigZagTests(unittest.TestCase):
    def _swing_fixture(self) -> list[dict[str, float]]:
        bars = [_bar(101, 100, 100.5) for _ in range(3)]
        bars.append(_bar(101, 95, 98))
        bars.extend(_bar(101, 100, 100.5) for _ in range(2))
        bars.append(_bar(115, 110, 112))
        bars.extend(_bar(112, 110, 111) for _ in range(3))
        bars.append(_bar(105, 100, 102))
        bars.extend(_bar(103, 100, 101) for _ in range(4))
        return bars

    def test_long_stop_and_target_from_zigzag_pivots(self):
        bars = self._swing_fixture()
        threshold = 5.0
        entry = 105.0
        pivots = zigzag_pivots(bars, threshold)
        lows = [p for p in pivots if p[2] == 'low']
        highs = [p for p in pivots if p[2] == 'high']
        last_low_below = max((p for p in lows if p[1] < entry), key=lambda p: p[0], default=None)
        nearest_high_above = min((p for p in highs if p[1] > entry), key=lambda p: p[1], default=None)
        self.assertIsNotNone(last_low_below)
        out = structure_levels_zigzag(
            bars,
            side='long',
            entry=entry,
            threshold=threshold,
            atr_k=1.0,
            atr=2.0,
        )
        self.assertIsNone(out.reason)
        self.assertEqual(out.stop, last_low_below[1] - 2.0)
        if nearest_high_above:
            self.assertEqual(out.target, nearest_high_above[1])
            self.assertFalse(out.target_fallback)
        else:
            self.assertTrue(out.target_fallback)

    def test_short_mirror(self):
        bars = self._swing_fixture()
        threshold = 5.0
        entry = 111.0
        pivots = zigzag_pivots(bars, threshold)
        highs = [p for p in pivots if p[2] == 'high']
        lows = [p for p in pivots if p[2] == 'low']
        last_high_above = max((p for p in highs if p[1] > entry), key=lambda p: p[0], default=None)
        nearest_low_below = max((p for p in lows if p[1] < entry), key=lambda p: p[1], default=None)
        self.assertIsNotNone(last_high_above)
        out = structure_levels_zigzag(
            bars,
            side='short',
            entry=entry,
            threshold=threshold,
            atr_k=0.5,
            atr=4.0,
        )
        self.assertIsNone(out.reason)
        self.assertEqual(out.stop, last_high_above[1] + 2.0)
        if nearest_low_below:
            self.assertEqual(out.target, nearest_low_below[1])

    def test_missing_structure_returns_no_structure(self):
        bars = [_bar(10 + i, 9 + i, 9.5 + i) for i in range(12)]
        out = structure_levels_zigzag(
            bars,
            side='long',
            entry=50.0,
            threshold=3.0,
            atr_k=1.0,
            atr=1.0,
        )
        self.assertEqual(out.reason, REASON_NO_STRUCTURE)
        self.assertIsNone(out.stop)

    def test_non_positive_atr_params_unset(self):
        bars = self._swing_fixture()
        base = dict(
            bars=bars,
            side='long',
            entry=105.0,
            threshold=5.0,
        )
        out_k = structure_levels_zigzag(**base, atr_k=0, atr=1.0)
        self.assertEqual(out_k.reason, REASON_PARAMS_UNSET)
        out_a = structure_levels_zigzag(**base, atr_k=1.0, atr=-1.0)
        self.assertEqual(out_a.reason, REASON_PARAMS_UNSET)


if __name__ == '__main__':
    unittest.main()