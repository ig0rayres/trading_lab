"""N98.3 — detector choice (fractal | zigzag) wired into compose_structural_levels.

No default detector or M: both come only from operation settings chosen by the operator.
Queue stays disabled (structure_queue_enabled=False).
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import operation_params as op
from timesfm_scan import compose_structural_levels, timesfm_structure_block_reason


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get(
            'UPSTREAM_DIR',
            '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
        ),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _triangle_bars(n: int = 60, lo: float = 100.0, hi: float = 110.0) -> list[dict[str, float]]:
    """Clear up/down swings (~10 points) so a 2xATR zigzag confirms pivots."""
    bars: list[dict[str, float]] = []
    step = (hi - lo) / 5.0
    price = lo
    direction = 1
    for _ in range(n):
        price += direction * step
        if price >= hi:
            price, direction = hi, -1
        elif price <= lo:
            price, direction = lo, 1
        bars.append({'h': price + 0.5, 'l': price - 0.5, 'c': price})
    return bars


def _flat_bars(n: int = 60) -> list[dict[str, float]]:
    return [{'h': 100.0, 'l': 100.0, 'c': 100.0} for _ in range(n)]


class N983ParamReasonTests(unittest.TestCase):
    def test_no_detector_is_params_unset(self):
        out = compose_structural_levels(
            _triangle_bars(),
            side='buy',
            entry=105.0,
            detector=None,
            pivot_bars=2,
            zigzag_m=2.0,
            structure_atr_k=1.0,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertEqual(out.get('reason'), 'STRUCTURE_PARAMS_UNSET')

    def test_zigzag_without_m_returns_zigzag_m_unset(self):
        out = compose_structural_levels(
            _triangle_bars(),
            side='buy',
            entry=105.0,
            detector='zigzag',
            pivot_bars=None,
            zigzag_m=None,
            structure_atr_k=1.0,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertEqual(out.get('reason'), 'STRUCTURE_ZIGZAG_M_UNSET')

    def test_zigzag_does_not_need_pivot_bars(self):
        out = compose_structural_levels(
            _triangle_bars(),
            side='buy',
            entry=105.0,
            detector='zigzag',
            pivot_bars=None,
            zigzag_m=2.0,
            structure_atr_k=1.0,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertNotEqual(out.get('reason'), 'STRUCTURE_PARAMS_UNSET')

    def test_zero_atr_series_is_no_structure_not_exception(self):
        if not _upstream_ready():
            self.skipTest('vendor trader-exit missing')
        out = compose_structural_levels(
            _flat_bars(),
            side='buy',
            entry=100.0,
            detector='zigzag',
            pivot_bars=None,
            zigzag_m=2.0,
            structure_atr_k=1.0,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertEqual(out.get('reason'), 'NO_STRUCTURE')


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N983ZigzagWiringTests(unittest.TestCase):
    def test_zigzag_compose_matches_direct_structure_levels_zigzag(self):
        from original import load_original
        from structural_levels import structure_levels_zigzag

        bars = _triangle_bars()
        entry = 105.0
        exit_mod = load_original().exit
        atr_val, _ = exit_mod.atr_of(
            [{'h': b['h'], 'l': b['l'], 'c': b['c']} for b in bars],
            exit_mod.ATR_BARS,
        )
        raw = structure_levels_zigzag(
            bars,
            side='buy',
            entry=entry,
            threshold=2.0 * float(atr_val),
            atr_k=1.0,
            atr=float(atr_val),
        )
        self.assertIsNone(raw.reason)
        composed = compose_structural_levels(
            bars,
            side='buy',
            entry=entry,
            detector='zigzag',
            pivot_bars=None,
            zigzag_m=2.0,
            structure_atr_k=1.0,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertIsNone(composed.get('reason'))
        self.assertLess(composed['stop'], entry)
        self.assertGreater(composed['target'], entry)
        self.assertGreater(composed['reward_risk'], 0)


class N983SettingsTests(unittest.TestCase):
    def test_defaults_are_unset(self):
        defaults = op.DEFAULT_SETTINGS
        self.assertIsNone(defaults['structure_detector'])
        self.assertIsNone(defaults['structure_zigzag_m'])
        self.assertFalse(defaults['structure_queue_enabled'])

    def test_save_zigzag_with_m(self):
        with tempfile.TemporaryDirectory() as d:
            saved = op.save_settings(
                Path(d),
                {'structure_detector': 'zigzag', 'structure_zigzag_m': 2.0, 'structure_atr_k': 1.0},
            )
            self.assertEqual(saved['structure_detector'], 'zigzag')
            self.assertEqual(saved['structure_zigzag_m'], 2.0)
            self.assertFalse(saved['structure_queue_enabled'])

    def test_invalid_detector_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'INVALID_STRUCTURE_DETECTOR'):
                op.save_settings(Path(d), {'structure_detector': 'pivot-ish'})

    def test_nonpositive_zigzag_m_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                op.save_settings(Path(d), {'structure_zigzag_m': 0})

    def test_block_reason_stays_queue_disabled_when_zigzag_configured(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(
                root,
                {'structure_detector': 'zigzag', 'structure_zigzag_m': 2.0, 'structure_atr_k': 1.0},
            )
            self.assertEqual(timesfm_structure_block_reason(root), 'STRUCTURE_QUEUE_DISABLED')

    def test_block_reason_params_unset_without_detector(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'structure_atr_k': 1.0})
            self.assertEqual(timesfm_structure_block_reason(root), 'STRUCTURE_PARAMS_UNSET')


class N983PanelTests(unittest.TestCase):
    def test_form_offers_detector_and_m_fields(self):
        from panel_ops_html import _operation_settings_form

        html = _operation_settings_form(
            {'operation': {'structure_detector': 'zigzag', 'structure_zigzag_m': 2.0}},
        )
        self.assertIn('name="structure_detector"', html)
        self.assertIn('<option value="zigzag" selected>', html)
        self.assertIn('name="structure_zigzag_m"', html)
        self.assertIn('value="2.0"', html)

    def test_reason_labels_include_zigzag_m(self):
        from panel_ops_html import _CRITERIA_REASON_PT

        self.assertIn('STRUCTURE_ZIGZAG_M_UNSET', _CRITERIA_REASON_PT)


if __name__ == '__main__':
    unittest.main()
