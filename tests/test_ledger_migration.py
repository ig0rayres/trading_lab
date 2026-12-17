import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIG = ROOT / 'migrations'

LEDGER_TABLES = {
    'strategy_states',
    'signal_events',
    'risk_decisions',
    'positions',
    'paper_orders',
    'paper_fills',
    'ledger_entries',
    'control_flags',
}


class LedgerMigrationFilesTest(unittest.TestCase):
    def test_up_defines_all_ledger_tables(self):
        up = (MIG / '001_ledger_up.sql').read_text(encoding='utf-8').lower()
        for name in LEDGER_TABLES:
            self.assertIn('create table %s' % name, up, name)

    def test_down_drops_all_ledger_tables(self):
        down = (MIG / '001_ledger_down.sql').read_text(encoding='utf-8').lower()
        for name in LEDGER_TABLES:
            self.assertIn('drop table if exists %s' % name, down, name)

    def test_002_up_contains_triggers_schema(self):
        up = (MIG / '002_triggers_up.sql').read_text(encoding='utf-8')
        lower = up.lower()
        for token in (
            'market_controls',
            'trigger_changes',
            'demo_operation_on',
            'quote_currency',
            'price_quote',
            'B3_EQUITY',
            'CRYPTO',
            'FOREX',
        ):
            self.assertIn(token, up, token)
        self.assertNotIn('drop table paper_fills', lower)
        self.assertNotIn('drop table paper_orders', lower)

    def test_002_down_reverses_triggers_only(self):
        down = (MIG / '002_triggers_down.sql').read_text(encoding='utf-8').lower()
        self.assertIn('drop table if exists market_controls', down)
        self.assertIn('drop table if exists trigger_changes', down)
        self.assertNotIn('drop table paper_fills', down)
        self.assertNotIn('drop table paper_orders', down)
        self.assertNotIn('delete from paper_fills', down)
        self.assertNotIn('delete from ledger_entries', down)

    def test_002_migrations_have_no_broker_secrets(self):
        for name in ('002_triggers_up.sql', '002_triggers_down.sql'):
            text = (MIG / name).read_text(encoding='utf-8').lower()
            self.assertNotIn('alpaca', text, name)
            self.assertNotIn('api.alpaca', text, name)

    def test_003_up_creates_signal_provider_approvals_only(self):
        up = (MIG / '003_signal_provider_approvals_up.sql').read_text(encoding='utf-8')
        lower = up.lower()
        self.assertIn('CREATE TABLE IF NOT EXISTS signal_provider_approvals', up)
        self.assertIn("INSERT INTO schema_migrations (version) VALUES ('003_signal_provider_approvals')", up)
        self.assertNotIn('alter table control_flags', lower)

    def test_003_down_drops_signal_provider_approvals(self):
        down = (MIG / '003_signal_provider_approvals_down.sql').read_text(encoding='utf-8')
        self.assertIn('DROP TABLE IF EXISTS signal_provider_approvals', down)
        self.assertIn("DELETE FROM schema_migrations WHERE version = '003_signal_provider_approvals'", down)

    def test_004_up_adds_us_limit_columns_on_control_flags(self):
        up = (MIG / '004_us_limits_up.sql').read_text(encoding='utf-8')
        lower = up.lower()
        for col in (
            'us_capital_cents',
            'us_max_risk_per_trade_cents',
            'us_max_aggregate_risk_cents',
            'us_max_daily_loss_cents',
            'us_max_weekly_loss_cents',
            'us_prodigy_risk_cents',
        ):
            self.assertIn(col, up, col)
            self.assertIn(
                'alter table control_flags add column if not exists %s bigint null' % col,
                lower,
                col,
            )
        self.assertIn(
            "INSERT INTO schema_migrations (version) VALUES ('004_us_limits')",
            up,
        )
        self.assertNotIn('update control_flags', lower)

    def test_004_down_drops_us_limit_columns_only(self):
        down = (MIG / '004_us_limits_down.sql').read_text(encoding='utf-8')
        lower = down.lower()
        self.assertIn("DELETE FROM schema_migrations WHERE version = '004_us_limits'", down)
        for col in (
            'us_prodigy_risk_cents',
            'us_max_weekly_loss_cents',
            'us_max_daily_loss_cents',
            'us_max_aggregate_risk_cents',
            'us_max_risk_per_trade_cents',
            'us_capital_cents',
        ):
            self.assertIn(
                'alter table control_flags drop column if exists %s' % col,
                lower,
                col,
            )
        self.assertNotIn('drop column if exists capital_cents', lower)

    def test_ledger_migrate_tracks_us_limits(self):
        import sys

        sys.path.insert(0, str(ROOT / 'src'))
        import ledger_migrate as lm

        self.assertEqual(lm.VERSION_US_LIMITS, '004_us_limits')
        body = (ROOT / 'src' / 'ledger_migrate.py').read_text(encoding='utf-8')
        self.assertIn("'us_limits_applied'", body)
        self.assertIn("004_us_limits_down.sql", body)
        self.assertRegex(body, r"if st\['us_limits_applied'\]:")


@unittest.skipUnless(os.environ.get('LEDGER_DATABASE_URL'), 'LEDGER_DATABASE_URL not set')
class LedgerMigrationIntegrationTest(unittest.TestCase):
    def _count_strategy_keys(self):
        import sys

        sys.path.insert(0, str(ROOT / 'src'))
        import ledger_migrate as lm
        from strategy_catalog import KNOWN_STRATEGY_KEYS

        with lm._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT strategy_key FROM strategy_states WHERE deleted_at IS NULL'
                )
                found = {row[0] for row in cur.fetchall()}
        return found, KNOWN_STRATEGY_KEYS

    def test_apply_rollback_roundtrip(self):
        import sys

        sys.path.insert(0, str(ROOT / 'src'))
        import ledger_migrate as lm

        lm.rollback()
        self.assertFalse(lm.status()['applied'])
        lm.apply()
        self.assertTrue(lm.status()['applied'])
        lm.rollback()
        self.assertFalse(lm.status()['applied'])
        lm.apply()
        self.assertTrue(lm.status()['applied'])

    def test_apply_seeds_seven_strategy_states(self):
        import sys

        sys.path.insert(0, str(ROOT / 'src'))
        import ledger_migrate as lm

        lm.rollback()
        result = lm.apply()
        self.assertEqual(result.get('strategy_seed'), 'ok')
        found, expected = self._count_strategy_keys()
        self.assertEqual(found, expected)

    def test_already_applied_re_seeds_without_clobber(self):
        import sys

        sys.path.insert(0, str(ROOT / 'src'))
        import ledger_migrate as lm

        lm.apply()
        with lm._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE strategy_states SET phase = 'paper_validated' "
                    "WHERE strategy_key = 'orb' AND deleted_at IS NULL"
                )
            conn.commit()
        result = lm.apply()
        self.assertEqual(result['status'], 'already_applied')
        with lm._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT phase FROM strategy_states WHERE strategy_key = 'orb'"
                )
                phase = cur.fetchone()[0]
        self.assertEqual(phase, 'paper_validated')


if __name__ == '__main__':
    unittest.main()
