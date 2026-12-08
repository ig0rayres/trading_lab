---
planner_subagent_id: N92.planner
auditor_subagent_id: plan-only
audited_at: null
findings_count: 0
severity_summary:
  CRITICAL: 0
  HIGH: 0
  MEDIUM: 0
  LOW: 0
audit_evidence_path: null
sprint_id: N92
planner: planejador-melhorias
status: plan_only
plan_only: true
titulo_humano: Stop e alvo do TimesFM passam a nascer da regra de saída, não da faixa
review: senior+qa
bom_ref: BOM-2, BOM-3
operator_decisions_locked_at: 2026-12-08
---

# Sprint N92 — Geometria de saída TimesFM: direção do modelo, stop e alvo da regra de saída

> Rascunho `/pmo plan` 2026-12-08 · frente `front/sinais-raw-path` · **somente este arquivo**  
> `plan_only: true` — não altera ROADMAP, sessão, ISSUES nem código. EXECUTE espera o pai após revisão.  
> ID: **N92** (livre: ROADMAP e `docs/.briefs/` sem N92; sessão `sprint_atual=N91`).  
> Base: `origin/main` **`17fe377`** (N90 TimesFM #114, N91 S&P/long-short/defer #115, #116 CLI). Um rebuild. Sem terceiro app. `LIVE_TRADING_ENABLED=false`.  
> `auditor_subagent_id: plan-only` — o pai dispara a revisão Fable; este rascunho **não** fabrica PASS.

## Classificação

Categoria **N**. Subtipo **feature-sem-dominio** (campo novo no formulário já existente de Análise Google; tickets passam a usar a regra de saída já carregada). Passo 2 pulado: não há tela nova nem entidade nova. ISSUES não gravado neste arquivo. `needs_diagnosis`: false — causa raiz e decisão do operador já estão neste briefing. `review: senior+qa`.

```yaml
category: N
confidence: alta
plan_only: true
sprint_atual_unchanged: N91
origin_main: 17fe377
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
operator_locked:
  timesfm_role: direction_and_filters_only
  filters_unchanged: min_expected_move_pct, max_band_pct
  stop_source: trader-exit_via_original
  target: 2R
  stop_pct: operator_setting_no_coded_default
  empty_stop_pct: suggestion_only_STOP_NOT_SET
  short_geometry: documented_gap_mirror
  deferral: n91_unchanged_uses_stored_stop_target
```

### Em uma frase

A previsão do Google continua só a dizer o lado e a filtrar; stop e alvo de cada candidato passam a nascer da regra de saída já usada no laboratório, com o múltiplo de duas vezes o risco que você escolheu — e sem o percentual de stop inventado por nós.

### O que muda para você

- No formulário de Análise Google aparece **Stop (%)**; vazio continua valendo, e aí o candidato fica só como sugestão.
- Com o percentual preenchido, compra usa a regra de saída original; venda espelha a mesma geometria (stop acima, alvo a duas vezes o risco abaixo).
- A tabela de candidatos mostra stop, alvo e a relação recompensa/risco calculados — não mais o ponto da faixa como se fosse alvo.
- Fila paper só recebe ticket com essa geometria; o adiamento até a abertura continua igual e usa o stop/alvo já gravados.
- Um único rebuild dos dois serviços de sempre; dinheiro real continua desligado. O valor de Stop (%) é **seu** — este plano não sugere número.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Stop e alvo deixam de nascer da faixa da previsão | Um candidato que hoje teria recompensa menor que o risco passa a ter alvo a duas vezes o risco, se você tiver preenchido Stop (%) |
| 2 | Campo Stop (%) no mesmo formulário de sempre | Vazio → motivo visível de só sugestão e zero arquivo novo na fila; preenchido com número positivo → candidatos mostram stop, alvo e relação |
| 3 | Compra reusa a regra de saída original; venda espelha | Teste com o skill presente: compra chama a função original; venda não altera a pasta do skill |
| 4 | Adiamento na abertura inalterado | Preço fresco contra o stop e o alvo **gravados** no sinal — não contra a faixa da previsão |
| 5 | Um deploy | Um rebuild; checklist só com nomes já existentes — Stop (%) não vira variável de ambiente |

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Skill/Command | Depende de |
|--------|---------|--------|---------------|------------|
| [ ] | P | N92.0 Revalidar o reuso Git First e a assinatura da regra de saída | `/git` | — |
| [ ] | M | N92.1 Ligar stop e alvo à regra de saída e ao campo Stop (%) | `/dev` | N92.0 |
| [ ] | P | N92.2 Mostrar stop, alvo e relação nos candidatos e no formulário | `/dev` | N92.1 |
| [ ] | P | N92.3 Fechar testes, adiamento com preços gravados e o checklist de um rebuild | `/qa testes` | N92.1, N92.2 |

**Ondas:** `N92.0` → `N92.1` → `N92.2` → `N92.3`. Sem paralelo: N92.1 e N92.2 compartilham o contrato dos campos do candidato.

---

## Objetivo

Um pacote (`trading-lab` e `trading-lab-webhook`):

1. **Papel do TimesFM (travado):** direção (`up`→compra, `down`→venda) e filtros já existentes (`min_expected_move_pct`, `max_band_pct`). A faixa (q10/q90) **não** vira stop nem alvo do ticket.
2. **Stop e alvo:** compra via `src/original.py` → `exit.parse_stop` / `parse_target('2R')` / `exit.compute(...)`. Venda: helper de lacuna documentada (skill é só compra) com `stop = entry*(1+pct)`, `target = entry - 2*(stop-entry)`; quantidade continua `short_size.size_short_trade`.
3. **Stop (%)** (`stop_pct`): setting novo, default vazio, `float > 0` na validação já usada. Vazio → `STOP_NOT_SET`, só sugestão, **zero** escrita na fila. **Não** gravar default numérico. **Não** sugerir valor neste plano.
4. **Alvo 2R:** decisão do operador (bate com o portão B `min_reward_risk: 2.0`). Não é limiar inventado de estratégia — já existe no portão.
5. **Entrada:** `last_close` da varredura. Adiamento N91 inalterado; rechecagem usa stop/alvo **armazenados**.
6. **Painel:** tabela de candidatos mostra stop, alvo e relação recompensa/risco.

## Achado de produção (2026-12-08)

Varredura TimesFM OK (503 previsões EUA). Hoje `_ticket_prices` / `size_with_upstream` usam `target=point_end` e `stop=min(q10)` (compra) / `max(q90)` (venda). Dados reais: mediana `|expected move|` 0,28%; faixa `(q90−q10)/preço` mediana 4,36% → recompensa:risco estruturalmente &lt; 1 (exemplo A: recompensa 0,70 / risco 1,36). `trader-budget.size_trade` exige `min_reward_risk` padrão **1.0**; `gate_b_risk.config_for_fx` exige **2.0** → praticamente nenhum candidato TimesFM dimensiona ou passa no portão.

## Estado atual (honesto)

- `origin/main` `17fe377`. Frente contém esse commit (`git merge-base --is-ancestor 17fe377 HEAD` = 0 neste planejamento).
- `DEFAULT_SETTINGS`: `signal_source_on`, `min_expected_move_pct`, `max_band_pct`, `max_symbols` — **sem** `stop_pct`.
- Elegibilidade ainda exige geometria da **faixa** (`_long_geometry_ok` / `_short_geometry_ok` com `point_end` e `stop_ref`/`q90_max`).
- `POST /api/timesfm/settings` já existe (sessão operador); `save_settings` recusa chave desconhecida.
- Formulário Análise Google: interruptor, movimento mínimo, faixa máxima, máx. ativos — **sem** Stop (%).
- Tabela de candidatos: ativo, mercado, lado, elegível, motivo — **sem** stop/alvo/relação.
- `market_defer.entry_still_valid` e `_resize_qty` já leem `signal['stop']` / `signal['target']`.
- `original.py` já exporta `exit.compute`, `parse_stop`, `parse_target`. `history.py` já chama esse trio (compra, `or-mid` + NR).
- Skill `trader-exit`: **somente compra**; `parse_stop` aceita `pct:X` (não `X%`); `parse_target('2R')` ok; `compute` recusa stop ≥ entrada e risco &lt; 0,05% do preço (`MIN_RISK_PCT`).
- `LIVE_TRADING_ENABLED` falso.

## Fora de escopo

- Conta real / host live / botão Live.
- Inventar ou sugerir o valor de Stop (%).
- Mudar `min_expected_move_pct`, `max_band_pct`, horizonte, teto de símbolos, interruptor de fonte (default continua desligado).
- Relaxar `min_reward_risk` do portão B (permanece 2.0) ou o de `size_trade` (permanece o do skill).
- Patch em `vendor/day-trader-skill`; subir o pino `3d0f4ef`.
- Terceiro EasyPanel; variável de ambiente que dimensione ordem.
- Reabrir universo S&P, venda B3/FOREX, horário estendido, cripto.
- Fechar ISS-007 / ISS-010 / ISS-011 / ISS-017 / ISS-025.

---

## Inventário Git First (N92.0 — plan-time 2026-12-08)

**Produto:** planejar contra `origin/main` **`17fe377`**. **Pré-código:** `git merge-base --is-ancestor 17fe377 HEAD` deve sair 0.

**Pino `day-trader-skill`:** host `/home/igor/cursor/trading-lab/vendor/day-trader-skill` = `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` = `refs/heads/main` no `ls-remote` de `Jakeschincariol/day-trader-skill`. **Não subir.** Frente `vendor/` vazia; testes com `UPSTREAM_DIR` nesse path.

**Assinatura inspecionada (`trader-exit/exit.py`):**

- `parse_stop(text)` → `("pct", Decimal(X))` **somente** se o texto casar `pct:X` (ex.: `pct:1`). `1%` / `1.5%` levantam `PlanError`. O campo do painel é «Stop (%)»; a chamada ao skill é `parse_stop("pct:%s" % stop_pct)`.
- `parse_target("2R")` → `("r", Decimal(2))`.
- `compute(entry, stop_rule, stop_param, target_rule, target_param, or_high=None, or_low=None, atr=None, atr_bars=None)` → dict com `entry`, `stop`, `target`, `risk`, `reward_risk`. Compra: stop = `entry * (1 - pct/100)` arredondado para baixo no centavo; alvo = entrada + R × risco. Recusa venda (stop ≥ entrada).
- `history.py` já: `parse_stop` / `parse_target(str(target_r)+'R')` / `compute`.

| Capacidade | Caminho / função | Decisão | Racional | Teste |
|------------|------------------|---------|----------|-------|
| Direção + filtros | `timesfm_scan.candidates` `expected_move_pct` / `band_pct` | **manter** | operador: TimesFM não define stop/alvo | critérios vazios → `CRITERIA_NOT_SET`; min/max inalterados |
| Faixa q10/q90 | `_forecast_row` `stop_ref` / `q90_max` | **manter só pesquisa/filtro** | banda continua o critério de faixa; **proibido** como preço de ticket | `_ticket_prices` / `size_with_upstream` não leem `point_end`/`stop_ref`/`q90_max` como stop/alvo |
| Stop/alvo compra | `original.exit.parse_stop` + `parse_target('2R')` + `compute` | **chamar** | `history.py` já reusa; não reescrever | skip honesto se vendor ausente |
| Stop/alvo venda | skill `compute` é só compra | **novo helper de lacuna** em `short_size` | mesma pasta da lacuna N91; **não** patch no vendor | simetria: stop acima, alvo = entrada − 2×risco |
| Qty compra | `original.budget.size_trade` + `bracket_order` | **chamar** com o plano de `compute` | `min_reward_risk` 1.0 do skill passa com 2R | long ainda chama `size_trade` |
| Qty venda | `short_size.size_short_trade` | **chamar** com stop/alvo do helper | N91 | `size_trade` **não** chamado no sell |
| Setting Stop (%) | `DEFAULT_SETTINGS` / `save_settings` / `_validate_optional_float` | **estender** | mesmo padrão nullable `float>0` | vazio → `STOP_NOT_SET`; `<=0` inválido |
| Painel form | `panel_ops_html` + `POST /api/timesfm/settings` | **estender** form; **reusar** POST | endpoint já existe | payload inclui `stop_pct` |
| Tabela candidatos | `_timesfm_candidates_table` | **estender** colunas | operador precisa ver a geometria | HTML com stop/alvo/relação |
| Validação ticket | `signal_copy.validate` | **chamar** (não mudar códigos) | geometria 2R já é válida | validate `[]` |
| Portão B | `gate_b_risk.signal_to_bracket_order` + `config_for_fx` `min_reward_risk: 2.0` | **chamar** | helpers já testáveis | 2R passa; 1R fictício continua recusado |
| Adiamento | `market_defer.entry_still_valid` / `_resize_qty` | **não mudar** | já usa stop/alvo do sinal | fixture TimesFM 2R: fresco dentro → None; no stop gravado → `STOP_BREACHED`; **sem** ler quantis |
| Fila | `enqueue_pending` | **chamar** | N90 | `stop_pct` vazio → 0 writes |
| Assinatura | `signal_copy.sign` | **chamar** | inalterado | HMAC como hoje |

### Lacunas (não tapar com chute)

| Tema | Fato | Tratamento |
|------|------|------------|
| Skill só compra na saída | `compute` recusa stop ≥ entrada | helper curto documentado; vendor intocado |
| Texto de `parse_stop` | operador vê «%»; skill quer `pct:X` | adaptar na borda; não inventar parser |
| Piso 0,05% do skill | `MIN_RISK_PCT` — não é setting do painel | `PlanError` → sugestão (`EXIT_COMPUTE_FAILED`); **não** recodificar o piso como default de Stop (%) |
| Valor de Stop (%) | operador não definiu número | `None`; este plano **não** sugere |
| Frente `vendor/` vazia | testes originais precisam `UPSTREAM_DIR` | skip se `trader-exit/exit.py` ausente no path efetivo |

---

## Technical Brief — Sprint N92

sprint: N92  
modulos: [src/timesfm_scan.py, src/short_size.py, src/panel_ops_html.py, src/original.py, src/market_defer.py, src/gate_b_risk.py, src/signal_copy.py, tests/test_timesfm_scan.py, tests/test_timesfm_enqueue.py, tests/test_panel_ops.py, tests/test_market_defer.py, tests/test_short_size.py]  
gerado_em: 2026-12-08

### Quality Constraints

- Maintain: `LIVE_TRADING_ENABLED=false`; TimesFM modules never import `process_after_gate_b`; paper only via existing TV pending + tv-worker.
- Maintain: vendor pin `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`; do not edit `vendor/day-trader-skill`; `trader-*` only via `src/original.py`.
- Maintain: `min_expected_move_pct` and `max_band_pct` semantics unchanged; quantile fields remain research/filter only.
- Maintain: Gate B `min_reward_risk: 2.0`; do not lower it. Target multiple is operator-locked **2R**.
- Maintain: N91 deferral; `entry_still_valid` / resize continue to use **stored** ticket stop/target, never TimesFM quantiles.
- Maintain: `POST /api/timesfm/settings` session-only; no new env that arms or sizes an order.
- Avoid: coding a numeric default for `stop_pct`; suggesting a stop percent in docs, comments, or TIGHT_DEFAULTS.
- Avoid: `parse_stop('%s%%' % x)` / `parse_stop(str(x)+'%')` — vendor regex is `pct:X`.
- Avoid: using `point_end` / `stop_ref` / `q90_max` as ticket stop or target.

### Technical Advisory

- [ABORDAGEM] Attach computed `ticket_stop`, `ticket_target`, `reward_risk` on candidate rows when `stop_pct` is set; enqueue and size those prices. Empty `stop_pct` → `STOP_NOT_SET`, `eligible=False`, 0 queue writes.
- [RISCO] Vendor `compute` refuses risk &lt; 0.05% of price — fail-open to suggestion, do not invent a panel floor. Cents rounding must keep R:R ≥ 2 so Gate B does not reject a 2R plan.
- [OPORTUNIDADE] Reuse `history.py` call shape; reuse `_validate_optional_float`; reuse `POST /api/timesfm/settings`; reuse `size_short_trade`.

> EXPIRES at end of Sprint N92.

### Caps numéricos (já existentes — não inventar limiar)

| Nome | Valor | Origem |
|------|-------|--------|
| Alvo | **2R** | operador 2026-12-08 (bate com portão B) |
| Portão B `min_reward_risk` | 2.0 | `gate_b_risk.config_for_fx` |
| `size_trade` `min_reward_risk` | 1.0 | vendor `trader-budget` default |
| Piso de risco do `compute` | 0,05% do preço | vendor `MIN_RISK_PCT` — recusa, não default de Stop (%) |
| Stop (%) | **vazio até você preencher** | decisão do operador — **sem número neste plano** |
| Risco / nocional | R$ 50 / R$ 5.000 | já em `signal_copy.validate` / `short_size` |

---

### Task N92.0 — Revalidar o reuso e a assinatura da regra de saída antes de escrever código

**Entrega:** Confirmação de que compra vai chamar a regra de saída original (`pct:X` + `2R`), que venda é lacuna documentada, e que o pino do skill não sobe.  
**Como conferir:** Verificação do vendor e o teste de pino; se o checkout faltar, pular com o padrão já usado — não fingir que o `main` foi revisado.  
**Por quê:** Um texto `1%` no skill quebra; um patch no vendor quebra o pino.

**Detalhe técnico**

P (docs + read-only verify). Re-check `git ls-remote` vs `docs/VENDOR-PIN.md` SHA `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Do not bump. Confirm:

```text
git merge-base --is-ancestor 17fe377 HEAD
python3 src/vendor_verify.py
UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill \
PYTHONPATH=src python3 -m unittest tests.test_image_pin
```

Confirm `original.py` loads `exit.compute`, `parse_stop`, `parse_target`. Confirm vendor `parse_stop` regex `pct:X` (not `X%`). Confirm `history.py` call shape. Confirm `size_trade` default `min_reward_risk` 1.0 and Gate B 2.0. Confirm `market_defer.entry_still_valid` reads `signal['stop']`/`signal['target']`. No product `src/` edits.

**Files (N92.0):** `docs/VENDOR-PIN.md`, `Dockerfile` (`ARG UPSTREAM_COMMIT`), `src/original.py`, `src/history.py`, `src/vendor_verify.py`, `tests/test_image_pin.py` (read). Host vendor `trader-exit/exit.py`.

Empty front `vendor/` is expected. Skip original-calling tests only when effective `UPSTREAM_DIR` (env or host path above) lacks `trader-exit/exit.py`. Prefer skip helper that honors `UPSTREAM_DIR`, not only `./vendor/`.

---

### Task N92.1 — Ligar stop e alvo à regra de saída e ao campo Stop (%)

**Entrega:** Candidatos TimesFM ganham stop e alvo da regra de saída (compra original, venda espelhada) quando você preenche Stop (%); vazio deixa tudo como sugestão e não escreve na fila.  
**Como conferir:** Com Stop (%) vazio, zero arquivo na fila mesmo com interruptor e critérios ligados; com o campo preenchido, a relação recompensa/risco do ticket fica pelo menos 2 e a validação de sinal aceita.  
**Por quê:** Hoje o alvo é o ponto da previsão e o stop é a faixa — a relação nasce menor que 1 e o portão recusa.

**Detalhe técnico**

**Estado atual**: tickets `target=point_end`, `stop=min(q10)` / `max(q90)`; elegibilidade exige geometria da faixa; settings sem `stop_pct`.  
**Estado desejado**: TimesFM decides direction + existing filters only. Ticket prices from exit geometry. `stop_pct` nullable, no coded default.  
**Fonte(s):** achado de produção 2026-12-08; decisão do operador (direção/filtros vs saída; alvo 2R; Stop (%) vazio = só sugestão).  
**Módulo(s):** `src/timesfm_scan.py`, `src/short_size.py`.  
**Risco:** MEDIUM — muda o contrato dos tickets TimesFM e quebra testes N91 que assumem faixa como preço.  
**Task size:** M.

**executor_prompt**:
### Quality Brief (Sprint N92)
{paste Technical Brief above}

Melhoria: TimesFM tickets use trader-exit geometry (long) / documented short mirror; new nullable stop_pct.
Objetivo:
1. `DEFAULT_SETTINGS['stop_pct']=None`. `save_settings` validates with existing `_validate_optional_float` (`None` or `float>0`). Unknown keys still `UNKNOWN_FIELD`.
2. **Do not** put a numeric default in settings, TIGHT_DEFAULTS, env, or comments.
3. `candidates()`: keep `min_expected_move_pct` / `max_band_pct` / `CRITERIA_NOT_SET` / `BELOW_MIN_MOVE` / `BAND_TOO_WIDE` / market / direction checks. **Remove** quantile `_long_geometry_ok` / `_short_geometry_ok` as eligibility (those compared `point_end` vs q10/q90). After filters pass: if `stop_pct` is None → `eligible=False`, `reason='STOP_NOT_SET'`, no ticket prices. Else compute prices; on failure → not eligible, `reason='EXIT_COMPUTE_FAILED'` (or vendor `PlanError` name mapped to that token — one stable reason). On success → attach `ticket_entry` (= last_close), `ticket_stop`, `ticket_target`, `reward_risk`; `eligible=True`, `reason='OK'`.
4. Long: `load_original().exit.parse_stop('pct:' + format_stop_pct)`, `parse_target('2R')`, `compute(entry, sr, sp, tr, tp)` **without** or_high/or_low. Use returned `stop`/`target` (cent plan). Format `pct:` so vendor regex matches (no `%` suffix).
5. Short documented-gap helper in `src/short_size.py` (same gap module as N91 qty): `stop = entry * (1 + pct/100)`, `target = entry - 2 * (stop - entry)`. Do **not** call long `compute` and invert. Do **not** edit vendor. Qty still `size_short_trade` with those prices. Round so stored R:R is **≥ 2** (cent conservative: short stop away from entry) — Gate B 2.0 must not fail a constructed 2R.
6. `_ticket_prices` / `_build_ticket_body` / `size_with_upstream` use attached ticket prices, **never** `point_end`/`stop_ref`/`q90_max` as stop/target. Long size still `size_trade`+`bracket_order`; sell still `size_short_trade` only.
7. `_forecast_row` may keep quantile fields for `band_pct` display/filter.
8. `enqueue_once`: `STOP_NOT_SET` rows never reach `enqueue_pending`. Toggle off still 0 writes.
9. Entry remains `last_close`. `strategy_key=signal_copy`. No `process_after_gate_b` in timesfm*. LIVE false.

Arquivos: src/timesfm_scan.py, src/short_size.py, tests/test_timesfm_scan.py, tests/test_timesfm_enqueue.py, tests/test_short_size.py
reuse_targets:
  - component: src/original.py exit.compute
    reuse_as: call
    note: long only; parse_stop pct:X not X%
    convergence_check: rg "parse_stop|parse_target|compute" src/timesfm_scan.py
  - component: src/history.py exit trio
    reuse_as: copy_pattern
    convergence_check: rg "parse_target\\('2R'\\)|parse_target\\(\"2R\"\\)" src/timesfm_scan.py
  - component: src/short_size.py size_short_trade
    reuse_as: call
    convergence_check: rg "size_short_trade" src/timesfm_scan.py
  - component: vendor trader-exit compute
    reuse_as: forbid
    note: FORBIDDEN to patch vendor; short helper stays in lab
    convergence_check: git -C "${UPSTREAM_DIR:-/home/igor/cursor/trading-lab/vendor/day-trader-skill}" diff --quiet
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-secrets-scan
        target: src/timesfm_scan.py
        check: rg "HF_TOKEN|sk_live|ALPACA_SECRET" src/timesfm_scan.py src/short_size.py; test $? -ne 0
        pass_condition: no matches
  - class: deploy-wiring
    guardrails:
      - id: live-false-no-stop-env
        target: src/timesfm_scan.py
        check: rg "LIVE_TRADING_ENABLED=false" Dockerfile && (rg "STOP_PCT|TIMESFM_STOP" src/timesfm_scan.py src/short_size.py; test $? -ne 0)
        pass_condition: no env that sizes stop
Cenários de teste:
  1. stop_pct None + signal_source_on + criteria set → 0 pending files; candidates reason STOP_NOT_SET.
  2. stop_pct set + up row → ticket target/stop from compute (not point_end/q10); |target-entry|/|entry-stop| ≥ 2; signal_copy.validate [] (signed).
  3. stop_pct set + down row → stop > entry > target; R:R ≥ 2; size_trade not called; size_short_trade called; validate [].
  4. Long vendor test (`skipUnless` effective UPSTREAM_DIR has trader-exit/exit.py): parse_stop/compute actually invoked (mock spy or compare to orig.exit.compute).
  5. Generated ticket through gate_b helpers: `signal_to_bracket_order` + `evaluate_signed_signal` (existing `now` pattern in tests/test_gate_b_risk.py) → paper_allowed; R:R 1.0 fixture still rejected.
  6. Quantile-wide forecast (move 0.28%, band 4.36%) with filters that pass + stop_pct set → eligible and R:R ≥ 2 (the production shape).
  7. Regression: criteria unset still CRITERIA_NOT_SET before STOP_NOT_SET; toggle off 0 writes; FOREX still MARKET_NOT_PAPER.

---

### Task N92.2 — Mostrar stop, alvo e a relação nos candidatos e o campo Stop (%) no formulário

**Entrega:** Análise Google ganha o campo Stop (%) no mesmo formulário, e a tabela de candidatos lista stop, alvo e relação recompensa/risco quando existirem.  
**Como conferir:** Abrir Análise Google — o campo está lá, vazio por padrão; um candidato OK mostra os três números; um com Stop (%) vazio mostra o motivo de só sugestão e traço nos preços.  
**Por quê:** Sem isso você não vê se a geometria nova entrou nem preenche o percentual.

**Detalhe técnico**

P (1–2 files). Extend `_timesfm_settings_form` label **Stop (%)** (`name="stop_pct"`), empty when None, `type="number" step="any"`. JS payload `stop_pct: form.stop_pct.value===''?null:Number(...)`. Reuse existing `POST /api/timesfm/settings` — do not add a new route. `_timesfm_candidates_table`: columns stop, alvo, R:R from `ticket_stop` / `ticket_target` / `reward_risk` (dash when absent). GET must not run the model or place orders. Portuguese labels like the other fields. Update `docs/N90-TIMESFM.md` criteria bullet only if that file is already the operator map for this form (one line: Stop (%) empty = só sugestão). No suggested numeric example in the docs.

**Files:** `src/panel_ops_html.py`, `tests/test_panel_ops.py` (or scan HTML test if panel_ops already covers Análise Google), `docs/N90-TIMESFM.md` (optional one-line).

Do not edit `v4_web_dashboard.py` unless the POST body whitelist appears there — today it forwards JSON to `save_settings`.

---

### Task N92.3 — Fechar testes, conferir o adiamento com preços gravados e o checklist de um rebuild

**Entrega:** Prova de que tickets 2R passam na validação e no portão, que Stop (%) vazio não escreve fila, que a compra usa o skill quando ele está presente, e que a rechecagem na abertura olha o stop gravado.  
**Como conferir:** Rodar a bateria abaixo; pular com honestidade se o skill faltar; homologação ganha uma linha N92 sem pretender fill.  
**Por quê:** Pacote único só fecha com evidência; HTTP 200 não é fill.

**Detalhe técnico**

P (tests + docs). No new product behaviour. Document unittest runner. Append `docs/HOMOLOGATION.md` + `docs/TEST-EVIDENCE.md` with **what actually ran**. Deploy checklist env **names only** (no new stop env).

Deferral verification (must not change `market_defer.py` unless a test-only hook is missing): add tests in `tests/test_market_defer.py` that a TimesFM-shaped signed ticket (entry last_close, stop/target from 2R geometry, **no quantile keys required**) is `entry_still_valid` None when fresh is between stored stop and target; `STOP_BREACHED` when fresh crosses **stored** stop; does not read `stop_ref`/`q90_max`/`point_end`. Resize still uses stored stop/target. Do not recompute exit at open in this sprint.

**Acceptance:**

```text
UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill \
PYTHONPATH=src python3 -m unittest \
  tests.test_timesfm_scan \
  tests.test_timesfm_enqueue \
  tests.test_short_size \
  tests.test_signal_copy \
  tests.test_gate_b_risk \
  tests.test_market_defer \
  tests.test_panel_ops \
  tests.test_image_pin
```

Then:

```text
UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill \
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Skip original-calling tests only via `_vendor_ready()` honoring `UPSTREAM_DIR`. Confirm `rg process_after_gate_b src/timesfm_scan.py src/short_size.py` non-zero. Confirm `rg "parse_stop" src/timesfm_scan.py`. LIVE false. No fill claim.

Arquivos: tests listed above, docs/HOMOLOGATION.md, docs/TEST-EVIDENCE.md

---

## Decisões do operador

| nº | Decisão | Estado | Efeito nesta sprint |
|----|---------|--------|---------------------|
| 1 | Papel do TimesFM | **Travado:** direção + filtros já existentes | Faixa não vira stop/alvo |
| 2 | Origem do stop/alvo | **Travado:** regra de saída via `original.py` (compra); espelho documentado (venda) | Não reimplementar `compute` longo |
| 3 | Alvo | **Travado: 2R** | Bate com portão B 2.0 |
| 4 | Stop (%) | **Você preenche.** Campo vazio/NULL. **Este plano não sugere número.** | Vazio ⇒ `STOP_NOT_SET`, nunca fila |
| 5 | Entrada | **Travado:** último fechamento da varredura | Rechecagem N91 inalterada |
| 6 | Adiamento | **Travado:** N91; usa stop/alvo gravados | Sem recalcular saída na abertura nesta sprint |
| 7 | Rebuild | **Um** rebuild dos dois serviços | Sem terceiro app |
| 8 | LIVE | **false** | Sem host/chave real |

---

## Riscos

| Risco | Mitigação |
|-------|-----------|
| Skill recusa `X%` em vez de `pct:X` | N92.0 + chamada explícita `pct:`; teste vendor-dependent |
| Stop (%) menor que o piso 0,05% do skill | `EXIT_COMPUTE_FAILED` → sugestão; não recodificar o piso como default |
| Arredondamento a centavo deixa R:R 1,99 e o portão recusa | Conservar R:R ≥ 2 no helper curto; compra usa o dict do `compute` |
| Testes N91 ainda tratam `point_end` como alvo | Atualizar `test_timesfm_scan` / enqueue na mesma sprint |
| Overtrading se fonte + Stop (%) + critérios ligados | Interruptor continua desligado por padrão; Stop (%) vazio = zero fila |
| Frente sem `17fe377` | N92.0 STOP até ancestral |

---

## Checklist de deploy (um rebuild — nomes só)

Serviços: `trading-lab` e `trading-lab-webhook` (mesma imagem). **Não** criar app. **Não** criar env de Stop (%).

| Nome | Função |
|------|--------|
| `LIVE_TRADING_ENABLED` | permanece `false` |
| `TIMESFM_ENABLED` | já N90 |
| `TIMESFM_CHECKPOINT` | já N90 |
| `TIMESFM_HORIZON` | opcional |
| `TIMESFM_INFER_TIMEOUT_SEC` | teto CPU |
| `TIMESFM_SCAN_INTERVAL_SEC` | cadência |
| `HF_HOME` | cache dos pesos |
| `DASHBOARD_ROOT` | settings + snapshot |
| `TV_QUEUE_DIR` | fila pendente |
| `USD_BRL_REFERENCE` | fx |
| `SIGNAL_COPY_SECRET` | HMAC (não imprimir valor) |
| `UPSTREAM_DIR` / `UPSTREAM_COMMIT` | pino skill |

Painel (não env): `stop_pct` no JSON `intelligence/timesfm_settings.json` via Análise Google.

Pós-rebuild (você): preencher **Stop (%)** se quiser fila; conferir candidatos com stop/alvo/relação; com o campo vazio, **zero** pendente novo. HTTP 200 / fila / `PAPER_GATEWAY_QUEUE_ONLY` **não** é fill.

---

## Contratos afetados

- Settings TimesFM: chave nova `stop_pct` (nullable float &gt; 0) no JSON de settings e no `POST /api/timesfm/settings` (rota já existente; sessão operador).
- Candidatos / tickets `source=timesfm`: `stop` e `target` passam a ser geometria 2R, não quantis; payload da fila TV inalterado em chaves (`entry`/`stop`/`target`/`side`/`quantity`).
- Painel Análise Google: campo Stop (%); colunas stop/alvo/R:R na tabela de candidatos.
- Sem chave nova no catálogo; sem contrato cross-repo; sem migrate.
- `bom_ref`: BOM-2, BOM-3.

## Assumido

- ID N92 livre (confirmado neste planejamento: sem bloco ROADMAP N92, sem brief N92). Pai confirma ao inserir ROADMAP.
- ISSUES preview não gravado neste arquivo (pedido: somente o briefing).
- Verificador ainda **não** rodou (`auditor_subagent_id: plan-only`).
- O número de Stop (%) permanece decisão sua — nenhuma hipótese numérica fecha o plano.
- N92.0 confirma `git merge-base --is-ancestor 17fe377 HEAD` antes de código.

## Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `AGENTS.md` | Git First; NO_TRADE |
| `ENGINEERING_RULES.md` | REUSE FIRST; `src/original.py` |
| `.cursor/rules/10-general.mdc` | sem terceiro EasyPanel; LIVE false; não inventar limiar |
| `.cursor/rules/20-backend-python.mdc` | só paper-gateway fala com corretora |
| `.cursor/rules/30-triggers.mdc` | gatilho só no painel; sem env que dimensione ordem |
| `.cursor/rules/40-markets.mdc` | fill = evidência da conta demo; LIVE false |
| `.cursor/rules/60-testing.mdc` | assertar recusa; sem corretora live |
| `docs/.briefs/N90-TIMESFM-STRATEGIES.plan.md` | formato; fila só com critérios; original sizing |
| `docs/.briefs/N91-SP500-LONGSHORT-24H.plan.md` | short sizer lacuna; defer usa stop/alvo gravados; Gate B 2.0 |
| `docs/VENDOR-PIN.md` | SHA `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `docs/PROJECT-BRIEF.md` | Plano de Montagem BOM-2/3 |
| `docs/N90-TIMESFM.md` | critérios no painel (sem Stop %) |
| `src/original.py` | `exit`: `compute`, `parse_stop`, `parse_target` |
| `src/history.py` | `parse_stop` / `parse_target` / `compute` |
| `src/timesfm_scan.py` | `DEFAULT_SETTINGS`; `_ticket_prices`; `size_with_upstream`; `candidates` |
| `src/short_size.py` | `size_short_trade` |
| `src/gate_b_risk.py` | `min_reward_risk: 2.0`; `signal_to_bracket_order` |
| `src/signal_copy.py` | `validate` geometria long/short |
| `src/market_defer.py` | `entry_still_valid` lê `signal['stop']`/`target` |
| `src/panel_ops_html.py` | form Análise Google; `_timesfm_candidates_table` |
| `src/v4_web_dashboard.py` | `POST /api/timesfm/settings` |
| `tests/test_gate_b_risk.py` | `signal_to_bracket_order`; short 2R passa / 1R recusa |
| `tests/test_feature7_anchor_ceilings.py` | `_vendor_ready()` skip |
| `config/universe.json` | universo não-EUA residual |

## Gate da sprint

Unittest N92.3 verde: tickets gerados com R:R ≥ 2; `signal_copy.validate` vazio; portão B aceita 2R (helpers existentes); `stop_pct` vazio ⇒ 0 writes e `STOP_NOT_SET`; compra chama `compute` quando o vendor está presente (senão skip); venda simétrica sem patch no skill; adiamento usa stop/alvo gravados; LIVE false; um rebuild. Sem fill inventado.

## Próximo passo (pai)

1. Revisão Fable / plan-verifier neste arquivo (`auditor_subagent_id` ainda `plan-only`).  
2. PASS → bloco `## Sprint N92` no ROADMAP e `/pmo sprint`.  
3. EXECUTE: N92.0 `git merge-base --is-ancestor 17fe377 HEAD` **antes** de código de produto. `sprint_atual` permanece N91 até o pai iniciar a sprint.
