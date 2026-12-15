# Trading Lab v1.9: dual research radar

Day strategy: 15-minute ORB, 5-minute completed Yahoo bars only; no profitability validation.
Swing strategy: existing conservative fundamentals/news/technical research, unchanged.
Production image start command is **`v4-ops`** (`CMD` in the Dockerfile). That supervisor runs the day-radar loop and writes **`{DASHBOARD_ROOT}/day/latest.json`**, which TimesFM ORB criteria read.

Optional legacy process: `/app/scripts/run.sh dual-daemon --interval-minutes 30` — **do not run alongside `v4-ops` on the same dashboard**. If started manually, its day scan writes **`{DASHBOARD_ROOT}/day/dual-daemon.json`**, not `day/latest.json`. Swing output remains `/app/reports/swing/latest.json`; shadow journal under `/app/reports/shadow/`.
`NO_TRADE` and `order_eligible=false` are mandatory for both engines. No order endpoint is implemented.

## EasyPanel
Keep secrets and existing persistent `/app/reports` volume. Prefer one replica with start command **`/app/scripts/run.sh v4-ops`**. Do not run `dual-daemon` and the `v4-ops` day-radar loop concurrently on the same volume — they would fight for the canonical day report.

NYSE holidays and early-close rules are not fully implemented: reports cannot authorize trades. Do not interpret a setup as a buy signal.

Validation after deployment:
`/app/scripts/run.sh test-local`
`/app/scripts/run.sh paper-audit`
`/app/scripts/run.sh day-radar`
`/app/scripts/run.sh swing-radar`

Day feed is an unofficial delayed Yahoo endpoint; `PARTIAL_DATA` means some symbols unavailable. Preserve stop-on-error semantics. Existing v1.8 replay remains technical-only. Historical news point-in-time reconstruction, broker execution guards, order sizing, fill slippage and fee modeling still require work. A 1% theoretical stop is NOT a guaranteed worst-case loss. No day strategy is approved for trading.