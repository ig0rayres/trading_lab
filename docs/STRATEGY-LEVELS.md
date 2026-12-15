# Strategy levels inventory (N98.4)

Read-only snapshot of `feat/zigzag-structure`. **Paper** = first hard gate on the path to Alpaca paper (catalog phase in `strategy_catalog.py:20-31,147-169`; execution env in `paper_gateway_queue.py:15-20,263-277`). Live stays off (`LIVE_TRADING_ENABLED`).

| strategy_key / setup | path (module) | entry source | stop rule | target rule | levels_source | paper / signal gate |
|---|---|---|---|---|---|---|
| `signal_copy` | TV webhook queue `tradingview_webhook.py:40-52,94` | payload `entry` | payload `stop` if present | payload `target` if present | `signal` if both prices present (`49`); else `needs_levels` (`47`) | Gate A only; `orders_sent:0` (`94`); no strategy phase |
| `signal_copy` | TV worker levels `tradingview_worker.py:53-100` | payload `entry` | missing → `compose_structural_levels` swing (`78-96`) | missing → structural or `target_only` R (`88-98`) | `structure_1h` or `structure_target` (`96-99`) | then Gate B `215-228`; criteria `200-213`; defer `263-266` |
| `signal_copy` | TV worker → paper queue `paper_gateway_queue.py:231-305` | (signed signal) | (signal) | (signal) | (signal) | `paper_allowed` else `BLOCKED` (`242-250`); default **QUEUED** `263-264`; broker needs `PAPER_SIGNAL_AUTO_ENABLED`+`PAPER_EXECUTION_ENABLED`+`demo_send_allowed` |
| `signal_copy` | TimesFM scan → ticket `timesfm_scan.py:1301-1331` | `ticket_entry` or `last_close` (`1287`) | `ticket_stop` | `ticket_target` | row or default `structure_1h` (`1330`) | enqueue: `signal_source_on` (`1346-1356`); `demo_ingest_blocked_reason` (`1362-1372`); eligible + criteria + !dry_run (`1448-1478`) |
| `signal_copy` | TimesFM ORB overlay → same ticket | day report `confirmation_close` (`472-477`) | upstream `or-mid` via `compose_orb_levels` (`425-463`, `482-489`) | upstream `target_r` R (`411-412`) | `orb_upstream` (`501`, `1045`) | `STRUCTURE_QUEUE_DISABLED` if flag off (`1050-1052`); `strategy_key` `orb` since N99.14 (`timesfm_scan.ticket_strategy_key`), so Gate B uses the `orb` phase |
| `signal_copy` | TimesFM structural row `timesfm_scan.py:537-566,1034-1075` | `last_close` (`547`) | pivot+ATR swings `structural_levels.py:281+` via `compose_structural_levels` (`291-351`) | structural high/low or `target_r` fallback (`329-340`) | implicit `structure_1h` at ticket build (`1330`) | `STRUCTURE_PARAMS_UNSET` / `STRUCTURE_QUEUE_DISABLED` (`569-577`, `1069-1070`) |
| `signal_copy` | C2 entry ingest `c2_demo_ingest.py:70-126,140-179` | C2 `LimitPrice`/`AvgFillPrice` (`89`) | C2 `StopPrice` (`90-100`) | `compose_structural_levels` `target_only` (`161-176`) | `structure_target` (`176`) | `run_once` `demo_ingest_blocked_reason` (`376-384`); dry_run default (`433-435`); worker path same as TV |
| `signal_copy` | C2 close ticket `c2_demo_ingest.py:182-233` | limit/position price (`213-215`) | `entry` (flat) (`227`) | `entry` (flat) (`228`) | none | close semantics `signal_copy.py:107-109`; not a bracket entry |
| `prodigy_15d` | rank → signal `prodigy_paper_ingest.py:59-90,145-178` | operator ticket `entry` | operator ticket `stop` | operator ticket `target` | `operator_ticket` (N99.3); missing price → `TICKET_FIELDS_REQUIRED` | default phase `research` → `STRATEGY_PHASE_BLOCKED` (`167-171`); `dry_run` default (`172-174`) |
| `news_first` | simulation `news_first_sim.py:31-37,39-43` | none (`36`) | none (`36`) | none (`36`) | none | `NO_TRADE` / `authorized_to_trade:false` (`43`); audit only `gate_a_signal.py:67-88` |
| `news_first` | manual paper gateway `paper_gateway.py:107-120,206-214` | operator ticket | operator bracket | operator bracket | `operator_ticket` on preview/approval/submit result and ledger row (N99.3); missing price → `BLOCKED` | needs `news_first`+`event_verified`+`reaction_confirmed` (`119-120`); `PAPER_EXECUTION_ENABLED` (`212-214`) |
| `momentum` | `native_strategy_scan._momentum_opportunities` → `lab.build_momentum_ticket(..., session_day, last_completed_bar_only=True)` | next bar open after signal on last completed NY bar today | ZigZag swing M=2, K=1 (N99.13 / D-MOM) | entry ± 1.5× structural risk | `lab_momentum` | Gate B phase; `structure_queue_enabled`; DAY_SYMBOLS radar; US_EQUITY only |
| `momentum` | TimesFM criteria only `timesfm_criteria.py:43-44,356-357` | n/a (vote) | n/a | n/a | n/a | criteria vote only; tickets nativos usam chave `momentum` no scan dedicado |
| `ta_barato` | native scan + `market_opportunities.build_ta_barato_ticket` | last bar close after screen | `compose_structural_levels` | structural / `target_r` | `structure_1h` | D-TB-FLAGS; `quality_verified` via `timesfm_series.quality_verified_from_feed_bars`; shadow `inspect` still `orders_sent:0` |
| `ta_barato` | shadow screen only `market_opportunities.py:50-54` | none | none | none | none | `mode:SHADOW_ONLY` when not built to ticket |
| `mean_reversion` | native scan `mean_reversion.build_mean_reversion_ticket` | daily close series | structural 1h | structural | `structure_1h` | US_EQUITY daily scan only; upstream `oversold_bounce` / RSI sell (D-MR) |
| `orb` | multistrategy replay `multistrategy.py:19-21,62-63` + `history.py:168-183` | upstream OR breakout `168-169` | `or-mid` or `or-low` (`180-183`) | `target_r` R (`182-183`) | none (research JSON) | CLI research only `multistrategy.py:76`; catalog default `paper_limited` since N99.14 (replay itself stays research) |
| `orb` | day radar diagnostic `day_radar.py:71-76,51` | `confirmation_close` in research_setup | none on signal | none | none | `signal:NO_TRADE` (`51`); `order_eligible:false` (`51`) |
| `orb_15_mid` | `multistrategy.py:19,62-63` | upstream `setup=orb` | `or-mid` | CLI `--targets` R | none | research replay only |
| `orb_15_low` | `multistrategy.py:20,62-63` | upstream OR | `or-low` | R multiple | none | research only |
| `orb_15_volume15` | `multistrategy.py:21,62-63` | upstream OR + volume filter | `or-mid` | R multiple | none | research only |
| `prev_high_breakout` | `multistrategy.py:22,54-57,62-63` | past session high level | nível rompido − K×ATR, K=1, ATR diário das sessões anteriores (N98.5; `multistrategy.py` `level_stop_token`) | R multiple | none | research only |
| `high20_breakout` | `multistrategy.py:23,54-57` | 20-session high `30-35` | nível − K×ATR (N98.5) | R multiple | none | research only |
| `bull_flag_breakout` | `multistrategy.py:24,38-44,52-53` | level breakout + scanner tag | nível − K×ATR (N98.5) | R multiple | none | research only |
| `ma20_reclaim_breakout` | `multistrategy.py:25,38-44` | level + `reclaim_ma20` tag | nível − K×ATR (N98.5) | R multiple | none | research only |
| `oversold_bounce_breakout` | `multistrategy.py:26,38-44` | level + `oversold_bounce` tag | nível − K×ATR (N98.5) | R multiple | none | research only |
| (shadow) | swing radar `swing_radar.py:200-228` | none (`signal:NO_TRADE` `223`) | hypothetical 2×ATR sizing only (`200-201`) | none | none | `order_eligible:false` (`223`) |
| (shadow) | shadow journal `shadow_journal.py:48-55,58-64` | none | none (daily close observability `55`) | none | none | requires radar `READ_ONLY` + no execution auth (`61-67`) |
| (metrics) | TV ingest research `tradingview_ingest_research.py:26-57` | n/a | n/a | n/a | n/a | aggregates only; no tickets |

## Catalog defaults (Gate B)

| key | default phase | paper_allowed | hard reject |
|---|---|---|---|
| `news_first` | research (`21`) | no (`165-166`) | `STRATEGY_PHASE_BLOCKED` |
| `momentum` | `paper_limited` new installs (N100.6) | yes if phase in paper | `STRATEGY_PHASE_BLOCKED` in research/shadow |
| `ta_barato` | `paper_limited` new installs (N100.6) | yes if phase in paper | same |
| `prodigy_15d` | research (`24`) | no | same |
| `signal_copy` | paper_limited (`25`) | yes if phase in paper + not NEVER (`101`) | — |
| `orb` | paper_limited for new installs (N99.14); production row changes only by operator command | yes if phase in paper | `STRATEGY_PHASE_BLOCKED` while phase is shadow |
| `mean_reversion` | `paper_limited` new installs (N100.6) | yes if phase in paper | production row unchanged until operator selector |

## Structural level primitives

- Swing stops/targets: `structural_levels.structure_levels` + `timesfm_scan.compose_structural_levels` (`291-351`).
- OR stops/targets: upstream `trader-exit` `parse_stop('or-mid'|'or-low')` + `parse_target('{n}R')` (`history.py:180-183`, `timesfm_scan:411-412`).
- Percent stops: removed from the research replay in N98.5. `history.simulate_day` accepts only `or-mid`, `or-low` and `price:X`; `pct` raises `UNSUPPORTED_STOP_RULE`.
- Level breakouts (N98.5): stop = previous level − K×ATR, K=1 (operator decision D1/N98.5). ATR = upstream `atr_of` over daily bars of prior complete sessions only (14 bars). Refusals: `INSUFFICIENT_PAST_COMPLETE_SESSIONS`, `NO_DAILY_ATR`, `STOP_NON_POSITIVE`.
- `lab.py` momentum: structural since N99.13 (ZigZag M=2, K=1, upstream `atr_of`). `lab.py` orb/vwap keep the 0.75% research stop; they were not part of the decision.
- levels_source gaps (N98.6): none since N99.3. `prodigy_15d` and `news_first` declare `operator_ticket`; prices stay the operator's. `KNOWN_LEVELS_SOURCE_GAPS` in the contract test is empty, so a new gap fails it.