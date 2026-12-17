import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from n102_fixtures import apply_n102_fixtures

from short_size import (
    cent_reward_risk,
    short_exit_from_prices,
    short_exit_levels,
    size_short_trade,
    _floor_cent,
)


class ShortSizeTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_caps_respected(self):
        plan = {'entry': 100.0, 'stop': 102.0, 'target': 96.0}
        qty, err = size_short_trade(plan, Decimal('5'))
        self.assertIsNone(err)
        self.assertIsNotNone(qty)
        assert qty is not None
        self.assertGreaterEqual(qty, 1)
        self.assertLessEqual(qty * (Decimal('102') - Decimal('100')), Decimal('50') / Decimal('5'))

    def test_invalid_geometry(self):
        plan = {'entry': 100.0, 'stop': 99.0, 'target': 96.0}
        qty, err = size_short_trade(plan, Decimal('5'))
        self.assertIsNone(qty)
        self.assertEqual(err, 'INVALID_SHORT_GEOMETRY')

    def test_short_exit_from_prices_keeps_structural_target(self):
        entry = 140.0
        stop = 187.5
        target = 50.0
        _, target_px, rr = short_exit_from_prices(
            entry,
            stop,
            target,
            target_r=2.0,
            min_rr=2.0,
            min_risk_pct=0.05,
        )
        self.assertEqual(target_px, _floor_cent(target))
        self.assertLess(rr + 1e-9, 2.0)

    def test_short_exit_levels_rr_on_awkward_prices(self):
        for entry, pct in ((187.37, 1.3), (99.99, 0.55), (12.345, 2.25)):
            stop, target, rr = short_exit_levels(entry, pct)
            self.assertGreater(stop, entry)
            self.assertGreater(entry, target)
            self.assertGreaterEqual(cent_reward_risk(entry, stop, target), 2.0)
            self.assertGreaterEqual(rr, 2.0)


if __name__ == '__main__':
    unittest.main()