# Homologação paper (operador) — sem live

> Sprint D5. `LIVE_TRADING_ENABLED=false` permanece obrigatório.

## Checklist (ordem sugerida)

1. **CI verde** em `main` (pytest + Postgres efêmero + `docker-smoke.yml`: psycopg import, vendor `entry.py`, `LIVE_TRADING_ENABLED=false`). Local: `docker build -t trading-lab:ci . && bash scripts/ci-docker-smoke.sh`. Pin drift: `tests/test_image_pin.py`. Evidência em `docs/TEST-EVIDENCE.md`.
2. **Postgres:** `scripts/run.sh ledger-migrate apply` no serviço com `LEDGER_DATABASE_URL`. O apply semeia **7** linhas em `strategy_states` (insert-if-missing; re-apply seguro). Verificar:
   ```sql
   SELECT strategy_key, phase FROM strategy_states ORDER BY strategy_key;
   ```
   Esperado: `news_first`, `momentum`, `ta_barato`, `prodigy_15d` → `research`; `signal_copy` → `paper_limited`; `orb`, `mean_reversion` → `shadow`.
3. **Gate A:** webhook com `TV_WEBHOOK_TOKEN` (header `X-Webhook-Token` ou legacy `/webhook/{token}`); confirmar linhas em `signal_events`.
4. **Gate B:** worker com Alpaca paper read-only; rejeição grava `risk_decisions`; aceite grava `paper_orders` (`queued_intent`).
5. **Reconcile read-only:** `PAPER_RECONCILE_LEDGER_APPLY=true` + credenciais paper; `scripts/run.sh v4-alpaca-reconcile --output /app/reports/paper/reconcile.json`. Ver `ledger_apply` no JSON — **não** implica `broker_reconciled=true`.
6. **Dashboard:** bind `127.0.0.1` ou remoto só com `DASHBOARD_ALLOW_REMOTE=true` + `DASHBOARD_BEARER_TOKEN` (≥32). `/api/status` expõe `kill_switch_on` e `shadow_vs_paper`.
7. **Kill switch:** testar `TRADING_LAB_KILL_SWITCH=true` ou linha em `control_flags`; confirmar bloqueio no worker (sem ordem).
8. **EasyPanel comparativo (manual):** anotar SHA da imagem em execução vs `git rev-parse HEAD` deste repo; **não** substituir serviços sem release supervisionada (`docs/INFRASTRUCTURE.md`).

**Evidência colada pelo operador (Sprint N9):** preencher a tabela em [`docs/TEST-EVIDENCE.md` § Homologação D5 itens 3–7](TEST-EVIDENCE.md) — só contagens redigidas, sem tokens nem chaves.

---

## Runbook detalhado — itens 3–7 (EasyPanel)

Pré-requisitos nos dois apps: `LIVE_TRADING_ENABLED=false`, `LEDGER_DATABASE_URL` no serviço webhook/worker, migrate apply feito (item 2). Comandos abaixo assumem shell no container (`/app/scripts/run.sh …`).

### 3. Gate A — webhook → `signal_events`

| Passo | Ação |
|-------|------|
| Subir | No app **`trading-lab-webhook`**: comando `tv-webhook` (via `run.sh`). Variável **`TV_WEBHOOK_TOKEN`** já configurada no painel (não colar no repo). |
| Enviar sinal | `POST` HTTPS para o domínio do webhook. Caminho: **`/webhooks/tradingview`** com header **`X-Webhook-Token: <TV_WEBHOOK_TOKEN>`**, ou legacy **`POST /webhook/<TV_WEBHOOK_TOKEN>`**. Corpo JSON mínimo válido (ver `tests/test_tradingview_webhook_http.py`: ticker, side, etc.). |
| Não conta como homologado | HTTP **202** / corpo **`QUEUED`** / ausência de linha em Postgres — resposta HTTP sozinha não prova persistência. |
| Verificar | No Postgres do ledger: `SELECT id, status, created_at FROM signal_events ORDER BY created_at DESC LIMIT 5;` — esperar **≥1 linha** após POST válido. Anotar na folha de evidência: contagem de linhas e `status` (redigido). |

### 4. Gate B — worker → `risk_decisions` + `paper_orders`

| Passo | Ação |
|-------|------|
| Subir | Mesmo container (ou processo dedicado) com **`/app/scripts/run.sh tv-worker`**, credenciais Alpaca **paper** read-only, `LEDGER_DATABASE_URL` setado. |
| Fluxo | Worker consome fila interna pós–Gate A; liga `signal_events` pelo **nome do arquivo** na fila (stem = chave Gate A). **Rejeição** grava **`risk_decisions`**; **aceite** grava **`paper_orders`** com **`status = queued_intent`**. |
| Não conta como homologado | **`PAPER_GATEWAY_QUEUE_ONLY`**, fila sem linha no ledger, **`orders_sent = 0`** no JSON do worker — intenção na fila **não** é fill Alpaca. |
| Verificar rejeição (opcional) | Forçar sinal fora de sessão ou estratégia não-paper (ex. `orb` em shadow): `SELECT decision, reason FROM risk_decisions ORDER BY created_at DESC LIMIT 3;` |
| Verificar aceite (opcional) | Sinal `signal_copy` em fase paper com gates OK: `SELECT status, symbol FROM paper_orders ORDER BY created_at DESC LIMIT 3;` — esperar **`queued_intent`**. |
| Smoke pós-deploy (N10) | **`sent_at_utc` deve estar dentro de `ttl_seconds` do relógio real** quando o worker roda (`signal_copy.validate`). Fim de semana: POST HTTP → `OUTSIDE_SESSION`; `ingest(..., now=)` em **dia útil NY** enfileira, mas worker ainda rejeita se `sent_at` estiver no passado → **`EXPIRED_OR_FUTURE_SIGNAL`**. Evidência **4b** válida com: (a) pregão + `sent_at=now` + worker, ou (b) `python3 -m unittest tests.test_paper_gateway_queue.GateBLedgerIntegrationTest.test_persist_uses_queue_stem_when_signal_id_hashed` no container com `LEDGER_DATABASE_URL`. |
| Evidência | Contagens redigidas na folha N9 (itens 4a rejeição / 4b aceite — pode ser “n/a” se só um caminho testado). |

### 5. Reconcile read-only — `ledger_apply`

| Passo | Ação |
|-------|------|
| Env | **`PAPER_RECONCILE_LEDGER_APPLY=true`**, credenciais Alpaca paper no container, migrate já aplicado. |
| Comando | `/app/scripts/run.sh v4-alpaca-reconcile --output /app/reports/paper/reconcile.json` |
| Verificar JSON | Campo **`ledger_apply`** presente (objeto/lista conforme implementação). **`broker_reconciled`** deve permanecer **`false`** — reconcile read-only **não** fecha homologação de fill. |
| Evidência | Anotar na folha: “`ledger_apply` presente: sim/não”; **`broker_reconciled`**: false. |

### 6. Dashboard — auth e `/api/status`

| Passo | Ação |
|-------|------|
| Subir | `/app/scripts/run.sh v4-dashboard` — bind **`127.0.0.1`** no container, ou remoto só com **`DASHBOARD_ALLOW_REMOTE=true`** e **`DASHBOARD_BEARER_TOKEN`** (≥32 caracteres; valor só no EasyPanel). |
| Verificar | `GET /api/status` com header **`Authorization: Bearer <token>`** (quando exigido). JSON deve expor **`kill_switch_on`** e **`shadow_vs_paper`**. |
| Evidência | Anotar: auth exigida sim/não; campos presentes sim/não (sem colar bearer). |

### 7. Kill switch — bloqueio no worker

| Passo | Ação |
|-------|------|
| Ligar | **`TRADING_LAB_KILL_SWITCH=true`** no env do **worker** **ou** SQL append-only em **`control_flags`** (`kill_switch_on = true`) — ver `docs/INFRASTRUCTURE.md` § Kill switch. |
| Testar | Enviar sinal que passaria Gate B com switch desligado; com switch **ligado**, worker **não** deve criar nova **`queued_intent`** / **`orders_sent`** permanece 0. |
| Desligar | `TRADING_LAB_KILL_SWITCH=false` ou nova linha `control_flags` com `kill_switch_on = false`. |
| Evidência | Anotar: bloqueio observado sim/não; sem ordem enviada. |

---

## Passo operador opcional — Feature 5 (fora do gate N9)

Fill real na Alpaca Paper (aceite, fill parcial/cheio, P&L reconciliado) **não** faz parte do gate desta sprint. Permanece critério aberto em `docs/REQUIREMENTS.md` (Feature 5). Se o operador quiser tentar depois da N9: usar credenciais paper no ambiente controlado, trilha documentada em Feature 5, e **nunca** tratar `queued_intent` ou HTTP 200 como fill comprovado.

---

## Feature 5 — demo paper `signal_copy` (Sprint N12, gate ISS-005)

> **`queued_intent` / `PAPER_GATEWAY_QUEUE_ONLY` ≠ fill.** Este runbook fecha o critério aberto de Feature 5 só com evidência operador redigida em `docs/TEST-EVIDENCE.md` (N12.4). `LIVE_TRADING_ENABLED=false` obrigatório.

### Pré-requisitos

- Itens N9.3–N9.7 já ok (gates, reconcile read-only, kill switch).
- `strategy_states`: `signal_copy` em fase que permite paper (`paper_limited` após seed N8).
- Credenciais **Alpaca Paper** só no EasyPanel (nunca no Git).
- Snapshot de risco consolidado: arquivo JSON apontado por **`V4_RISK_SNAPSHOT_FILE`** (ver `signal_paper_runner.risk_check` — stale >120s bloqueia).
- **Atualizar snapshot (ops, leitura paper):** `scripts/run.sh risk-snapshot-refresh --output /app/data/risk-snapshot.json` — GETs Alpaca paper + `at_utc` fresco; opcional no worker com `RISK_SNAPSHOT_AUTO_REFRESH=true` (default `false`).

### Caminho A — one-shot (`signal-paper`)

| Passo | Ação |
|-------|------|
| 1 | Montar JSON de sinal assinado (`signal_copy.validate` / `provider_signature` com `SIGNAL_COPY_SECRET`). |
| 2 | Env **preview** (default): sem `PAPER_SIGNAL_AUTO_ENABLED` → stdout `PREVIEW_ONLY`, `orders_sent=0`. |
| 3 | Env **submit** (operador consciente): `PAPER_SIGNAL_AUTO_ENABLED=true`, `PAPER_EXECUTION_ENABLED=true`, `PAPER_SIGNAL_ACCOUNT_ACK=I_AUTHORIZE_ALPACA_PAPER_ONLY`, `PAPER_DAILY_RISK_CONFIRMED=true`, `V4_RISK_SNAPSHOT_FILE=/app/data/risk-snapshot.json` (path real no container). |
| 4 | Comando | `/app/scripts/run.sh signal-paper --signal /app/data/received-signal.json` |
| 5 | Verificar stdout | `PAPER_SUBMITTED`, `orders_sent=1`, `broker_id` redigido na folha de evidência (não colar segredo). |
| 6 | Corretora | Confirmar ordem/posição na UI Alpaca **paper** (contagem/símbolo redigidos). |
| 7 | Reconcile | `PAPER_RECONCILE_LEDGER_APPLY=true` + `/app/scripts/run.sh v4-alpaca-reconcile --output /app/reports/paper/reconcile-post-fill.json` — anotar `ledger_apply` e que **`broker_reconciled` false** continua válido até política de reconcile completo. **One-shot `signal-paper`:** trilha principal em `/app/reports/paper/signal-orders.jsonl`; `ledger_apply.linked=0` é esperado se não houver linha `paper_orders` Postgres para o símbolo. |

### Caminho B — worker pós–Gate B (opcional)

Mesmas flags de submit no env do **`tv-worker`**. Após Gate B aceitar, `paper_gateway_queue.process_after_gate_b` delega a `signal_paper_runner.run` quando `broker_auto_allowed(env)` é true. Journal do worker deve mostrar `orders_sent=1` no caminho submit — distinto de `QUEUED` / `orders_sent=0`.

### O que não conta como Feature 5 fechada

- Só linha `paper_orders.status = queued_intent`.
- HTTP 202 webhook ou journal `QUEUED` sem submit Alpaca.
- Conta paper existente sem trilha documentada nesta folha.
- **Deploy #10 / imagem nova** sem fill documentado na folha N12.

---

## Homolog por família — Feature 4 (Sprint N13)

> Fases vêm de `strategy_catalog.DEFAULT_PHASE_BY_KEY` (seed insert-if-missing). **Não** promover fase por PnL, HTTP 200 ou fila.

| Família | Fase default | O que homologar (operador) | Ordem paper? |
|---------|--------------|----------------------------|--------------|
| `news_first` | research | Scheduler `--once` / manifesto; Gate A audit (`news_first` report) | **Não** |
| `momentum` | research | Confirmar Gate B recusa paper (`STRATEGY_PHASE_BLOCKED`) com `strategy_key=momentum` | **Não** (blocked upstream) |
| `ta_barato` | research | Idem momentum | **Não** (blocked upstream) |
| `prodigy_15d` | research | Homolog paper: **`docs/HOMOLOGATION-PRODIGY.md`** (N16); rank research-only; fase `paper_limited` só operador | **Sim** após promoção fase + runbook N16 |
| `signal_copy` | paper_limited | N12 § Feature 5 demo; Collective2 permanece reprovado | **Sim** (paper limitado; fill N12.4 pendente) |
| `orb` | shadow | Shadow journal / research; Gate B `STRATEGY_NOT_PAPER` | **Não** (nunca principal) |
| `mean_reversion` | shadow | Idem ORB (shadow) | **Não** |

Evidência redigida: coluna **Status homolog** em `docs/TEST-EVIDENCE.md` § Sprint N13.

---

- HTTP 200 / `PAPER_GATEWAY_QUEUE_ONLY` / fila sem fill real observado.
- Conta paper existente sem trilha ledger + reconcile aplicado.
- ORB ou copy Collective2 como estratégia principal (Feature 4 aberta).

## Critérios parciais cobertos em CI

- Sinal inválido / duplicata / gates A+B: `tests/test_tradingview_webhook*.py`, `tests/test_gate_b_*.py`, `tests/test_paper_gateway_queue.py`.
- Ledger reconcile: `tests/test_ledger_reconcile.py` (com `LEDGER_DATABASE_URL` no job CI).

Fill real na corretora com P&L verificado continua **passo operador** com chaves paper reais.

**Feature 7 — âncoras no envio paper (N32.3, pytest only):** `tests.test_signal_paper_runner.PaperRunnerTests.test_n32_tight_defaults_qty1_aapl_paper_submitted`, `test_n32_lowered_capital_cents_blocks_capital_limit`, `test_n32_lowered_max_risk_per_trade_blocks_trade_risk_limit`, `test_n32_risk_check_tight_cap_not_parallel_10k_usd`, `test_n32_b3_equity_auto_blocked_no_alpaca_post`, `test_n32_forex_auto_blocked_no_alpaca_post` — não substitui homolog B3/FOREX (**ISS-010**).

---

## Backtest research (N74)

| Passo | Esperado |
|-------|----------|
| Menu **Backtest** → **Executar backtest** | HTTP 200 JSON; `orders_sent: 0`; `execution_authorized: false` |
| Status | Pode ser `PARTIAL_OR_BLOCKED` sem feeds — honesto |
| Arquivo | `backtest_runs/last.json` no volume do painel |

## Performance UX (N75)

| Passo | Esperado |
|-------|----------|
| Menu **Performance** | KPIs (equity, fills, fonte) + barras por estratégia + tabela |
| Dados | Somente fills confirmados; rótulo `PERFORMANCE_LABEL_GROSS` visível |
| Live | Sem botão de ordem; `LIVE_TRADING_ENABLED=false` |

## G-MKT Clear simulated + OANDA Practice homolog (N35)

> **`LIVE_TRADING_ENABLED=false` obrigatório.** Valores **somente** no EasyPanel — nunca no Git nem no chat. EasyPanel **#46 no ar** ≠ chaves coladas ≠ fill. Pytest mock / `READY` no relatório de presença **não** fecha N29.5.

### 1 — Colar nomes no EasyPanel

Use a tabela **G-MKT demo paths** em [`EASYPANEL.md`](../EASYPANEL.md) (nomes apenas). Preencha `DEMO_ACCOUNT_PATH_B3_EQUITY=clear_smart_trader_simulated` e `DEMO_ACCOUNT_PATH_FOREX=oanda_fxtrade_practice` mais os seis nomes `CLEAR_SIM_*` / `OANDA_PRACTICE_*`. Não commitar valores.

### 2 — Conferir presença (sem imprimir valores)

No container ou shell com `PYTHONPATH=src` e **o mesmo env** do serviço (variáveis já injetadas pelo painel — **não** colar segredos na linha de comando):

```bash
python3 -c "from demo_account_gate import env_presence_report; print(env_presence_report())"
```

Interpretação:

| Campo | Significado |
|-------|-------------|
| `keys.<NAME>` | `present` / `absent` — **não** mostra o valor |
| `markets.B3_EQUITY` / `FOREX` | `READY` ou `NO_DEMO_ACCOUNT_PATH` (mesmo gate do laço paper N34) |
| `live_trading_enabled_false` | deve ser `true` (live desligado) |

Opcional: no dashboard, linhas de mercado já expõem `block_reason` por mercado (nível agregado).

### 3 — Atestar ordem demo sem colar segredo no chat

| Mercado | Onde confirmar | Evidência aceitável (redigida) |
|---------|----------------|--------------------------------|
| B3 (Clear simulado) | UI/API **simulada** Clear (`CLEAR_SIM_BASE_URL` — host practice/simulated, **não** Alpaca) | Contagem de ordem aberta/fill, `order_id` parcialmente redigido, host confirmado |
| FOREX (OANDA Practice) | UI OANDA **Practice** (`api-fxpractice.oanda.com`, **não** fxtrade live) | Idem — sem token no chat |

Anotar em `docs/TEST-EVIDENCE.md` (contagens, ids redigidos). Não colar `CLEAR_SIM_API_*`, `OANDA_PRACTICE_*` nem corpo de resposta com segredo.

### 4 — O que **não** conta como homologação N29.5

- HTTP 200, fila `QUEUED`, `PAPER_GATEWAY_QUEUE_ONLY`, journal `orders_sent=0`
- Deploy EasyPanel **#46** / imagem nova sem ordem demo observada na corretora certa
- Pytest com HTTP mock (`tests/test_demo_broker_adapters.py`, `test_n34_*`)
- Relatório de presença com todos os nomes `present` e mercados `READY` **sem** ordem demo na Clear/OANDA

### 5 — Fechar N29.5 (operador)

Somente após chat **«creds ok»** **e** evidência redigida de ordem demo (passo 3). Então marcar task N29.5 no ROADMAP — **não** antecipar nesta sprint N35.

---

## Homologar operar US + cripto pelo menu do painel (Sprint N44, ISS-017 onda 4)

> **`LIVE_TRADING_ENABLED=false` obrigatório.** Esta seção é **roteiro operador** — não substitui Feature 5 § demo nem Feature 7 pytest. **`queued_intent` / fila / HTTP 200 / pytest verde / rebuild sozinho ≠ fill.** Brief: `docs/.briefs/N44.brief.md`. Folha de evidência: [`docs/TEST-EVIDENCE.md` § Sprint N44](TEST-EVIDENCE.md). Inventário: `docs/.briefs/N44-GIT-FIRST-REUSE.md`.

### Antes do passeio

1. **Rebuild + republicar** o serviço EasyPanel **`trading-lab`** depois do merge das ondas **N41–N43** (menu Ordens, Histórico, Estratégias, Análise Google). Sem imagem nova no ar, o menu antigo **não** conta como homologação desta onda.
2. Confirmar **`LIVE_TRADING_ENABLED=false`** no container publicado.
3. Entrar com login (`GET /login`). Menu esperado após login: **Central**, **Sinais**, **Estratégias**, **Análise Google**, **Ordens**, **Histórico**, **Prodígio**, **Performance** (ver `docs/DASHBOARD-OPERATIONS.md`).

### Passeio — ação americana (conta Alpaca paper)

| Passo | Onde | O que observar |
|-------|------|----------------|
| 1 | **Sinais** (`/sinais`) | Linha nova, **recusa com motivo**, ou vazio honesto |
| 2 | **Ordens** (`/ordens`) | Linha da ordem paper ainda aberta, ou vazio exato: `Nenhuma ordem aberta no paper.` |
| 3 | Corretora **Alpaca paper** (fora do painel) | Fill, recusa ou ordem ainda aberta — **você** confirma lá; ids **redigidos** na folha de evidência |
| 4 | **Histórico** (`/historico`) | Fill **só** se confirmado; fila **`queued_intent` não entra**. Vazio exato: `Nenhum fill confirmado no histórico.` |
| 5 | **Performance** (`/performance`) | Número **só** de fill confirmado, rotulado como **bruto** (sem taxas completas) |

Referências de código (N41, **não** reescrever nesta sprint): `load_panel_open_orders` / `load_panel_order_history`; strings vazias em `src/panel_ops_html.py`.

### Passeio — cripto (mesma conta paper)

Mesmos **cinco passos** com um ativo de **cripto** no paper loop.

- **Recusa com motivo** em Sinais **vale** como desfecho honesto.
- Fill histórico **só** de ação americana (ex. AAPL 2026-10-29 em `docs/TEST-EVIDENCE.md` § N20) **não** fecha o passeio de cripto.
- Após rebuild, um fill antigo de AAPL pode reaparecer em Histórico se jsonl/ledger ainda estiver no volume — isso prova que a lista **não** está cega, **não** substitui o passeio de cripto.

### O que conta / o que não conta

| Conta | Não conta |
|-------|-----------|
| Fill paper que você viu na corretora **e** no Histórico | Suíte de testes verde (`tests/test_panel_ops.py`, Feature 7 pytest) |
| Recusa com motivo em Sinais | Página no ar, semáforo, fila sozinha, `PAPER_GATEWAY_QUEUE_ONLY` |
| Vazio honesto depois do rebuild, com linha **pendente** na folha N44 | HTTP **200**, fila, “enviado” sem fill |
| | Fill AAPL de 2026-10-29 sozinho como passeio de cripto |
| | Bolsa brasileira (Clear) ou câmbio (OANDA) — **ISS-010** / N29.5 |

### Se Ordens ou Histórico estiverem “cegos”

Se a corretora paper (ou snapshots/jsonl/ledger no volume) mostra a linha **e** **Ordens** / **Histórico** permanecem vazios (com as strings vazias acima) **depois** do rebuild: **parar**. **Não** corrigir código nesta sprint N44. Volte a `/pmo plan` (correção em sprint futura). O agente **não** afirma que o passeio foi feito — só o operador preenche `docs/TEST-EVIDENCE.md` § Sprint N44.

---

## Inbox pérola curada (Sprint N69.5 — desbloqueia N65)

> Merge **#91** · hero cap **10** · raw/descoberta fora da hero. Confirme no ar antes do laço demo **N65**.

| Passo | Ação | Esperado |
|-------|------|----------|
| 1 | `GET /sinais` após **Atualizar critérios** | Seção **Inbox pérola** com **≤10** linhas na hero |
| 2 | Ver nota de cap | Texto quando há mais elegíveis fora da hero (contagem honesta) |
| 3 | Abrir **Mais detalhes** | Inventário / Collective2 / auditoria **fora** do primeiro paint |
| 4 | Confirmar **1. Candidatos** e **2. Sinais adotados** (N76) | Adotado só na tabela 2 |
| 5 | Responder ao agente **«homolog pérola OK»** | ROADMAP N69.5 fechado → sprint **N65** liberada |

---

## Homologar adotar pérola → Collective2 demo (Sprint N64, SINAIS-3F frente 2)

> **`LIVE_TRADING_ENABLED=false` obrigatório.** Adotar **prepara** cópia paper C2; **não** substitui fill Alpaca. Ordens automáticas com laço demo = **N65**. Folha: [`docs/TEST-EVIDENCE.md` § Sprint N64](TEST-EVIDENCE.md). Mapa: `docs/OPERATOR-PANEL-MAP.md` § Inbox pérola.

### Pré-requisitos

1. Merge/deploy da frente **N64** (migration `003` já aplicada; `LEDGER_DATABASE_URL` no painel).
2. Login no painel; `GET /sinais` com inbox pérola populada (refresh candidatos se vazio).
3. Confirmar **`LIVE_TRADING_ENABLED=false`** no container.

### Passos (operador)

| Passo | Ação | Esperado |
|-------|------|----------|
| 1 | **Adotar para execução (demo)** numa linha pérola | Badge **Adotado · demo**; status aprovado |
| 2 | Rolar até bloco **Collective2** | Mesmo **id numérico** em lista de cópia paper (`approved_ids`) |
| 3 | `GET /api/signals` (logado) | `copy.preapproval.queue[].adopted_for_execution_demo: true`; id em `copy.collective2.approved_ids` |
| 4 | **Rejeitar** a mesma linha | Id **some** da lista C2 |
| 5 | Com `demo_operation_on=false` | Aviso em pérola; `c2-demo-ingest` recusa com `DEMO_OPERATION_OFF` |

## Homologar laço demo C2 → paper (Sprint N65, SINAIS-3F frente 3)

> **`LIVE_TRADING_ENABLED=false` obrigatório.** `c2-demo-ingest` só enfileira tickets **com stop+preço+qty** vindos de `active-orders-latest.json` para ids em `approved_ids`. `tv-worker` + Gate A/B enviam paper; **não** é fill garantido.

| Passo | Ação | Esperado |
|-------|------|----------|
| 1 | Adotar id C2 na pérola (N64) | Id em `copy.collective2.approved_ids` |
| 2 | `c2-signal-feed` no cron/v4-ops + relatório em `providers/signals/active-orders-latest.json` | `new_or_changed` com ordem do id adotado |
| 3 | Ligar **`demo_operation_on=true`** no painel (flags) | Sem aviso `demo_operation_off` na pérola |
| 4 | Aguardar ciclo v4-ops (ou `run.sh c2-demo-ingest --submit`) | JSON em `webhooks/pending/`; log `enqueued` ≥ 1 quando houver mudança |
| 5 | Ciclo `tv-worker --once` | `queued_intent` / runner paper se Gate B OK; `orders_sent` só evidência pytest/homolog |
| 6 | Desligar demo | Próximo ingest `BLOCKED` / `DEMO_OPERATION_OFF` |

### Demo vs conta real (live-ready, só documentação)

- **Demo:** Alpaca paper + ids adotados + `demo_operation_on=true` (laço **N65** no v4-ops).
- **Real:** mesma UI e ledger; troca **somente** destino/credencial no ambiente (G-MKT / política operador) — **sem** `LIVE_TRADING_ENABLED=true` neste merge.

### O que conta / não conta

| Conta | Não conta |
|-------|-----------|
| Id C2 na lista após adotar | pytest verde sozinho |
| Rejeitar remove id | HTTP 200 do POST sem conferir lista |
| Aviso demo off | Adotar = fill na corretora |
