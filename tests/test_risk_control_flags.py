import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import risk_control_flags as rcf

US_LIMITS_CONFIRMED = {
    'us_capital_cents': 100_000,
    'us_max_risk_per_trade_cents': 1000,
    'us_max_daily_loss_cents': 4000,
    'us_max_weekly_loss_cents': 10_000,
    'us_max_aggregate_risk_cents': 4000,
    'us_prodigy_risk_cents': 400,
}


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

    def test_us_paper_limits_us_cents_independent_of_fx(self):
        flags = {**self._production_flags(), **US_LIMITS_CONFIRMED}
        for rate in (Decimal('5'), Decimal('9')):
            with self.subTest(fx=rate):
                view = rcf.us_paper_limits(flags, rate)
                self.assertEqual(view['limits_currency'], 'USD')
                self.assertEqual(view['us_limits_status'], 'ok')
                self.assertEqual(view['max_loss_per_trade_usd'], Decimal('10'))

    def test_us_paper_limits_brl_only_is_unconfirmed(self):
        view = rcf.us_paper_limits(self._production_flags(), Decimal('5'), equity_usd=5000)
        self.assertEqual(view['limits_currency'], 'unconfirmed')
        self.assertEqual(view['us_limits_status'], 'us_limits_unconfirmed')
        self.assertEqual(view['capital_source'], 'broker_equity')
        self.assertEqual(view['capital_usd'], Decimal('5000'))
        self.assertIsNone(view['max_loss_per_trade_usd'])
        self.assertEqual(view['brl_cents']['max_risk_per_trade_cents'], 5_000)

    def test_us_paper_limits_with_broker_equity_and_confirmed_us(self):
        flags = {**self._production_flags(), **US_LIMITS_CONFIRMED}
        view = rcf.us_paper_limits(flags, Decimal('5'), equity_usd=5000)
        self.assertEqual(view['capital_usd'], Decimal('5000'))
        self.assertEqual(view['capital_source'], 'broker_equity')
        self.assertEqual(view['max_loss_per_trade_usd'], Decimal('10'))
        self.assertEqual(view['max_daily_loss_usd'], Decimal('40'))
        self.assertEqual(view['max_weekly_loss_usd'], Decimal('100'))
        self.assertEqual(view['max_aggregate_risk_usd'], Decimal('40'))
        self.assertEqual(view['prodigy_risk_usd'], Decimal('4'))

    def test_us_paper_limits_explicit_us_capital_without_equity(self):
        flags = {**self._production_flags(), **US_LIMITS_CONFIRMED}
        view = rcf.us_paper_limits(flags, Decimal('5'))
        self.assertEqual(view['capital_usd'], Decimal('1000'))
        self.assertEqual(view['capital_source'], 'explicit_usd')

    def test_merge_row_legacy_migration_missing(self):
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
        flags = rcf.merge_row(row, us_migration_missing=True)
        self.assertEqual(flags['us_limits_status'], 'us_migration_missing')
        self.assertIsNone(flags['us_max_risk_per_trade_cents'])

    def test_merge_row_us_columns_ok(self):
        row = (
            False,
            False,
            500_000,
            5_000,
            3,
            20_000,
            20_000,
            50_000,
            2_000,
            100_000,
            1000,
            4000,
            4000,
            10_000,
            400,
        )
        flags = rcf.merge_row(row)
        self.assertEqual(flags['us_limits_status'], 'ok')
        self.assertEqual(flags['us_max_risk_per_trade_cents'], 1000)

    def test_fetch_legacy_sql_sets_migration_missing(self):
        class Cur:
            calls = 0

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, sql):
                self.calls += 1
                if 'us_capital_cents' in sql:
                    raise RuntimeError('column us_capital_cents does not exist')

            def fetchone(self):
                return (
                    False,
                    False,
                    500_000,
                    5_000,
                    3,
                    20_000,
                    20_000,
                    50_000,
                    2_000,
                )

        class Conn:
            def cursor(self):
                return Cur()

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with patch.dict(os.environ, {'LEDGER_DATABASE_URL': 'postgres://x'}, clear=False):
            flags = rcf.fetch_control_flags(conn_factory=lambda: Conn())
        self.assertEqual(flags['us_limits_status'], 'us_migration_missing')

    def test_us_paper_limits_rejects_non_positive_fx(self):
        flags = self._production_flags()
        for bad in (Decimal('0'), Decimal('-1'), 0):
            with self.subTest(fx=bad):
                with self.assertRaises(ValueError):
                    rcf.us_paper_limits(flags, bad)  # type: ignore[arg-type]

    def test_us_paper_limits_without_fx_reads_usd_columns(self):
        flags = self._production_flags()
        self.assertEqual(rcf.us_paper_limits(flags), rcf.us_paper_limits(flags, Decimal('5')))


if __name__ == '__main__':
    unittest.main()
