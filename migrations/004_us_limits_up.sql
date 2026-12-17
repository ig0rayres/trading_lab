-- US paper risk limits stored in USD cents (Sprint N102). BRL columns unchanged; no backfill.

ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS us_capital_cents bigint NULL;
ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS us_max_risk_per_trade_cents bigint NULL;
ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS us_max_aggregate_risk_cents bigint NULL;
ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS us_max_daily_loss_cents bigint NULL;
ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS us_max_weekly_loss_cents bigint NULL;
ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS us_prodigy_risk_cents bigint NULL;

INSERT INTO schema_migrations (version) VALUES ('004_us_limits')
    ON CONFLICT (version) DO NOTHING;