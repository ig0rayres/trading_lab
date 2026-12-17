-- Rollback 004_us_limits only. Does not drop BRL limit columns on control_flags.

DELETE FROM schema_migrations WHERE version = '004_us_limits';

ALTER TABLE control_flags DROP COLUMN IF EXISTS us_prodigy_risk_cents;
ALTER TABLE control_flags DROP COLUMN IF EXISTS us_max_weekly_loss_cents;
ALTER TABLE control_flags DROP COLUMN IF EXISTS us_max_daily_loss_cents;
ALTER TABLE control_flags DROP COLUMN IF EXISTS us_max_aggregate_risk_cents;
ALTER TABLE control_flags DROP COLUMN IF EXISTS us_max_risk_per_trade_cents;
ALTER TABLE control_flags DROP COLUMN IF EXISTS us_capital_cents;