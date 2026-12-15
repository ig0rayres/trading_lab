import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import risk_control_flags as rcf


class RiskControlFlagsTest(unittest.TestCase):
    def test_tight_defaults_when_no_dsn(self):
        with patch.dict(os.environ, {}, clear=True):
            flags = rcf.fetch_control_flags()
        self.assertEqual(flags['capital_cents'], 500_000)
        self.assertEqual(flags['max_risk_per_trade_cents'], 5_000)
        self.assertFalse(flags['demo_operation_on'])

    def test_db_error_falls_back_to_tight_defaults(self):
        def boom():
            raise RuntimeError('db down')

        with patch.dict(os.environ, {'LEDGER_DATABASE_URL': 'postgres://x'}, clear=False):
            flags = rcf.fetch_control_flags(conn_factory=boom)
        self.assertEqual(flags['capital_cents'], 500_000)
        self.assertEqual(flags['max_risk_per_trade_cents'], 5_000)

    def test_merge_row_overrides_capital(self):
        row = (
            False,
            False,
            400_000,
            4_000,
            2,
            15_000,
            15_000,
            40_000,
            1_500,
        )
        flags = rcf.merge_row(row)
        self.assertEqual(flags['capital_cents'], 400_000)
        self.assertEqual(flags['max_open_positions'], 2)
        self.assertEqual(rcf.brl_from_cents(400_000), Decimal('4000'))

    def test_demo_send_blocked_when_flag_off(self):
        with patch.object(
            rcf,
            'fetch_control_flags',
            return_value={'demo_operation_on': False},
        ):
            ok, reason = rcf.demo_send_allowed()
        self.assertFalse(ok)
        self.assertEqual(reason, 'DEMO_OPERATION_OFF')

    @staticmethod
    def _production_flags() -> dict:
        return {
            'capital_cents': 500_000,
            'max_risk_per_trade_cents': 5_000,
            'max_daily_loss_cents': 20_000,
            'max_weekly_loss_cents': 50_000,
            'max_aggregate_risk_cents': 20_000,
            'max_open_positions': 3,
            'prodigy_risk_cents': 2_000,
            'risk_pct': 3,
        }

    def test_us_paper_limits_with_broker_equity(self):
        view = rcf.us_paper_limits(
            self._production_flags(),
            Decimal('5'),
            equity_usd=5000,
        )
        self.assertEqual(view['capital_usd'], Decimal('5000'))
        self.assertEqual(view['capital_source'], 'broker_equity')
        self.assertEqual(view['max_loss_per_trade_usd'], Decimal('10'))
        self.assertEqual(view['max_daily_loss_usd'], Decimal('40'))
        self.assertEqual(view['max_weekly_loss_usd'], Decimal('100'))
        self.assertEqual(view['max_aggregate_risk_usd'], Decimal('40'))
        self.assertEqual(view['prodigy_risk_usd'], Decimal('4'))
        self.assertEqual(view['max_open_positions'], 3)

    def test_us_paper_limits_explicit_capital_without_equity(self):
        view = rcf.us_paper_limits(self._production_flags(), Decimal('5'))
        self.assertEqual(view['capital_usd'], Decimal('1000'))
        self.assertEqual(view['capital_source'], 'explicit_fallback')
        self.assertEqual(view['max_loss_per_trade_usd'], Decimal('10'))
        self.assertEqual(view['max_daily_loss_usd'], Decimal('40'))

    def test_us_paper_limits_ignores_risk_pct_in_flags(self):
        flags = self._production_flags()
        flags['risk_pct'] = 99
        with_equity = rcf.us_paper_limits(flags, Decimal('5'), equity_usd=5000)
        without_pct = rcf.us_paper_limits(
            {k: v for k, v in flags.items() if k != 'risk_pct'},
            Decimal('5'),
            equity_usd=5000,
        )
        self.assertEqual(
            with_equity['max_loss_per_trade_usd'],
            without_pct['max_loss_per_trade_usd'],
        )

    def test_us_paper_limits_rejects_non_positive_fx(self):
        flags = self._production_flags()
        for bad in (None, Decimal('0'), Decimal('-1'), 0):
            with self.subTest(fx=bad):
                with self.assertRaises(ValueError):
                    rcf.us_paper_limits(flags, bad)  # type: ignore[arg-type]


if __name__ == '__main__':
    unittest.main()
