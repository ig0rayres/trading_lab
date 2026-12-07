---
planner_subagent_id: N90.planner
auditor_subagent_id: N90.plan-verifier
audited_at: 2026-12-07
findings_count: 7
severity_summary:
  CRITICAL: 0
  HIGH: 1
  MEDIUM: 4
  LOW: 2
audit_evidence_path: docs/.briefs/N90.plan-verifier.md
sprint_id: N90
planner: planejador-melhorias
status: PASS_WITH_FIXES
plan_only: true
titulo_humano: Google anota cada ordem e pode sugerir entrada
review: senior+qa
bom_ref: BOM-2, BOM-3
operator_decisions_locked_at: 2026-12-07
---

# Sprint N90 — TimesFM real: anota o laço e pode sugerir entrada (fail-open)

> Rascunho `/pmo plan` 2026-12-07 · **atualizado** com decisões do operador e correções `PASS_WITH_FIXES` (N90.plan-verifier) · frente `front/sinais-raw-path` · **somente este arquivo**  
> `plan_only: true` — não altera ROADMAP, sessão, ISSUES nem código. EXECUTE espera o pai após estas correções.  
> ID: **N90** (sessão `sprint_atual=N89`). Um rebuild. Sem terceiro app. `LIVE_TRADING_ENABLED=false`.

## Classificação

Categoria **N**. Subtipo **feature-com-dominio** (modelo na imagem, anota o laço e nasce como provedor de sinal). Passo 2 pulado (N31/N43 já cobriram adaptador e tela). ISSUES não gravado neste arquivo. `needs_diagnosis`: false. `review: senior+qa`.

```yaml
category: N
confidence: alta
plan_only: true
sprint_atual_unchanged: N89
operator_locked:
  influence: annotate_only_never_reject
  checkpoint: google/timesfm-2.5-200m-pytorch
  weights: first_run_hf_cache
  signal_source: timesfm-scan_gated
```

### Em uma frase

O modelo do Google passa a anotar cada ordem nova (nunca recusa) e, se você ligar um interruptor à parte, também sugere entradas no mesmo laço demo — sem números inventados e sem segundo sistema.

### O que muda para você

- Depois de um rebuild, cada ordem nova ganha um selo concorda / discorda / neutro; se o modelo falhar, a ordem segue como hoje.
- O modelo **não** recusa ordem. O interruptor de influência existe e **permanece desligado**; nesta sprint ele não muda tamanho nem prioridade.
- Aparece um provedor TimesFM em Sinais, com candidatos (símbolo, lado, horizonte, previsão e preço de referência).
- Esses candidatos **só** viram ordem paper pelo caminho já existente (fila TV → portões → demo/freio) e **só** se você ligar `timesfm_signal_source_on` **e** preencher os números de entrada. Sem isso, ficam só como sugestão.
- Um único pacote, mesmos dois serviços EasyPanel.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Pacote único com o modelo 2.5 | Análise Google deixa de ser só «indisponível» depois do rebuild e das variáveis ligadas |
| 2 | Selo em toda ordem nova, sem recusa | Um sinal que hoje passa continua passando com o modelo ligado, desligado ou em erro |
| 3 | Provedor TimesFM em Sinais | Candidatos listados como os outros provedores, com previsão e preço de referência |
| 4 | Fila só com interruptor ligado e números seus | Interruptor desligado → zero arquivo novo na fila; sem os seus números → só sugestão |
| 5 | Stop/quantidade do skill já existente | Se o orçamento/risco original não fechar stop e quantidade, o candidato não entra na fila |
| 6 | Um deploy | Um rebuild; checklist só com nomes de variável e dos dois interruptores |

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Skill/Command | Depende de |
|--------|---------|--------|---------------|------------|
| [ ] | P | N90.0 Revalidar reuso Git First e o pino do skill de day trade | `/git` | — |
| [ ] | G | N90.1 Colocar o modelo oficial na imagem e devolver a previsão numérica | `/dev` | N90.0 |
| [ ] | M | N90.2 Reusar as velas já existentes como série do modelo | `/dev` | N90.0 |
| [ ] | M | N90.3 Anotar cada ordem nova no trabalhador da fila, sem recusa | `/dev` | N90.1, N90.2 |
| [ ] | M | N90.4 Mostrar selo, candidatos TimesFM e o relatório do dia | `/dev` | N90.3, N90.6 |
| [ ] | M | N90.5 Expor os dois interruptores e os campos de critério, todos desligados/vazios | `/dev` | N90.3 |
| [ ] | M | N90.6 Rodar a varredura TimesFM no mesmo supervisor do painel | `/dev` | N90.1, N90.2 |
| [ ] | M | N90.7 Enfileirar candidatos só pelo caminho já existente, com trava do interruptor | `/dev` | N90.5, N90.6 |
| [ ] | P | N90.8 Fechar testes de regressão e o checklist de um único rebuild | `/qa testes` | N90.4, N90.7 |

**Ondas:** `N90.0` → `N90.1 ∥ N90.2` → `N90.3 ∥ N90.6` → `N90.4 ∥ N90.5` → `N90.7` → `N90.8`.  
N90.4 e N90.5 só em paralelo se os arquivos do painel Central vs Sinais forem disjuntos; se ambos tocarem o mesmo HTML do menu, serializar **N90.4 → N90.5**.

---

## Objetivo

Um pacote (serviços `trading-lab` e `trading-lab-webhook`):

1. **Anotação (sempre, fail-open):** TimesFM 2.5 CPU marca concorda/discorda/neutro em **toda ordem nova**. Nunca é recusa nova nos portões A/B. `timesfm_order_influence_on` default **OFF**; nesta sprint **não** altera tamanho/prioridade mesmo se alguém ligar o interruptor.
2. **Fonte de sinal (opt-in):** job `timesfm-scan` no `v4-ops` percorre o universo já configurado, gera candidatos `source=timesfm` visíveis em Sinais. Paper **somente** pela fila TV pendente → `tv-worker` → Gate A/B → `demo_operation_on` / kill switch → `process_after_gate_b`, e **somente** com `timesfm_signal_source_on=true` **e** critérios de entrada preenchidos por você **e** stop/preço/qty vindos de `trader-budget` / `trader-risk` via `src/original.py`.

## Estado atual (honesto)

- Adaptador devolve `UNAVAILABLE` salvo env + checkpoint + ≥4 pontos + imports. `run_timesfm_forecast` descarta valores (`forecast_shape` só).
- Imagem sem timesfm/numpy/torch. Análise Google = indisponível.
- Série barata = qty/score do diário, não preço.
- Universo: `config/universe.json` (US, B3, cripto BRL, FOREX). FOREX sem vela neste `src/`.
- Fila: `c2_demo_ingest.enqueue_pending` → `TV_QUEUE_DIR`. Worker já aplica Gate A/B.
- Catálogo **não** tem chave `timesfm` (evitar `STRATEGY_UNKNOWN` / mudança de Gate B): paper usa `strategy_key=signal_copy` + `source`/`provider=timesfm`.
- `LIVE_TRADING_ENABLED` falso.

## Fora de escopo

- Conta real / host live / botão Live.
- Recusa dura por concordância TimesFM; tamanho/prioridade a partir do forecast.
- Inventar movimento mínimo, spread de quantil, horizonte de entrada ou teto de símbolos.
- Nova chave de catálogo que altere códigos do Gate B.
- Terceiro EasyPanel, GPU, MLX, pesos 3.0.
- Reimplementar `trader-*`; feed Alpaca Market Data; Clear/OANDA; varredura TradingView (ISS-025).
- Fechar ISS-007 / ISS-010 / ISS-011 / ISS-017.

---

## Inventário Git First (N90.0 — plan-time 2026-12-07; decisões travadas)

**Pino `day-trader-skill`:** `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` = `main` no `ls-remote`. **Não subir.** Vendor local nesta frente vazio.  
TimesFM: PyPI `timesfm[torch]`; checkpoint **confirmado** `google/timesfm-2.5-200m-pytorch`; pesos **confirmados** na primeira subida + volume HF.

| Capacidade | Caminho / função | Decisão | Racional | Teste |
|------------|------------------|---------|----------|-------|
| Adaptador | `src/timesfm_context.py` | **estender** | Devolver ponto+quantis; cache; timeout fail-open | `tests/test_timesfm_context.py` |
| Pacote oficial | `timesfm[torch]` 2.5 | **reusar API** | Apache-2.0; 3.0 fora | sem pesos no git |
| Velas US/B3 | `v4_equity_feed.fetch_public_candles` | **chamar** | Yahoo público já no lab | fixture, sem HTTP live |
| Velas cripto BRL | `v4_crypto_feed.fetch_public_candles` | **chamar** | só 3 pares BRL | lacuna USD documentada |
| Universo | `config/universe.json` | **ler** | 7 ações/cripto + FOREX; FOREX skip | scan não inventa vela FOREX |
| Orçamento/stop | `src/original.py` → `budget.size_trade`, `budget.bracket_order`, `risk.check`, `exit.parse_stop`/`compute` | **chamar, não reescrever** | C2 já exige stop+preço+qty para ticket | se original falhar → sugestão só |
| Enfileirar | `c2_demo_ingest.enqueue_pending` / `pending_path_for_signal` | **chamar** | Mesma fila TV; idempotência por stem | toggle off → 0 writes |
| Assinatura | `signal_copy.sign` | **chamar** | Worker valida HMAC como C2 | secret já exigido no ingest |
| Família paper | `strategy_key=signal_copy` | **reusar** | Gate B inalterado; `source=timesfm` no payload | catálogo sem chave nova |
| Worker / portões | `tradingview_worker.process_one`, `gate_b_strategy_reject`, `gate_b_loss_reject` | **não mudar códigos** | Anotar ao lado; recusa = as de hoje | paridade on/off |
| Fila paper | `process_after_gate_b` | **não importar** de `src/timesfm*.py` | Só o worker chama | `rg` deve falhar |
| Supervisor | `scripts/run.sh`, `scripts/v4_ops_main.sh` | **estender** (mesmo padrão `c2-active-feed`) | Um processo v4-ops | `test_v4_ops_layout.py` |
| Relatório diário | `evolution_engine.review` | **estender** | Concordância × fill/PnL | orders_sent=0 |
| Flags | `control_flags` + `TRIGGER_PATCH_FIELDS` | **estender** | Dois booleanos default false; critérios nullable | PATCH não envia ordem |
| Painel | `panel_ops_*`, Análise Google, Sinais | **estender** | Provedor como os outros | GET sem inferência pesada |

### Lacunas de série (não tapar)

| Mercado | Fonte | Lacuna |
|---------|-------|--------|
| US | Yahoo 1d/1h | não é Alpaca |
| B3 | Yahoo `.SA` | sem Clear |
| Cripto BRL | Binance 3 pares | cripto Alpaca USD ausente |
| FOREX `EURUSD` no universo | nenhuma vela | skip + motivo; sem preço inventado |
| qty/score do diário | `_cheap_context_series` | **proibido** como contexto do modelo |

---

## Technical Brief — Sprint N90

sprint: N90  
modulos: [src/timesfm_context.py, src/timesfm_series.py, src/timesfm_annotate.py, src/timesfm_scan.py, src/tradingview_worker.py, src/c2_demo_ingest.py, src/evolution_engine.py, src/panel_ops_data.py, src/panel_ops_html.py, src/risk_control_flags.py, src/v4_web_dashboard.py, src/original.py, scripts/run.sh, scripts/v4_ops_main.sh, Dockerfile, requirements.txt, config/universe.json, migrations/]  
gerado_em: 2026-12-07

### Quality Constraints

- Maintain: `LIVE_TRADING_ENABLED=false`; TimesFM modules never import `process_after_gate_b`; paper only via existing TV pending + tv-worker.
- Maintain: `trader-*` only via `src/original.py`; pin `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`; do not bump; do not add catalog key `timesfm`.
- Maintain: annotation never rejects; Gate A/B codes identical with scan/annotate on, off, timeout, or UNAVAILABLE.
- Avoid: inventing min expected move, quantile-spread cutoff, entry horizon, or max-symbols cap; nullable/absent = suggestion-only, never queued.
- Avoid: third EasyPanel app; GPU; TimesFM 3.0 weights; qty/score as price; `timesfm_signal_source_on` default true.

### Technical Advisory

- [ABORDAGEM] Scan writes suggestion JSON always; enqueue reuses `enqueue_pending` only when ledger toggle is on AND operator criteria are set AND original sizing returns stop+qty.
- [RISCO] Universe scan on CPU + duplicate tickets vs TradingView/C2 on the same symbol — cap symbols is OPERATOR DECISION; distinct idempotency `timesfm|symbol|day|horizon`; do not suppress other providers.
- [OPORTUNIDADE] First-run HF cache volume (locked) + process singleton keeps one image without baking weights.

> EXPIRES at end of Sprint N90.

---

### Task N90.0 — Revalidar o reuso e o pino do skill antes de escrever código

**Entrega:** Confirmação de que o modelo oficial, as velas, o orçamento original e a fila TV serão reusados, sem subir o skill; pino Docker igual ao documento; versões PyPI do torch CPU, numpy e timesfm gravadas sem chute.  
**Como conferir:** Rodar a verificação do vendor e os testes de pino listados abaixo; se o checkout do skill faltar nesta frente, os testes que chamam o módulo original pulam com o padrão já usado no laboratório — não fingir que o `main` foi revisado.  
**Por quê:** Sem pino e sem versões conferidas o pacote sobe com skill errado ou dependência inventada.

**Detalhe técnico**

P (docs + read-only verify). Re-check `git ls-remote` vs `docs/VENDOR-PIN.md` SHA `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Do not bump. Confirm `original.py` APIs `size_trade`, `bracket_order`, `check`, `parse_stop`. Confirm `c2_demo_ingest.enqueue_pending`. No product `src/` edits except recording PyPI pins in this brief if N90.0 is allowed a docs append — prefer a line under this task «PyPI pins (N90.0)» filled at execute, **do not guess versions in planning**.

**Files (N90.0):**
- `docs/VENDOR-PIN.md` (read)
- `Dockerfile` (read `ARG UPSTREAM_COMMIT`)
- `tests/test_image_pin.py` (Docker pin vs vendor doc — `test_dockerfile_pin_matches_vendor_pin_doc`)
- `src/vendor_verify.py` (offline parity against real upstream)
- `tests/test_vendor_verify.py` (if present on the front)
- `tests/test_feature7_anchor_ceilings.py` (`_vendor_ready()` skip pattern to copy)

**Acceptance (must run / skip honestly):**

```text
python3 src/vendor_verify.py
python3 -m unittest tests.test_image_pin tests.test_vendor_verify
```

If local `vendor/day-trader-skill` is empty: clone the pin from `docs/VENDOR-PIN.md` into that path **or** skip tests that call `src/original.py` without mocks using existing `_vendor_ready()` (`tests/test_feature7_anchor_ceilings.py`: `_VENDOR_RISK.is_file()`). Do not claim current main from an empty folder. `vendor_verify.py` requires the checkout (it `load_original()`). Docker image still clones the pin at build (`tests/test_image_pin.py` does not need vendor files — it only diffs Dockerfile vs VENDOR-PIN.md).

**PyPI pins for N90.1 (do not guess):** at N90.0 execute, query PyPI for current `timesfm` (extra `torch`), `numpy`, and CPU-index `torch`. Record exact versions in this brief under «PyPI pins (N90.0)» and in N90.1 requirements/Dockerfile. Placeholder until that query:

```text
PyPI pins (N90.0): torch==<from PyPI CPU index>  numpy==<from PyPI>  timesfm[torch]==<from PyPI>
```

N90.1 must not invent those numbers.

---

### Task N90.1 — Colocar o modelo oficial na imagem e devolver a previsão numérica

**Entrega:** O mesmo container tem o modelo CPU 2.5 e devolve pontos e faixa, não só o formato vazio.  
**Como conferir:** Corredor de teste com valores → dica com horizonte; modelo ausente → indisponível sem número inventado; dinheiro real desligado na imagem.  
**Por quê:** Hoje o adaptador joga a previsão fora e a imagem não instala o pacote.

**Detalhe técnico**

**Estado atual**: shape-only; no deps; `run_timesfm_forecast` tries `timesfm3.mlx.TimesFM3Forecaster` first (wrong on this Linux image).  
**Estado desejado**: point+quantiles; singleton cache; **torch 2.5 only** (no MLX / timesfm3 path); CPU torch; first-run HF cache; checkpoint 2.5 locked; **exact pins from N90.0 PyPI query**.  
**Task size**: G.

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief above}

Melhoria: official TimesFM 2.5 CPU in existing image; return numeric forecast.
Objetivo: (1) Pin **exact** versions in `requirements.txt` and Dockerfile from **N90.0 PyPI record** — `torch` from the CPU wheel index, `numpy`, `timesfm[torch]`. Do **not** guess versions; if N90.0 pin lines are still placeholders, stop and fill them from PyPI before writing requirements. (2) Dockerfile LIVE false; install CPU torch (no CUDA extra). (3) `run_timesfm_forecast` uses **only** `timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")` + `compile(ForecastConfig)`. **Remove/disable the `timesfm3.mlx` import path** (delete the TimesFM3Forecaster try/except); this image is Linux CPU. (4) Return JSON lists for point + quantiles. Process singleton. Timeout env `TIMESFM_INFER_TIMEOUT_SEC` — unset = fail-open, never block unbounded (numeric value OPERATOR DECISION). (5) Weights: first process load into `HF_HOME` volume; do not COPY weights in git/Docker layers. (6) Tips remain research_tip; execution_authorized false. No process_after_gate_b.
Arquivos: src/timesfm_context.py, requirements.txt, Dockerfile, tests/test_timesfm_context.py.
reuse_targets:
  - component: src/timesfm_context.py
    reuse_as: extend
    convergence_check: rg "TimesFM_2p5_200M_torch|point_forecast|quantile_forecast" src/timesfm_context.py
  - component: timesfm3.mlx path
    reuse_as: forbid
    note: FORBIDDEN — torch 2.5 only; remove TimesFM3Forecaster / timesfm3.mlx
    convergence_check: rg "timesfm3.mlx|TimesFM3Forecaster" src/timesfm_context.py; test $? -ne 0
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-hf-token-in-src
        target: src/timesfm_context.py
        check: python3 -c "from pathlib import Path; t=Path('src/timesfm_context.py').read_text(); assert 'HF_TOKEN' not in t; assert 'timesfm3.mlx' not in t"
        pass_condition: exit 0
  - class: deploy-wiring
    guardrails:
      - id: no-third-app
        target: Dockerfile
        check: rg "LIVE_TRADING_ENABLED=false" Dockerfile && test ! -f docker-compose.timesfm.yml
        pass_condition: exit 0
Cenários de teste:
  1. Fake runner with values → OK + arrays.
  2. Enabled off → UNAVAILABLE, no fake numbers.
  3. Timeout/exception → UNAVAILABLE, no raise.
  4. rg process_after_gate_b src/timesfm_context.py non-zero.
  5. rg timesfm3.mlx src/timesfm_context.py non-zero (path removed).
  6. requirements/Dockerfile contain the exact N90.0 pin strings (not unpinned latest).

---

### Task N90.2 — Reusar as velas já existentes como série do modelo

**Entrega:** Previsão nasce de velas já buscadas, não de quantidade do diário.  
**Como conferir:** Fixture de velas vira fechamentos; FOREX ou feed falho → série indisponível, sem preço inventado.  
**Por quê:** Qty/score não é mercado.

**Detalhe técnico**

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: `src/timesfm_series.py` calls `v4_equity_feed.fetch_public_candles` and `v4_crypto_feed.fetch_public_candles`. Completed closes only. FOREX/unknown/error → empty + reason. Replace TimesFM use of `_cheap_context_series` / `_series_from_journal` qty/score. Unittest with fixture opener, no live HTTP. Do not call original.get_chart here (vendor empty on this front).
Arquivos: src/timesfm_series.py, src/evolution_engine.py, src/panel_ops_data.py, tests/test_timesfm_series.py.
reuse_targets:
  - component: src/v4_equity_feed.py
    reuse_as: call
    convergence_check: rg "fetch_public_candles" src/timesfm_series.py
  - component: src/v4_crypto_feed.py
    reuse_as: call
    convergence_check: rg "v4_crypto_feed" src/timesfm_series.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-broker-in-series
        target: src/timesfm_series.py
        check: rg "ALPACA_|OANDA|sk_live" src/timesfm_series.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: US fixture ≥4 closes; BTCBRL fixture; FOREX empty; TimesFM context not fill_qty.

---

### Task N90.3 — Anotar cada ordem nova no trabalhador da fila, sem recusa

**Entrega:** Toda ordem que o trabalhador processa ganha selo concorda/discorda/neutro; os portões decidem iguais aos de hoje.  
**Como conferir:** Testes on/off/erro/timeout: mesma decisão; modelo falho → caminho atual.  
**Por quê:** Operador travou: anotação em toda ordem nova, **nunca recusa**.

**Detalhe técnico**

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: persist advisory agreement on every new processed order; never a new reject_code.
Objetivo: `timesfm_annotate.py` → agree|disagree|neutral from sign(forecast_end − last_close) vs side; quantiles straddling → neutral; **no percent cutoff**. Call from `tradingview_worker.process_one` with timeout; on skip still `process_after_gate_b` as today. Do not edit gate_b_strategy_reject / gate_b_loss_reject / Gate A codes. Table `timesfm_annotations`. timesfm*.py must not import process_after_gate_b. Influence flag ignored for rejects (annotate only). LIVE false.
Arquivos: src/timesfm_annotate.py, src/tradingview_worker.py, migrations/004_timesfm_annotations_up.sql, migrations/004_timesfm_annotations_down.sql, docs/db-schema.dbml, docs/DATABASE.md, tests/test_timesfm_annotate.py (+ worker tests).
reuse_targets:
  - component: src/tradingview_worker.py
    reuse_as: extend
    convergence_check: rg "timesfm_annotate|process_after_gate_b" src/tradingview_worker.py
  - component: src/strategy_catalog.py
    reuse_as: call
    convergence_check: rg "timesfm" src/strategy_catalog.py src/ledger_loss_anchor.py src/gate_a_signal.py; test $? -ne 0
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-dsn-migration
        target: migrations/004_timesfm_annotations_up.sql
        check: rg "password|sk_live" migrations/004_timesfm_annotations_up.sql; test $? -ne 0
        pass_condition: no secrets
Cenários de teste: buy+up → agree, Gate B unchanged; timeout still calls process_after_gate_b; ImportError path identical; straddle → neutral not reject; timesfm*.py have no process_after_gate_b.

---

### Task N90.4 — Mostrar selo, candidatos TimesFM e o relatório do dia

**Entrega:** Sinais lista o provedor TimesFM; Ordens mostram o selo; Análise Google mostra previsão real quando OK; o relatório do dia cruza concordância com fill/PnL.  
**Como conferir:** Abrir Sinais e ver candidatos `source=timesfm`; interruptor desligado continua mostrando sugestão, sem ordem.  
**Por quê:** Sem o provedor visível a varredura não existe para você.

**Detalhe técnico**

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: panel surfaces for annotations + TimesFM provider candidates.
Objetivo: Join annotations onto signal/order rows. Análise Google: direction, horizon, quantile spread when OK; UNAVAILABLE still no fake series. Sinais: candidates from scan snapshot as a provider like others (`origin`/`provider` timesfm). Daily `review()`: agree/disagree/neutral vs fills/non-fills; PnL only confirmed fills. GET must not compile the model when snapshot/rows exist. Update OPERATOR-PANEL-MAP. Panel does not POST orders. Update N43 tests: UNAVAILABLE strict; OK may show labeled values.
Arquivos: src/panel_ops_data.py, src/panel_ops_html.py, src/evolution_engine.py, src/v4_web_dashboard.py, docs/OPERATOR-PANEL-MAP.md, tests/test_panel_ops.py, tests/test_evolution_engine.py.
reuse_targets:
  - component: src/panel_ops_data.py load_panel_timesfm
    reuse_as: extend
    convergence_check: rg "timesfm|agreement|provider" src/panel_ops_data.py src/panel_ops_html.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-secrets-html
        target: src/panel_ops_html.py
        check: rg "HF_TOKEN|sk_live" src/panel_ops_html.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: annotation on order row; TimesFM provider list; UNAVAILABLE no forecast_values; review orders_sent=0; GET has no process_after_gate_b.

---

### Task N90.5 — Expor os dois interruptores e os campos de critério, todos desligados/vazios

**Entrega:** No painel: interruptor de influência (desligado, só anota, nunca recusa) e interruptor «usar TimesFM como fonte de sinal» (desligado). Campos de critério de entrada existem **vazios**, sem número nosso.  
**Como conferir:** Padrão dos dois = desligado; critérios vazios; PATCH não cria ordem; ligar influência **não** muda quantidade nesta sprint.  
**Por quê:** Gatilho só no painel; sem os seus números ninguém enfileira.

**Detalhe técnico**

**Estado desejado** (ledger `control_flags`, PATCH sessão, `trigger_changes`):
- `timesfm_order_influence_on` boolean **NOT NULL DEFAULT false** — locked annotate-only this sprint (ignore for sizing/reject even if true).
- `timesfm_signal_source_on` boolean **NOT NULL DEFAULT false**.
- Nullable placeholders (no coded trading default): `timesfm_entry_min_expected_move`, `timesfm_entry_quantile_spread`, `timesfm_entry_horizon` — NULL/empty = criteria unset.
- Optional nullable `timesfm_scan_max_symbols` — NULL = OPERATOR DECISION unset (scan must still fail-open, not invent a cap).

Do **not** add env vars that arm, size, or queue orders. `TIMESFM_ENABLED` is model availability only.

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: two ledger toggles default OFF + nullable entry-criteria columns; panel PATCH; no invented numbers.
Objetivo: Same migrate wave as 004 or 005 ALTER. Add keys to TRIGGER_PATCH_FIELDS / TIGHT_DEFAULTS (bools False; numerics None/absent not a threshold). Central copy: influência = anota e nunca recusa; fonte de sinal = fila só se ligado E critérios seus E stop/qty original. Bearer cannot PATCH. Write does not insert paper_orders. N90.7 reads these flags; N90.3 never rejects on influence.
Arquivos: migrations (control_flags), src/risk_control_flags.py, src/v4_web_dashboard.py, src/supervised_adjustment.py, src/panel_ops_html.py (Central), tests/test_panel_triggers.py.
reuse_targets:
  - component: src/v4_web_dashboard.py TRIGGER_PATCH_FIELDS
    reuse_as: extend
    convergence_check: rg "timesfm_signal_source_on|timesfm_order_influence_on" src/v4_web_dashboard.py src/risk_control_flags.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: influence-not-live
        target: src/v4_web_dashboard.py
        check: rg "LIVE_TRADING_FIELD_FORBIDDEN" src/v4_web_dashboard.py
        pass_condition: live reject remains
Cenários de teste: defaults false/NULL; PATCH influence true → qty unchanged; PATCH source true with NULL criteria → still no queue (N90.7); PATCH does not insert paper_orders; demo/kill unchanged.

---

### Task N90.6 — Rodar a varredura TimesFM no mesmo supervisor do painel

**Entrega:** Um job `timesfm-scan` no mesmo `v4-ops` percorre o universo, gera candidatos (símbolo, lado, horizonte, ponto+quantis, preço de referência) rotulados `source=timesfm`, ou grava indisponível sem número falso.  
**Como conferir:** Rodar o subcomando uma vez em teste: snapshot de candidatos ou UNAVAILABLE; FOREX do universo pulado com motivo; **nenhum** arquivo na fila nesta tarefa.  
**Por quê:** Sem varredura não existe provedor; ela não pode ser um terceiro serviço.

**Detalhe técnico**

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: `timesfm-scan` subcommand + v4-ops supervisor, reuse universe + bars.
Objetivo: (1) `src/timesfm_scan.py` reads `config/universe.json`. For each symbol until operator cap (if unset, do not invent — process all universe rows but skip FOREX/unsupported with reason; document CPU risk). (2) Bars via timesfm_series; forecast via timesfm_context; candidate: symbol, side (sign of forecast vs last close), horizon, point+quantile, reference_price=last close, source=timesfm, strategy_key=signal_copy (display only; do not enqueue here). Idempotency key `timesfm|{symbol}|{utc_date}|{horizon}`. (3) Model missing/error: status UNAVAILABLE, no fake numbers, exit 0. (4) `scripts/run.sh` case `timesfm-scan`. (5) `v4_ops_main.sh` supervisor like c2-active-feed; interval env `TIMESFM_SCAN_INTERVAL_SEC` (ops cadence, not a trade threshold). Autostart env `TIMESFM_SCAN_AUTOSTART` default true is OK because this task does not write the TV queue. (6) Persist snapshot JSON under reports (e.g. intelligence/timesfm-scan-latest.json). (7) Never import process_after_gate_b; never call enqueue_pending in this task. LIVE false.
Arquivos: src/timesfm_scan.py, scripts/run.sh, scripts/v4_ops_main.sh, tests/test_timesfm_scan.py, tests/test_v4_ops_layout.py.
reuse_targets:
  - component: config/universe.json
    reuse_as: call
    convergence_check: rg "universe.json" src/timesfm_scan.py
  - component: scripts/v4_ops_main.sh
    reuse_as: copy_pattern
    convergence_check: rg "timesfm-scan" scripts/run.sh scripts/v4_ops_main.sh
  - component: src/c2_demo_ingest.py enqueue_pending
    reuse_as: forbid
    note: FORBIDDEN in N90.6 — scan must not write the TV queue; enqueue is N90.7 only
    convergence_check: rg "enqueue_pending" src/timesfm_scan.py; test $? -ne 0
guardrail_contract:
  - class: deploy-wiring
    guardrails:
      - id: run-sh-subcommand
        target: scripts/run.sh
        check: rg "timesfm-scan" scripts/run.sh scripts/v4_ops_main.sh
        pass_condition: both files list the job
  - class: caller-level
    convergence_check: python3 -m unittest tests.test_timesfm_scan tests.test_v4_ops_layout -q
  - class: secrets
    guardrails:
      - id: scan-no-secrets
        target: src/timesfm_scan.py
        check: rg "HF_TOKEN|sk_live|ALPACA_" src/timesfm_scan.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: universe fixture → candidates source=timesfm, no pending dir writes; UNAVAILABLE on missing model, no forecast_values; FOREX skipped; run.sh lists timesfm-scan; rg process_after_gate_b src/timesfm_scan.py non-zero.

---

### Task N90.7 — Enfileirar candidatos só pelo caminho já existente, com trava do interruptor

**Entrega:** Candidato vira arquivo na fila TV **somente** com interruptor de fonte ligado, critérios seus preenchidos, e stop/preço/qty do skill original; senão permanece sugestão.  
**Como conferir:** Toggle off → zero writes na fila; original sem stop/qty → sugestão; toggle on + critérios + sizing → um JSON pendente no mesmo diretório que o Collective2 já usa, depois o trabalhador de sempre.  
**Por quê:** Operador exigiu o mesmo caminho (fila TV / portões / demo / freio) e zero atalho para o gateway paper.

**Detalhe técnico**

Queue write allowed only if **all** of:
1. `timesfm_signal_source_on` is true
2. Operator entry criteria all set (min expected move, quantile spread, horizon) — compare as placeholders only; **do not invent values**
3. `original.budget.size_trade` / `bracket_order` (and stop from `exit`/`risk` as those modules already do) produce stop + entry/price + qty
4. `demo_operation_on` / kill switch still enforced by existing worker/ingest — scan enqueue should also refuse to write if kill is on (fail-open to suggestion, not a new Gate B code)
5. Idempotency: skip if pending stem or same key already queued that utc day/horizon

If any fail: stay on Sinais as suggestion; **zero** queue writes.

Payload: same ticket shape C2 uses (`signal_copy` + HMAC via `signal_copy.sign`) with `provider`/`source=timesfm`, `strategy_key=signal_copy`. Reuse `enqueue_pending`. Do **not** add `timesfm` to `KNOWN_STRATEGY_KEYS`.

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: gate scan candidates onto TV pending only through existing enqueue + original sizing.
Objetivo: Function in timesfm_scan or thin timesfm_enqueue.py called after snapshot. Reuse `c2_demo_ingest.enqueue_pending`. Sizing: `load_original().budget.size_trade` + `bracket_order`; stop from original exit/risk — if any required field missing, do not queue. Toggle off ⇒ zero writes (unittest). timesfm*.py still must not import process_after_gate_b (worker remains the only caller). Do not change Gate A/B modules. LIVE false.
Arquivos: src/timesfm_scan.py (or src/timesfm_enqueue.py), src/c2_demo_ingest.py (call only), tests/test_timesfm_enqueue.py.
reuse_targets:
  - component: src/c2_demo_ingest.py enqueue_pending
    reuse_as: call
    convergence_check: rg "enqueue_pending" src/timesfm_scan.py src/timesfm_enqueue.py
  - component: src/original.py
    reuse_as: call
    convergence_check: rg "load_original|size_trade|bracket_order" src/timesfm_scan.py src/timesfm_enqueue.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: enqueue-no-gateway
        target: src/timesfm_scan.py
        check: rg "process_after_gate_b" src/timesfm_context.py src/timesfm_annotate.py src/timesfm_series.py src/timesfm_scan.py src/timesfm_enqueue.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste:
  1. timesfm_signal_source_on false → 0 pending files even with forecasts.
  2. toggle true + NULL criteria → 0 pending, candidates still in snapshot.
  3. toggle true + criteria set + original sizing stub → one pending JSON source=timesfm, strategy_key=signal_copy.
  4. original cannot size → 0 pending, suggestion remains.
  5. duplicate same symbol/day/horizon → no second file.
  6. Gate A/B unit tests unchanged (no edits to reject maps).

---

### Task N90.8 — Fechar testes de regressão e o checklist de um único rebuild

**Entrega:** Bateria unittest nomeada + checklist EasyPanel só com nomes.  
**Como conferir:** Rodar o comando único abaixo; abrir o checklist sem valor de segredo.  
**Por quê:** Um pacote não pode subir com recusa nova ou fila ligada por padrão.

**Detalhe técnico**

P. pytest unavailable on this front — unittest only. Tests that call `src/original.py` without mocks need vendor checkout or `_vendor_ready()` skip (same as N90.0).

**executor_prompt**:
### Quality Brief (Sprint N90)
{paste Technical Brief}

Melhoria: regression battery + one-rebuild checklist (env names only).
Objetivo: Run the explicit module list. Assert Gate A/B identical on/off; toggle off ⇒ 0 queue writes; UNAVAILABLE scan has no fake numbers; forecast values on OK runner; `rg process_after_gate_b` on `src/timesfm*.py` non-zero; `rg timesfm3.mlx` src/timesfm_context.py non-zero; LIVE false in Dockerfile/run.sh. Document EasyPanel names in `docs/HOMOLOGATION.md`. Do not print secrets.

Command (copy exactly):

```text
python3 -m unittest \
  tests.test_timesfm_context \
  tests.test_timesfm_series \
  tests.test_timesfm_annotate \
  tests.test_timesfm_scan \
  tests.test_timesfm_enqueue \
  tests.test_v4_ops_layout \
  tests.test_panel_ops \
  tests.test_evolution_engine \
  tests.test_panel_triggers \
  tests.test_strategy_catalog \
  tests.test_ledger_loss_anchor \
  tests.test_n31_g_ajuste_guardrails \
  tests.test_image_pin \
  tests.test_vendor_verify \
  tests.test_feature7_anchor_ceilings
```

If `tests.test_timesfm_enqueue` lives only after N90.7, it is still required at closeout. If `tests.test_vendor_verify` is missing on the front, run `python3 src/vendor_verify.py` and record skip of that module — do not invent the test file in product code outside N90.0 docs.
Arquivos: tests listed above, docs/HOMOLOGATION.md, docs/TEST-EVIDENCE.md (only what actually ran).

---

## Decisões do operador

| nº | Decisão | Estado | Efeito nesta sprint |
|----|---------|--------|---------------------|
| 1 | Papel da influência | **Travado: só anotar.** `timesfm_order_influence_on` default **OFF**. Nunca recusa. Sem tamanho/prioridade. | Interruptor existe; ligar não muda qty nem Gate B |
| 2 | Checkpoint | **Travado:** `google/timesfm-2.5-200m-pytorch` | 3.0 fora |
| 3 | Pesos | **Travado:** primeira subida + volume HF | Não no git; não no `docker build` |
| 4 | Fonte de sinal | **Travado como escopo:** job `timesfm-scan`; paper só com `timesfm_signal_source_on` (default **OFF**) pelo caminho TV já existente | Toggle off ⇒ zero fila |
| 5 | Critérios de entrada (movimento mínimo esperado, spread de quantil, horizonte) | **Você preenche depois.** Campos vazios/NULL. **Não inventar.** | Sem valor ⇒ sugestão só, nunca fila |
| 6 | Teto de símbolos por varredura | **Você decide.** Campo/env de cadência não substitui esse teto. | Sem valor ⇒ não inventar cap; risco de CPU documentado |
| 7 | Horizonte do adaptador `TIMESFM_HORIZON` | Permanece o default já existente (8) até você mudar a var | Distinto do horizonte de **entrada** (decisão 5) |
| 8 | Timeout de inferência `TIMESFM_INFER_TIMEOUT_SEC` | Engenharia fail-open; valor numérico seu | Ausente ⇒ não espera sem limite |
| 9 | Ligar o modelo | Você seta `TIMESFM_ENABLED` + `TIMESFM_CHECKPOINT` no EasyPanel | Sem vars ⇒ UNAVAILABLE, laço inalterado |
| 10 | Rebuild | **Um** rebuild dos dois serviços já existentes | Sem rebuild o pacote não entra |

---

## Riscos

| Risco | Mitigação |
|-------|-----------|
| Imagem/RAM (torch CPU + 200M) | Extra CPU; cache de processo; um serviço; homologar RSS **você** |
| Primeira subida lenta (download HF + compile) | Fail-open no worker e no scan; volume HF persistente |
| **Overtrading** se a fonte ligar com universo inteiro | Default `timesfm_signal_source_on=false`; critérios vazios = nunca fila; teto de símbolos = decisão 6 |
| **Duplicata** com sinal TV/C2 no mesmo símbolo | Idempotência `timesfm\|symbol\|day\|horizon`; `source=timesfm` distinto; **não** silenciar outros provedores |
| **CPU** da varredura no universo | Supervisor com intervalo ops; cap de símbolos é decisão sua; FOREX skip; fail-open se timeout |
| Yahoo/Binance/FOREX | Série indisponível; candidato não inventado; ordem de outros provedores segue |
| Original sem stop/qty | Sugestão só; C2 já exige os três campos no ticket |
| Chave de catálogo nova | Proibida nesta sprint (mudaria Gate B); reusar `signal_copy` + source timesfm |
| N31.2 «não colocar timesfm na imagem» | Suplantado em 2026-12-07 |

---

## Checklist de deploy (um rebuild — nomes só)

Serviços: `trading-lab` e `trading-lab-webhook` (mesma imagem). **Não** criar app.

| Nome | Função |
|------|--------|
| `TIMESFM_ENABLED` | Liga o adaptador/inferência |
| `TIMESFM_CHECKPOINT` | `google/timesfm-2.5-200m-pytorch` |
| `TIMESFM_HORIZON` | horizonte do adaptador (opcional) |
| `TIMESFM_INFER_TIMEOUT_SEC` | teto de inferência fail-open (opcional) |
| `TIMESFM_SCAN_INTERVAL_SEC` | cadência do supervisor (ops, não limiar de trade) |
| `TIMESFM_SCAN_AUTOSTART` | liga o loop no v4-ops (scan ≠ fila) |
| `HF_HOME` | cache persistente dos pesos |
| `LIVE_TRADING_ENABLED` | permanece `false` |
| `LEDGER_DATABASE_URL` | migrate 004 |
| `SIGNAL_COPY_SECRET` | já existe — HMAC dos tickets (não imprimir valor) |

**Não** criar env que dimensione ou arme ordem. Interruptores e critérios = ledger/painel:

- `timesfm_order_influence_on` default false (anota só)
- `timesfm_signal_source_on` default false (fila)
- critérios de entrada nullable (decisão 5)
- teto de símbolos nullable (decisão 6)

Pós-rebuild (você): migrate apply; Análise Google; Sinais com provedor TimesFM; confirmar **zero** pendente com fonte desligada; um passeio com fonte ligada **só depois** de preencher critérios. HTTP 200 / fila / `PAPER_GATEWAY_QUEUE_ONLY` **não** é fill.

---

## Contratos afetados

- Ledger: `timesfm_annotations`; `control_flags.timesfm_order_influence_on` default false; `control_flags.timesfm_signal_source_on` default false; colunas nullable de critério.
- Painel: Sinais/Ordens/Análise Google; PATCH `/api/triggers` com os dois booleanos e campos de critério (sessão, não bearer).
- CLI: `run.sh timesfm-scan`; supervisor em `v4_ops_main.sh`.
- Sem chave nova no catálogo; sem contrato cross-repo.
- `bom_ref`: BOM-2, BOM-3.

## Assumido

- ID N90 livre (sessão N89). Pai confirma ao inserir ROADMAP.
- ISSUES preview não gravado neste arquivo.
- Verificador: `auditor_subagent_id: N90.plan-verifier`, evidência `docs/.briefs/N90.plan-verifier.md` (7 findings, PASS_WITH_FIXES aplicados neste briefing).
- Decisões 1–4 e 10 **não** são hipóteses — operador confirmou. 5, 6 e 8 continuam vazias até você preencher.
- Versões torch/numpy/timesfm **não** estão neste plano — N90.0 grava a partir do PyPI (`pin at N90.0 from PyPI`).

## Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `AGENTS.md` | Git First; NO_TRADE |
| `ENGINEERING_RULES.md` | REUSE FIRST; `src/original.py` |
| `.cursor/rules/10-general.mdc` | sem terceiro EasyPanel; LIVE false |
| `.cursor/rules/20-backend-python.mdc` | só paper-gateway fala com corretora |
| `.cursor/rules/30-triggers.mdc` | gatilho só no painel; sem env que dimensione ordem |
| `.cursor/rules/40-markets.mdc` | fill = evidência da conta demo |
| `docs/.briefs/N31-GIT-FIRST-REUSE.md` | PyPI timesfm; checkpoint 2.5 |
| `docs/.briefs/N43-GIT-FIRST-REUSE.md` | GET sem compile pesado |
| `docs/VENDOR-PIN.md` | SHA `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `tests/test_image_pin.py` | `test_dockerfile_pin_matches_vendor_pin_doc` |
| `src/vendor_verify.py` | `load_original()`; exige checkout do pino |
| `tests/test_feature7_anchor_ceilings.py` | `_vendor_ready()` skip se vendor ausente |
| `config/universe.json` | AAPL, MSFT, BBAS3, BBDC4, ITUB4, BTCBRL, ETHBRL, EURUSD |
| `src/c2_demo_ingest.py` | `enqueue_pending`, stop+preço+qty |
| `src/original.py` | `size_trade`, `bracket_order`, `check` |
| `src/tradingview_worker.py` | `process_one` → `process_after_gate_b` |
| `src/strategy_catalog.py` | `KNOWN_STRATEGY_KEYS` (sem timesfm) |
| `scripts/run.sh` | subcomandos; LIVE false |
| `scripts/v4_ops_main.sh` | supervisores c2-active-feed / tv-worker |
| `src/timesfm_context.py` | bug shape-only; **remover** `timesfm3.mlx` |
| `migrations/002_triggers_up.sql` | padrão ALTER `control_flags` |

## Gate da sprint

Comando N90.8 (unittest explícito) verde: portões A/B iguais; toggle fonte off ⇒ 0 writes na fila; UNAVAILABLE sem número falso; valores de previsão no caminho OK; `process_after_gate_b` e `timesfm3.mlx` ausentes em `src/timesfm*.py`; original sizing reusado; pins N90.0 no requirements; LIVE false; um rebuild. Sem fill inventado.

## Próximo passo (pai)

1. Correções PASS_WITH_FIXES aplicadas neste arquivo.  
2. PASS → bloco `## Sprint N90` no ROADMAP e `/pmo sprint`.  
3. `plan_only` até o pai iniciar EXECUTE. `sprint_atual` continua N89.
