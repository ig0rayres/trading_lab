# N90 — Git First reuse inventory

Verified: 2026-12-07

## Pins

| Package | Pin | Source |
|---------|-----|--------|
| torch | `2.15.0+cpu` | `https://download.pytorch.org/whl/cpu` |
| timesfm | `3.0.2` ([torch]) | PyPI; Apache-2.0; `TimesFM_2p5_200M_torch` in wheel |
| numpy | `2.5.5` | PyPI (Docker image only) |
| day-trader-skill | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` | `/home/igor/cursor/trading-lab/vendor/day-trader-skill` |

Front worktree `vendor/` directory: empty (tests use `UPSTREAM_DIR` host path).

## Reuse decisions

| Capability | Upstream / module | Decision |
|------------|-------------------|----------|
| Forecast API | `timesfm.TimesFM_2p5_200M_torch` | reuse official API |
| Context block | `src/timesfm_context.py` | extend `forecast_many`, `env_horizon` |
| Price series | `v4_equity_feed`, `v4_crypto_feed` | call public candles |
| Scan / settings | `src/timesfm_scan.py` | new; enqueue via `c2_demo_ingest` |
| Sizing | `original.load_original` → `budget.size_trade`, `bracket_order` | reuse, no rewrite |
| Sign / validate | `signal_copy.sign`, `signal_copy.validate` | reuse |
| Demo gates | `c2_demo_ingest.demo_ingest_blocked_reason` | reuse |
| Worker annotation | `tradingview_worker.process_one` | extend result only |
| Supervisor | `scripts/v4_ops_main.sh`, `scripts/run.sh` | extend like C2 feed |

## Tests required

`tests/test_timesfm_context.py`, `test_timesfm_series.py`, `test_timesfm_scan.py`, `test_timesfm_worker_annotation.py`, panel + ops layout regressions.