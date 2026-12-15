# N98.11 — Native strategy paper order blockers

Branch `feat/zigzag-structure`, closed in N99.7 (2026-12-14) after the N99.14 catalog change. Production `strategy_states` phase: **NOT VERIFIED** (no DB access from the agent). Phases below are **code defaults** (`ensure_strategy_defaults` seeds the DB with insert-if-missing on first read, so an existing production row keeps its old phase).

What changed in N99 for native orders:

- `orb` left `NEVER_PAPER_KEYS` (N99.14). New installs seed `orb` as `paper_limited`. The production row stays whatever it is today (expected `shadow`) until the operator runs the command in `docs/ORB-PAPER-DECISION.md` or uses the panel PATCH `/api/strategies/orb`.
- TimesFM tickets built from ORB levels (`levels_source='orb_upstream'`) now carry `strategy_key='orb'` (`timesfm_scan.ticket_strategy_key`), so Gate B checks the `orb` phase instead of `signal_copy`. While the `orb` row is `shadow`, those tickets get `STRATEGY_PHASE_BLOCKED`.
- Runner refuses a US-equity sell without `shorting_enabled` (`SHORTING_DISABLED`, N99.2), the same rule `paper_gateway.account_gate` already had.
- `risk_pct` capped at 3% (N99.12).
- Defaults unchanged: `signal_source_on` and `structure_queue_enabled` stay false in code; the operator turns them on in the panel after deploy. With both on, a structural ticket is queued and nothing is sent while PAPER_* stay off (`tests/test_n99_structure_queue_ready.py`).

## Paper blockers (native paths: TimesFM/OR manual, Prodigy ingest, News-first sim — not C2/TV copy)

| Blocker | Set in (path:line) | Default | Who changes | When enabled / flipped |
|--------|-------------------|---------|-------------|------------------------|
| `NEVER_PAPER_KEYS` | `strategy_catalog.py:31` | empty (N100.6); orb removed N99.14 | Code release only | No hard `STRATEGY_NOT_PAPER` keys in this branch |
| `NON_PAPER_PHASES` | `strategy_catalog.py:31-32` | `research`, `shadow` | DB `strategy_states.phase` (operator) | `STRATEGY_PHASE_BLOCKED` at Gate B (`165-166`) |
| `PAPER_PHASES` | `strategy_catalog.py:32` | `paper_limited`, `paper_validated` | DB phase (operator) | Required for Gate B pass (`167-168`) |
| `STRATEGY_PHASE_UNKNOWN` | `resolve_strategy_phase` `134-144`; `gate_b_strategy_reject` `162-168` | No phase if no `LEDGER_DATABASE_URL` or missing row | Set `LEDGER_DATABASE_URL`; seed/promote in DB | Reject until phase resolves |
| Native scan enqueue | `native_strategy_scan.py` | `provider: native_strategy` | Supervisor 900s collect; 30s `--submit` from snapshot | `orders_sent` always 0; **momentum / ta_barato / mean_reversion enqueue US_EQUITY only**; sell non-US → `INVALID_TICKET` |
| `TIMESFM_CRITERIA_*` | `tradingview_worker.py` + `timesfm_criteria.evaluate_signal_criteria` | when `min_criteria` set | Panel operation settings | External signals only; native tickets (`provider: native_strategy`) skip it (operator decision 2026-12-15) |
| `STRUCTURE_QUEUE_DISABLED` | `operation_params` + native scan | default false | Panel operation settings | Blocks native enqueue like TimesFM structural |
| TimesFM `strategy_key` tag | `timesfm_scan.ticket_strategy_key` | `orb` when `levels_source='orb_upstream'`, else `signal_copy` | Enqueue code | ORB/TimesFM path separate from `native_strategy_scan` (`momentum`, `ta_barato`, `mean_reversion`) |
| Runner short gate | `signal_paper_runner.risk_check` | `SHORTING_DISABLED` if `shorting_enabled is not True` (US-equity sell) | Alpaca paper account setting | N99.2; sell on other markets is `INVALID_TICKET` (declared limit, `tests/test_n99_long_short_symmetry.py`) |
| `SIGNAL_SOURCE_OFF` | `timesfm_scan.py:24,1346-1355` | `signal_source_on: false` in `timesfm_settings.json` | Panel / `save_settings` | `enqueue_once` exits; `enqueued=0`, `execution_authorized=false` |
| `demo_ingest_blocked_reason` chain | `c2_demo_ingest.py:352-363`; called `timesfm_scan.py:1362-1372` | Blocks enqueue before C2 check | Env + `control_flags` | Live flag / kill / demo off / short secret stops native enqueue |
| `STRUCTURE_QUEUE_DISABLED` | `operation_params.py:27`; `timesfm_scan.py:1050-1071` | `structure_queue_enabled: false` | Panel `operation_settings.json` | Structural tickets not `eligible`; no queue write |
| `execution_authorized` (ingest) | `c2_demo_ingest.py:27-28`; scan/C2 payloads | Always `False` | Code | Diagnostic only; not paper approval |
| Gate A HMAC/TTL | `signal_copy.py:62-127`; runner `signal_paper_runner.py:271-272` | `AUTH_FAILED` if no `SIGNAL_COPY_SECRET`≥24 | Env `SIGNAL_COPY_SECRET` | Invalid/expired → BLOCKED before Gate B |
| Gate B session | `gate_b_session.py:65-66`; `gate_b_risk.py:163-164` | Outside NYSE/B3 window | Clock / market | `OUTSIDE_SESSION` |
| Gate B kill | `gate_b_risk.py:27-47,145-146`; env `TRADING_LAB_KILL_SWITCH` | `kill_switch_on: false` (`risk_control_flags.py:16-17`) | Panel / DB `control_flags` | `KILL_SWITCH` |
| `DEMO_OPERATION_OFF` | `risk_control_flags.py:88-90`; `paper_gateway_queue.py:268-277`; `signal_paper_runner.py:85-86` | `demo_operation_on: false` | Panel / DB `control_flags` | Blocks broker submit after Gate B; C2 demo ingest blocked (`c2_demo_ingest.py:358-359`) |
| `broker_auto_allowed` | `paper_gateway_queue.py:15-20` | All three false/unset | Env | `QUEUED` + `orders_sent=0` (no POST) |
| `PAPER_SIGNAL_AUTO_ENABLED` | `signal_paper_runner.py:277-278` | `false` | Env | `PREVIEW_ONLY` |
| `PAPER_EXECUTION_ENABLED` | `signal_paper_runner.py:279-280` | `false` | Env | `PAPER_EXECUTION_NOT_ENABLED` |
| `PAPER_SIGNAL_ACCOUNT_ACK` | `signal_paper_runner.py:285-286` | unset | Env | `EXPLICIT_PAPER_ACK_REQUIRED` (US Alpaca path) |
| `LIVE_TRADING_ENABLED` | `paper_audit.py:24-25`; many modules | absent / `false` | Env | Must stay false; truthy blocks run |
| Alpaca paper env | `paper_audit.py:26-31` | `ALPACA_PAPER_TRADE`, paper URL, keys, `USD_BRL_REFERENCE` | Operator env | `validate_env` fails → no submit |
| Runner risk snapshot | `signal_paper_runner.py:155-180` | `PAPER_DAILY_RISK_CONFIRMED` not `true`; snapshot required | Env + snapshot file | Extra BLOCKED reasons on US path |
| Market defer | `tradingview_worker.py:263-266`; `market_defer.py:153-157` | US closed → defer | Worker + Alpaca clock | `DEFERRED_UNTIL_OPEN`, `orders_sent=0` |
| C2 HTTP 403 | `c2_signal_feed.py:159-173` → `active-orders-latest.json` `note`; `c2_demo_ingest.py:444-446` | Feed fails closed | External C2 API key/subscription | No fresh C2 rows for ingest (C2 path; blocks shared queue hygiene) |
| TV webhook path | `tradingview_webhook.py:54-94,156-157` | Queue only `orders_sent=0` | `TV_WEBHOOK_TOKEN`≥32, worker | HTTP never submits; worker runs Gates A/B |
| Prodigy native | `prodigy_paper_ingest.py:21,166-171,172-174` | Default phase `research`; `dry_run` default | Ticket `strategy_key`; operator phase | `STRATEGY_PHASE_BLOCKED` / `DRY_RUN`; `execution_authorized` always false (`30-31`) |
| News-first sim | `gate_a_signal.py:67-80` | `NO_TRADE` audit rows | Cycle sim only | No paper runner hook in catalog |

## Phase by `strategy_key` (defaults — DB **NOT VERIFIED**)

| Key | Default phase (`strategy_catalog.py:20-28`) | Paper via Gate B if DB matches default? |
|-----|---------------------------------------------|----------------------------------------|
| `news_first` | `research` | No (`NON_PAPER_PHASES`) |
| `momentum` | `paper_limited` new installs (N100.6) | Yes when DB phase in `PAPER_PHASES` and gates pass |
| `ta_barato` | `paper_limited` new installs (N100.6) | Yes when DB phase in `PAPER_PHASES` and gates pass |
| `prodigy_15d` | `research` | No |
| `signal_copy` | `paper_limited` | Yes, if phase in `PAPER_PHASES` and other gates pass |
| `orb` | `paper_limited` for new installs (N99.14); production row NOT VERIFIED, expected `shadow` until the operator command | Yes once the row is `paper_limited` and other gates pass; `STRATEGY_PHASE_BLOCKED` while `shadow` |
| `mean_reversion` | `paper_limited` new installs (N100.6) | Yes when DB phase in `PAPER_PHASES` and gates pass |

## Demo adapter sell (N99.5 / N98.10 — offline evidence)

| Adapter | Sell wire behaviour | Blocker unchanged |
|---------|--------------------|-------------------|
| Clear simulated (`demo_broker_adapters.py` `_ClearSimulatedAdapter.submit_order`) | JSON `side: sell`, positive `quantity` | `LIVE_TRADING_ENABLED` truthy → `RuntimeError` before HTTP |
| OANDA practice (`_OandaPracticeAdapter.submit_order`) | `order.units` string **negative** for sell | Same live gate; practice host only |
| Alpaca paper crypto (`_AlpacaPaperAdapter.submit_order`) | JSON `side: sell`, `qty` string | Same live gate; paper host only |

**Gaps (not blockers for lab queue):** demo submit is **market-only** — no bracket/stop/target on the adapter POST (ISS-010 / N29.5 homolog). Evidence: `tests/test_n99_demo_adapter_sell.py`.

## Code anchors

- `DEFAULT_PHASE_BY_KEY` / `NEVER_PAPER_KEYS` / `NON_PAPER_PHASES` / `PAPER_PHASES`: `src/strategy_catalog.py:20-32`
- `resolve_strategy_phase`: `src/strategy_catalog.py:134-144` — `gate_b_strategy_reject` (no `strategy_paper_block` symbol): `147-169`
- `evaluate_signed_signal` → catalog: `src/gate_b_risk.py:131-177`
- Native enqueue: `src/timesfm_scan.py:1334-1419` → `enqueue_pending` → `src/tradingview_worker.py:235-228` → `process_after_gate_b` → `src/signal_paper_runner.py:259-348`
- `record_signal_event` / Gate A persist: `src/gate_a_signal.py:13-64`