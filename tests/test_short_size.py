import unittest
from decimal import Decimal

from short_size import size_short_trade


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


if __name__ == '__main__':
    unittest.main()