import unittest
from decimal import Decimal

from short_size import cent_reward_risk, short_exit_levels, size_short_trade


class ShortSizeTests(unittest.TestCase):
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

    def test_short_exit_levels_rr_on_awkward_prices(self):
        for entry, pct in ((187.37, 1.3), (99.99, 0.55), (12.345, 2.25)):
            stop, target, rr = short_exit_levels(entry, pct)
            self.assertGreater(stop, entry)
            self.assertGreater(entry, target)
            self.assertGreaterEqual(cent_reward_risk(entry, stop, target), 2.0)
            self.assertGreaterEqual(rr, 2.0)


if __name__ == '__main__':
    unittest.main()