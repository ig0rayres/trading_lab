import unittest

from structural_levels import (
    REASON_NO_STRUCTURE,
    REASON_PARAMS_UNSET,
    structure_coverage_summary,
    structure_levels,
    stop_inside_forecast_band,
)


def _bar(h: float, low: float, c: float) -> dict[str, float]:
    return {'h': h, 'l': low, 'c': c}


class StructuralLevelsTests(unittest.TestCase):
    def test_long_finds_swing_low_and_target_with_explicit_pivot(self):
        bars = [
            _bar(110, 100, 105),
            _bar(110, 100, 105),
            _bar(110, 100, 105),
            _bar(110, 100, 105),
            _bar(60, 50, 55),
            _bar(110, 100, 105),
            _bar(110, 100, 105),
            _bar(160, 140, 150),
            _bar(110, 100, 105),
            _bar(110, 100, 105),
        ]
        pivot = 2
        out = structure_levels(
            bars,
            side='long',
            entry=105.0,
            pivot_bars=pivot,
            atr_k=1.0,
            atr=2.0,
        )
        self.assertIsNone(out.reason)
        self.assertEqual(out.stop, 48.0)
        self.assertEqual(out.target, 160.0)
        self.assertFalse(out.target_fallback)

    def test_no_confirmed_swing_returns_no_structure(self):
        bars = [_bar(10 + i, 9 + i, 9.5 + i) for i in range(10)]
        out = structure_levels(
            bars,
            side='long',
            entry=20.0,
            pivot_bars=2,
            atr_k=1.0,
            atr=1.0,
        )
        self.assertIsNone(out.stop)
        self.assertIsNone(out.target)
        self.assertEqual(out.reason, REASON_NO_STRUCTURE)

    def test_missing_pivot_returns_params_unset(self):
        bars = [_bar(11, 10, 10.5) for _ in range(8)]
        out = structure_levels(
            bars,
            side='long',
            entry=10.5,
            pivot_bars=None,
            atr_k=1.0,
            atr=1.0,
        )
        self.assertIsNone(out.stop)
        self.assertEqual(out.reason, REASON_PARAMS_UNSET)

    def test_stop_inside_band_helper(self):
        self.assertTrue(stop_inside_forecast_band(50.0, stop_ref=45.0, q90_max=55.0))
        self.assertFalse(stop_inside_forecast_band(44.0, stop_ref=45.0, q90_max=55.0))

    def test_coverage_summary_counts_reasons(self):
        pivot = 24
        flat_ok = [_bar(110, 100, 105) for _ in range(89)]
        flat_ok[40] = _bar(60, 50, 55)
        flat_ok[70] = _bar(160, 140, 150)
        low_coverage = [_bar(10 + i, 9 + i, 9.5 + i) for i in range(49)]
        rows = [
            {
                'bars': flat_ok,
                'side': 'long',
                'entry': 105.0,
                'pivot_bars': pivot,
                'atr_k': 1.0,
                'atr': 1.0,
            },
            {
                'bars': low_coverage,
                'side': 'long',
                'entry': 20.0,
                'pivot_bars': pivot,
                'atr_k': 1.0,
                'atr': 1.0,
            },
            {
                'bars': flat_ok,
                'side': 'long',
                'entry': 105.0,
                'pivot_bars': None,
                'atr_k': 1.0,
                'atr': 1.0,
            },
        ]
        summary = structure_coverage_summary(rows)
        self.assertEqual(summary['total'], 3)
        self.assertEqual(summary['valid'], 1)
        self.assertEqual(summary['reasons'][REASON_NO_STRUCTURE], 1)
        self.assertEqual(summary['reasons'][REASON_PARAMS_UNSET], 1)


if __name__ == '__main__':
    unittest.main()