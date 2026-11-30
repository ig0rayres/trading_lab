# N65 — Git First reuse

| Piece | Path | N65 use |
|-------|------|---------|
| C2 approved ids | `resolve_c2_paper_copy_approved_ids` | filtro ingest |
| C2 feed | `c2_signal_feed`, collect jobs | **adapt** scope to adopted ids only |
| Paper runner | `signal_paper_runner.py` | reuse Gate B + demo block |
| Gate A/B | `gate_b_risk`, webhook ingest | no new thresholds |
| Pearl adopt | N64 `upsert_signal_provider_approval` | **no change** |

## Gap

Wire periodic or event path: C2 signal → queue → paper submit when `demo_operation_on` and id adopted.

## Out of scope

Live broker host; `LIVE_TRADING_ENABLED=true`; duplicate upstream day-trader logic.