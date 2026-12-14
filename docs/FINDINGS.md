# Findings — Trading Lab

> Índice de gaps abertos (não inventar critérios; fechar sprint só com evidência).

## FINDINGS-INDEX

| ID | Sprint | Severidade | Resumo | Status |
|----|--------|------------|--------|--------|
| F-001 | D3 | M | News First / copy → `signal_events` auditado (sem broker) | fechado |
| F-002 | D3 | P | `docs/FINDINGS.md` criado; gaps D1–D4 registrados | fechado (este doc) |
| F-003 | D1 | P | `parity.py` / orb-parity não executado (faltam artefatos v0.5) | aberto |
| F-004 | D2 | P | `.env.example` alinhado ao código | fechado |
| F-005 | D3 | M | Gate A: header `X-Webhook-Token` + legacy `/webhook/{token}` | fechado |
| F-006 | D3 | P | Testes HTTP handler webhook | fechado |
| F-007 | D4 | M | Feature 3 critérios em REQUIREMENTS + testes | fechado |
| F-008 | D4 | M | Teto 3 posições abertas (`open_positions` / Alpaca GET) | fechado |
| F-009 | D4 | P | Rejeição Gate B persiste `risk_decisions` | fechado |
| F-010 | D4 | P | Limites paper em `gate_b_risk.py` + REQUIREMENTS Feature 3 | fechado |
| F-011 | D5 | M | Reconcile→ledger + dashboard + homologação doc (fill real = operador) | fechado |
| F-012 | N6 | M | Gate N6: diff não commitado; pytest/docker smoke/CI não reexecutados nesta rodada | fechado |
| F-013 | N9 | P | Worker `persist_risk_decision` não liga `signal_events` quando `signal_id` na fila está hasheado (journal `QUEUED` sem `paper_orders` / `risk_decisions`) | fechado |
| F-014 | N54 | M | Prodígio `calculate` sem persistir JSON quando `C2_API4_KEY` ausente (`v4_web_dashboard._live_refresh_prodigy`) | corrigido |
| F-015 | N54 | M | Monkey-patch global de `c2_history_collect.fetch` na importação do dashboard | corrigido |
| F-016 | N54 | M | Cooldown live-criteria sem lock em servidor threaded | corrigido |
| F-017 | N54 | P | POST refresh só exige cookie se `DASHBOARD_OPERATOR_SESSION` definido | corrigido |
| F-018 | N55 | P | Falha silenciosa no ramo TradingView do job live-criteria | corrigido — `N55MultiPlatformLiveCriteriaTests.test_n55_tradingview_refresh_failure_records_issue_without_wiping_queue` |
| F-019 | N56 | M | Job live-criteria junta `reports/` em `--root /app/reports` → pasta vazia `/app/reports/reports/providers/raw` | corrigido — `N56ProdigyCanonicalRawPathTests` |
| F-020 | N57 | M | Fila Collective2 só nasce da allowlist/JSON de pesquisa; arquivos brutos canônicos não entram como candidatos pendentes | corrigido — `N57Collective2RawQueueDiscoveryTests` |
| F-021 | N58 | M | Atualizar candidatos ainda não varre Collective2 na listagem oficial; o aceite restabelecido não é inventário em disco | corrigido — `N58Collective2SearchStrategiesScanTests` |
| F-022 | N59 | M | Instantâneo de ordens ativas Collective2 aborta a varredura SearchStrategies + histórico fechado (HTTP 403/414 → `collective2_refresh_failed`) | corrigido — `N59Collective2SnapshotIsolationTests` |
| F-023 | N60 | M | Coleta em massa do histórico fechado Collective2 aborta a fonte (`collective2_refresh_failed:HTTPError`) e o botão Atualizar fica em «Atualizando…» | corrigido — `N60PartialClosedTradesCollectTests` |
| F-024 | N61 | M | Depois do deploy N60 o banner segue `collective2_refresh_failed:HTTPError` sem código HTTP, sem versão do painel e com hora de refresh que pode ser antiga; «Atualizando…» ainda parece preso | corrigido — `N61Collective2RefreshHonestyTests` |
| F-025 | N62 | H | PR #83 mergeado em `sprint/D1`; `origin/main` permanece sem N62 (`1cb1090`) — EasyPanel/build em `main` não recebe Inbox pérola | corrigido — PR #84 `1a32d0f` + homolog. operador 2026-11-27 |
| F-026 | N62 | M | N62.6 incompleto: `docs/REQUIREMENTS.md` sem critério Feature 9 Inbox pérola; ROADMAP N62 tasks `[ ]` | corrigido — REQUIREMENTS 0.7.8 + aceite N62 (ROADMAP closeout via sprint-finalizer) |
| CQ-003 | N55 | L | `_unique_tradingview_origins` não filtra por `source` quando o campo existe | deferido |
| CQ-004 | N55 | M | Redesign lock/cooldown live-criteria (threading + persistência) | deferido |
| F-027 | N93 | M | SL/TP padrão da operação só preenche tickets C2 (`sign_platform_ticket`); sinal TradingView sem stop/alvo segue recusado em `INVALID_PRICE_OR_QTY`, sem teste | corrigido — `test_n93_qa_findings_f027_f031.F027TradingViewOperationFillTests` |
| F-028 | N93 | M | Risco % sem teste em `short_size`, `timesfm_scan.size_with_upstream`, `paper_gateway` e nocional fixo; `PRINCIPAL_FALLBACK` no resultado da ordem sem teste | corrigido — `F028RiskPercentSizingTests + test_n93_qa_f028_bracket_notional` |
| F-029 | N93 | M | Nenhum teste prova que ticket C2 com alvo 2R recebe `paper_allowed` em `evaluate_signed_signal` (E2E mocka `process_after_gate_b`) | corrigido — `F029C2GateBPaperAllowedTests` |
| F-030 | N93 | M | X/Y por ordem só vai para o journal; tabela «Anotações nas ordens» mostra só concordância; campos do journal sem teste | corrigido — `F030JournalAndPanelCriteriaTests` |
| F-031 | N93 | M | Ranking das sugestões no painel: lado = direção da própria previsão (concordância sempre pass) e R:R sempre `na`; X do painel diverge do worker; teste não confere ordem nem segunda tabela | corrigido — `F031SuggestionRankingTests` |
| F-032 | N93 | L | Dívida N93. N96 tratou: rótulos PT (motivo, direção, status), POST operação recusa NaN/inf/negativo/null de alvo com 400, testes ORB/momentum/percentual 1/2, fila automática não grava abaixo do mínimo, saves recarregam. Teto de `risk_pct` decidido pelo operador em 2026-12-14: 3%. N99.12: o save recusa acima de 3 com `RISK_PCT_ABOVE_MAX`; `resolve_max_loss_usd` limita arquivo antigo acima de 3 a 3% com nota `RISK_PCT_CLAMPED`; o painel mostra «máx. 3». Testes: `tests/test_operation_params.py::OperationRiskBudgetTests` (`test_risk_pct_at_ceiling_saves`, `test_risk_pct_above_ceiling_rejected_and_file_untouched`, `test_legacy_file_above_ceiling_is_clamped_in_sizing`, `test_risk_pct_within_ceiling_not_clamped`) | corrigido |
| F-033 | N98 | M | Contrato de níveis (N98.6): `prodigy_15d` e `news_first` geram ticket com entrada/stop/alvo sem `levels_source`. Lacuna listada explicitamente em `tests/test_n98_6_level_contract.py` (`KNOWN_LEVELS_SOURCE_GAPS`) | aberto |
| F-034 | N98 | M | Short: `signal_paper_runner.risk_check` não checa `shorting_enabled`. A barreira vigente é `paper_gateway.py:186` (`account_gate`), que recusa `sell` sem `shorting_enabled is True`. Mensagem separada em N98.8 (`INVALID_SIDE` / `UNSUPPORTED_ASSET`, `tests/test_n98_8_short_reasons.py`). Falta o check no runner | parcial |
| F-035 | N98 | L | Pesquisa: `lab.py` (momentum) ainda usa stop percentual de 0,75% (`stop_pct=.0075`). Fora do escopo do N98.5, que trocou só as cinco estratégias de nível do `multistrategy.py`. Decisão pendente | aberto |

## Notas

- **D3** fechada no ROADMAP após F-001, F-005, F-006 (CI pytest obrigatório).
- **D4** fechada após F-007–F-010 e CI pytest.
- **D5** fechada no escopo código/CI; fill Alpaca real continua checklist operador (Feature 5).
- **N6** fechada: PR #1 merge `6813fb5`; CI test + docker-smoke verdes; operador EasyPanel hashia (2026-10-30).
- **N9** homolog itens 3–7 operador (2026-10-30 / 2026-11-01): evidência em `TEST-EVIDENCE.md`. **F-013** fechado em **`main` `0509732`**: worker passa `queue_idempotency_key` (stem da fila); unittest integração OK no EasyPanel (2026-11-01).
- **N10** closeout: ROADMAP N9 concluída; runbook §4 documenta armadilhas de smoke (TTL/sessão).
- **N56 / F-019 (2026-11-19):** join duplicado em `_live_refresh_prodigy` / `_live_refresh_collective2` corrigido para `{root}/providers/raw` e `{root}/providers/signals` (`_providers_raw_dir`); pytest `N56ProdigyCanonicalRawPathTests` (3 nodeids). Fila Prodígio continua só `PRODIGY_CANDIDATE_RESEARCH`; `UNSCORABLE` + `closed_trades_15d=0` ausentes — comportamento esperado, não segundo defeito.
- **N57 / F-020 (2026-11-19):** após #76, allowlist vazia + fila sem linhas C2 apesar de arquivos brutos canônicos — `_merged_c2_strategy_ids` / `build_preapproval_queue` passam a unir glob `{root}/providers/raw/*_closed_trades.json` + JSON de pesquisa C2; fila pendente com `source: discovered` **sem** exigir allowlist/env. Allowlist / livro-razão permanece portão de **cópia paper** (`approved_for_paper_copy` false com lista vazia). Pytest `N57Collective2RawQueueDiscoveryTests` (3 nodeids). **ISS-024 permanece aberto** até merge + rebuild operador.
- **N58 / F-021 (2026-11-19):** operador restabeleceu **Atualizar candidatos** como varredura de plataformas homologadas com Feature 4 / Prodígio 15d já no código — **não** inventário em disco. Frente `sinais-raw-path` — `_live_refresh_collective2` chama GET `/Strategies/SearchStrategies`, busca histórico fechado por ID, `prodigy_rank.calculate` inalterado; ID elegível pode entrar **sem** arquivo bruto prévio; glob canônico permanece **cache** (N57), não história do botão. Sem `SearchHistoricalStrategies` / `GetLeaderBoard`. TradingView: aviso `tradingview_scan_out:ISS-025`, sem HTTP de busca. Allowlist/livro-razão = cópia paper apenas. F-021 **corrigido**; `tests/test_panel_ops.py` `N58Collective2SearchStrategiesScanTests` (7 nodeids). Merge **#78**. **ISS-024 permanece aberto** até rebuild operador. LIVE false.
- **N59 / F-022 (2026-11-19):** operador confirmou no EasyPanel — SearchStrategies HTTP 200 (846 Results); snapshot de ordens ativas HTTP 403 (5 IDs) / HTTP 414 (846 IDs). `_live_refresh_collective2` agora isola `c2_signal_feed.snapshot` (só IDs da lista nomeada de cópia paper; **não** a página SearchStrategies); falha do instantâneo → `collective2_active_orders_snapshot_failed:*` sem abortar varredura + histórico fechado. F-022 **corrigido** — `N59Collective2SnapshotIsolationTests` (2 nodeids). Merge **#79** (`2d609f0`). **ISS-024 permanece aberto**. LIVE false.
- **N60 / F-023 (2026-11-19):** após #79 no ar, o banner ainda era `collective2_refresh_failed:HTTPError`. `_live_refresh_collective2` isolou SearchStrategies (`sources_ok` collective2) da coleta por ID de histórico fechado; falhas parciais → `collective2_closed_trades_partial_failed:*`; orçamento de job `_C2_CLOSED_TRADES_COLLECT_BUDGET_SEC`; botão com `AbortController` (~45s). F-023 **corrigido** — `tests/test_panel_ops.py` `N60PartialClosedTradesCollectTests.test_n60_search_ok_closed_trades_partial_keeps_collective2_source`, `test_n60_search_strategies_http_error_still_collective2_refresh_failed`, `test_n60_candidates_reload_script_has_abort_signal_and_honest_timeout_copy`. **ISS-024 permanece aberto** até merge + rebuild operador. LIVE false.
- **N61 / F-024 (2026-11-25):** `APP_GIT_SHA` em `/healthz`, `/api/status` e Sinais (distinto de `UPSTREAM_COMMIT`); aviso da listagem `collective2_refresh_failed:HTTPError:{código}`; `refreshed_at` no início do POST com remoção do aviso velho de listagem; uma nova tentativa só em HTTP 429/5xx; hora e `sources_ok` no banner; `AbortController` N60 regressão. F-024 **corrigido** — `tests/test_panel_ops.py` `N61Collective2RefreshHonestyTests` (`test_n61_healthz_and_status_expose_app_git_sha_when_set`, `test_n61_healthz_unknown_when_app_git_sha_unset`, `test_n61_search_strategies_403_codes_issue_single_call`, `test_n61_search_strategies_503_retries_twice_then_succeeds`, `test_n61_start_refresh_strips_stale_listagem_issue_before_search_raises`, `test_n61_banner_meta_without_issues_and_version_line`, `test_n61_abort_controller_and_prodigy_constants_unchanged`). **ISS-024 permanece aberto** até merge `main` + rebuild EasyPanel + homologação operador. LIVE false.
- **N98 / validação 2026-12-14 (`/qa validar`, manual):** branch `feat/zigzag-structure` (não mergeada). Suíte 1055 OK, 22 skipped. Entregues N98.1–N98.6 e D1 (zigzag, M=2, K=1). Pendentes N98.0 (registro de SHA), N98.7, N98.8, N98.9, N98.10, N98.11, N98.12. Scripts do gate Beesy (`validation-stamp.py`, `validador-guardrail-materialize.py`) não existem neste repo: validação feita sem o gate oficial e sem auditores. Cobertura não medida. Sem finding CRITICAL/HIGH aberto.
- **N62 / validação 2026-11-27:** Código na frente `c849087` — `prodigy_rank` pérola P/L>0; `build_preapproval_queue` ≤10 sem TV; testes 133 passed. **F-025** **corrigido** via PR #84 em `main` + homolog. EasyPanel 2026-11-27 (pérola + refresh; botão libera sozinho). **F-026** docs N62.6 parcial. **ISS-024 fechado** no escopo homologado. LIVE false.
