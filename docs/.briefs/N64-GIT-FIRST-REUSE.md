# N64 — Git First reuse

## Reuse

| Piece | Path | N64 use |
|-------|------|---------|
| Ledger approvals | `upsert_signal_provider_approval` | extend dual-platform adopt |
| C2 allowlist resolve | `resolve_c2_paper_copy_approved_ids` | must list adopted pearl ids |
| Pearl queue | `build_preapproval_queue` | unchanged filter N62 |
| Provider POST | `signals_providers_post` | response `adopted_for_demo` |
| C2 API | `c2_signal_feed`, `c2_history_collect` | **no change** N64 |
| Paper runner | `signal_paper_runner` | **N65 only** |

## Gap

Mirror `prodigy` pearl adopt → `collective2` ledger row; UI copy; badge; API field; tests.

## Out of scope

New migration unless strictly required (prefer dual upsert same table).
Live host / `LIVE_TRADING_ENABLED=true`.