---
planner_subagent_id: N91.planner
auditor_subagent_id: N91.plan-verifier
audited_at: 2026-12-07
findings_count: 12
severity_summary:
  CRITICAL: 0
  HIGH: 4
  MEDIUM: 5
  LOW: 3
audit_evidence_path: docs/.briefs/N91.plan-verifier.md
sprint_id: N91
planner: planejador-melhorias
status: PASS_WITH_FIXES
plan_only: true
titulo_humano: S&P 500, compra e venda, ordem só com bolsa aberta
review: senior+qa
bom_ref: BOM-2, BOM-3, BOM-4
operator_decisions_locked_at: 2026-12-07
---

# Sprint N91 — S&P 500, compra e venda a descoberto, ordem só na abertura

> Rascunho `/pmo plan` 2026-12-07 · **atualizado** com correções `PASS_WITH_FIXES` (N91.plan-verifier) · frente `front/sinais-raw-path` · **somente este arquivo**  
> `plan_only: true` — não altera ROADMAP, sessão, ISSUES nem código. EXECUTE espera o pai após estas correções.  
> ID: **N91** (sessão `sprint_atual=N90`; `origin/main` = `c27904b` N90 #114). Um rebuild. Sem terceiro app. `LIVE_TRADING_ENABLED=false`.

## Classificação

Categoria **N**. Subtipo **feature-com-dominio** (lista versionada, fila «aguardando abertura», posição vendida no livro e no painel). Passo 2 pulado: requisitos já falam compra e venda; N90 já cobriu o provedor TimesFM e o painel; operador travou as três decisões e pediu um pacote único urgente. ISSUES não gravado neste arquivo. `needs_diagnosis`: false. `review: senior+qa`.

```yaml
category: N
confidence: alta
plan_only: true
sprint_atual_unchanged: N90
origin_main: c27904b
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
operator_locked:
  universe: static_versioned_sp500_in_repo
  short: mirrors_long_caps_50_brl_risk_5000_brl_notional
  hours: defer_until_open_then_re_evaluate
  no_extended_hours: true
  no_crypto_this_sprint: true
  class_shares: dotted_canonical_brk.b
  webhook_ingest: enqueue_24h_worker_defers
  no_next_open: true
```

### Em uma frase

O laboratório passa a acompanhar os nomes do S&P 500, aceitar compra e venda a descoberto com os mesmos tetos de risco, e só mandar ordem à corretora paper quando a bolsa americana estiver aberta — sinal fora do horário espera, é revisto no preço fresco e só então segue ou cai fora.

### O que muda para você

- A varredura e o universo de estratégia nos EUA usam uma lista versionada dos constituintes, com data e fonte gravadas — ninguém inventa ticker.
- Compra e venda a descoberto usam os mesmos tetos (R$ 50 de risco e R$ 5.000 de nocional); na venda o stop fica acima da entrada e o alvo abaixo.
- Com a bolsa fechada a ordem **não** vai para a corretora; na abertura cada sinal adiado é reavaliado e reenviado (novo identificador, nova assinatura) ou descartado com motivo.
- Sinais e Ordens mostram LONG ou SHORT; aparece a lista «aguardando abertura» com motivo e resultado na abertura.
- Um único rebuild dos dois serviços de sempre; dinheiro real continua desligado.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Lista versionada do S&P 500 no repositório | Abrir o arquivo da lista e ver data, fonte e dezenas de nomes reais — não um punhado inventado |
| 2 | Compra e venda a descoberto com os mesmos tetos | Um sinal de compra continua igual ao de hoje; um de venda com stop acima e alvo abaixo passa; o inverso de preços é recusado |
| 3 | Sinal fora do horário não vai à corretora | Com relógio de mercado fechado, o trabalhador não chama a corretora; o item aparece como aguardando abertura |
| 4 | Na abertura, reavaliar ou descartar | Preço ainda do lado certo do stop e do alvo → nova ordem pelo caminho de sempre; senão, motivo de descarte visível |
| 5 | Painel com lado e fila adiada | Sinais/Ordens mostram LONG ou SHORT; a lista aguardando abertura tem motivo e desfecho |
| 6 | Um deploy | Um rebuild; checklist só com nomes de variável |

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Skill/Command | Depende de |
|--------|---------|--------|---------------|------------|
| [ ] | P | N91.0 Revalidar o reuso Git First e o pino do skill | `/git` | — |
| [ ] | M | N91.1 Versionar a lista S&P 500 e alimentar o universo | `/dev` | N91.0 |
| [ ] | M | N91.2 Colocar cache, lote e teto de tempo na varredura de ~500 nomes | `/dev` | N91.1 |
| [ ] | M | N91.3 Aceitar venda a descoberto na validação, no mapa Collective2 e no selo | `/dev` | N91.0 |
| [ ] | M | N91.4 Dimensionar a venda no laboratório e checar se o ativo é vendável | `/dev` | N91.3 |
| [ ] | M | N91.5 Tratar saída, livro e resultado de posição vendida | `/dev` | N91.3 |
| [ ] | M | N91.6 Transformar previsão para baixo em candidato de venda | `/dev` | N91.2, N91.4 |
| [ ] | M | N91.7 Adiar até a abertura, reavaliar e reemitir o sinal | `/dev` | N91.4 |
| [ ] | M | N91.8 Mostrar LONG/SHORT e a lista aguardando abertura | `/dev` | N91.6, N91.7 |
| [ ] | P | N91.9 Fechar a bateria de testes e o checklist de um rebuild | `/qa testes` | N91.5, N91.8 |

**Ondas:** `N91.0` → `N91.1 ∥ N91.3` → `N91.2 ∥ N91.4 ∥ N91.5` → `N91.6 ∥ N91.7` → `N91.8` → `N91.9`.  
N91.1 e N91.2 só em paralelo se o carregador da lista e o cache de velas forem arquivos disjuntos; se ambos tocarem o mesmo módulo de varredura, serializar **N91.1 → N91.2**. N91.6 e N91.7 só em paralelo se a varredura e o trabalhador não editarem o mesmo arquivo.

---

## Objetivo

Um pacote (serviços `trading-lab` e `trading-lab-webhook`):

1. **Universo S&P 500 (estático, versionado):** lista no repositório com `as_of` e nota de fonte; alimenta a varredura TimesFM e o universo de estratégia EUA. Executor busca de referência pública na hora de executar — **não fabrica ticker**.
2. **Compra e venda a descoberto:** mesmos tetos (risco R$ 50 e nocional R$ 5.000, convertidos pelo câmbio já usado). Stop da venda **acima** da entrada; alvo **abaixo**. Skill original continua só compra — sizer curto é lacuna **documentada** (função nova pequena; **não** alterar o vendor).
3. **24 h de sinal, ordem só com pregão aberto:** varredura e **ingresso** (webhook TV + C2, incluindo fechamentos STC/BTC) seguem o dia todo — o webhook **não** recusa `OUTSIDE_SESSION`; enfileira. Com bolsa EUA fechada o trabalhador **não** submete à corretora; o sinal vai a um depósito «adiado até abrir» (não a corretora). Na abertura: entradas reavaliadas (cotação/vela fresca, redimensionar, reemitir); fechamentos C2 **ainda são enviados se a posição existir** (fechar reduz risco). Sem `next_open` — laço de 30 s + `entry.session`. Sem horário estendido e sem cripto nesta sprint.

## Estado atual (honesto)

- `origin/main` `c27904b` = N90 TimesFM (#114). Universo: 2 ações EUA + B3 + cripto + câmbio. **Pré-código:** a frente deve conter esse commit (`git merge-base --is-ancestor c27904b HEAD`); depois do merge da frente, verificar de novo.
- Validação recusa `side != buy` (`LONG_US_EQUITY_ONLY` e equivalentes). Preços exigem `entry > stop > 0` e `target > entry`. `preflight` devolve `side: 'buy'` hardcoded. Regex US `[A-Z]{1,5}` **sem ponto** — `BRK.B` falha.
- Webhook TV (`tradingview_webhook.ingest`): recusa `side != buy` (`UNSUPPORTED_ASSET_OR_SIDE`) e recusa `OUTSIDE_SESSION` **no ingest** (não enfileira). Testes atuais: `test_invalid_direction`, `test_outside_session_weekend`.
- Mapa Collective2 grava `side: 'buy'` e exige entrada acima do stop; `_symbol_from_c2` **apaga pontos** (`BRK.B` → `BRKB`). Campos recuperados: `Action`, `BuySell`, `Side` — **sem** enumeração no repositório.
- Portão B: `allow_short: False`, `allow_margin: False`; corpo do colchete com `side: 'buy'`; `min_reward_risk: 2.0`. Vendor `risk.check` já usa `abs(target−ref)/abs(ref−stop)` (simétrico). `paper_gateway.ticket_gate` exige `target-entry>=2*(entry-stop)` **só long**.
- Corretora paper: `ONLY_LONG_US_EQUITY_PAPER_SUPPORTED`; `CASH_ONLY_NO_MARGIN`; `EXISTING_SHORT_EXPOSURE`. GET allowlist: conta, posições, ordens abertas — **sem** relógio nem ativos. `paper_gateway_queue.persist_intent` grava `side: 'long'` hardcoded. `signal_paper_runner` candidato ~L155 `side: 'buy'`.
- `paper_audit.audit()` trata `SHORT_POSITION_FOUND` como flag de falha.
- TimesFM: candidato só `direction == 'up'`; sizer chama `size_trade` só `buy`; selo de venda = neutro; ticket TimesFM sempre compra; preços do ticket exigem alvo > entrada > stop.
- Skill `size_trade` (pino `3d0f4ef`) levanta erro se `side != "buy"`. `risk.check` já trata venda se `allow_short: true` — **não** reescrever. `entry.yahoo_symbol` no skill faz `'.' → '-'`.
- `gate_b_session.within_regular_session` já usa `original.entry.session` (feriados NYSE). Recusa atual = `OUTSIDE_SESSION` (não adia). **Não** depender de `next_open`: o laço de 30 s + `entry.session` basta.
- TTL do sinal: 1–60 s (padrão 30). Intervalo do trabalhador: 30 s. Varredura TimesFM: 900 s.
- Livro FIFO recusa venda sem lote comprado (`SHORT_OR_MISSING_BUY_HISTORY`). Checagem fill×posição recusa `side != long`. Instantâneo da corretora recusa posição short.
- `LIVE_TRADING_ENABLED` falso.

## Fora de escopo

- Conta real / host live / botão Live.
- Horário estendido e cripto nesta sprint.
- Venda a descoberto B3/FOREX (sem checagem de aluguel nesses mercados).
- Alterar arquivos do vendor `day-trader-skill`.
- Subir o pino `3d0f4ef`.
- Relaxar TTL da validação para «segurar» sinal velho.
- Terceiro EasyPanel; feed Alpaca Market Data novo (não existe cliente de cotação no `src/` hoje — reusar velas públicas; não inventar host).
- Ligar por padrão a fonte TimesFM; inventar teto de símbolos abaixo de 500.
- Fechar ISS-007 / ISS-010 / ISS-011 / ISS-017 / ISS-025.

---

## Inventário Git First (N91.0 — plan-time 2026-12-07)

**Pino `day-trader-skill`:** host `/home/igor/cursor/trading-lab/vendor/day-trader-skill` = `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` = `refs/heads/main` no `ls-remote` de `Jakeschincariol/day-trader-skill`. **Não subir.** Frente `vendor/` vazia; testes com `UPSTREAM_DIR` nesse path.  
**Produto:** planejar contra `origin/main` `c27904b` (N90 #114). **Pré-código (N91.0):** `git merge-base --is-ancestor c27904b HEAD` deve sair 0 (a frente já contém o merge; o executor confirma). Sem reimplementar N90.

| Capacidade | Caminho / função | Decisão | Racional | Teste |
|------------|------------------|---------|----------|-------|
| Lista S&P | inexistente; `config/universe.json` tem 2 EUA | **novo** JSON versionado + carregador | operador pediu lista estática; não fabricar ticker | lista carrega; `as_of`+fonte; teto `max_symbols` |
| Universo TimesFM | `timesfm_scan.universe` | **estender** | soma lista S&P + não-EUA do universo atual; journal como hoje | scan vê ≥ constituintes US |
| Velas Yahoo | `v4_equity_feed.fetch_public_candles`; vendor `entry.chart_path` mesmo host | **chamar** o feed do lab; **não** reimplementar Yahoo do skill | 1 pedido/símbolo hoje; ~500 estoura cortesia | fixture; 429 → skip sem barra inventada |
| Cache/lote série | `timesfm_series.closes_for` | **estender** | TTL = intervalo de varredura já existente | cache hit não chama opener |
| Forecast em lote | `timesfm_context.forecast_many` | **reusar** | já recebe lista de séries | timeout derivado não inventa ponto |
| Relógio de mercado | `original.entry.session` já em `gate_b_session`; Alpaca `/v2/clock` **ausente** | **reusar** session() no laço de 30 s; clock GET opcional (`is_open` só) | **não** usar `next_open` | fechado → 0 POST corretora |
| Ingresso TV | `tradingview_webhook.ingest` recusa sell + `OUTSIDE_SESSION` | **estender** | 24 h de sinal: enfileirar; o trabalhador adia | sell+fechado → 202 QUEUED; testes webhook |
| Persistência fila | `paper_gateway_queue` `side: 'long'` | **estender** | sell → `short` no livro de intenção | long inalterado |
| Runner candidato | `signal_paper_runner` ~L155 `side:'buy'` | **estender** | `signal['side']` | short não vira LONG_ONLY no portfólio |
| Classe de ação | regex sem ponto; C2 apaga `.`; Yahoo URL sem `BRK-B` | **novo** helper único | canônico `BRK.B`; Yahoo `BRK-B`; Alpaca `BRK.B` | fixture BRK.B ponta a ponta |
| Auditoria paper | `SHORT_POSITION_FOUND` como falha | **estender** | informativo quando short paper ligado | flag não bloqueia diagnóstico |
| Sizer longo | `original.budget.size_trade` | **reusar** | side buy inalterado | paridade long |
| Sizer curto | `size_trade` `side != buy` → `SizeError` | **novo** espelho no lab | lacuna documentada; **não** patch no vendor | caps 50/5000 BRL/fx; stop acima |
| Risco vendor | `original.risk.check` + `allow_short` | **ligar** `allow_short` só na venda EUA | skill já valida short | long continua `allow_short` false |
| Validação sinal | `signal_copy.validate` + `preflight` | **estender** | simetria de preços; `preflight.side` = lado real; TTL 60 s intacto | long inalterado; short simétrico |
| Mapa C2 | `c2_demo_ingest.map_c2_active_order_to_ticket`; campos `Action`/`BuySell`/`Side` | **estender** | abrir vs fechar; token desconhecido = fail-closed | BTO→buy; STO/SSHORT→sell; STC/BTC≠entrada nova |
| Portão B / colchete | `gate_b_risk.signal_to_bracket_order` | **estender** `side` do sinal | hoje hardcoded buy | sell → side sell, stop acima |
| Paper runner / gateway | `signal_paper_runner.make_order`, `paper_gateway.order_body` | **estender** | corpo Alpaca `side` do ticket | long body inalterado |
| Vendável / ETB | `paper_audit.get_json` allowlist | **estender** `/v2/assets/{symbol}` (e `/v2/clock`) | fail-closed se não shortable | mock GET; sem rede live |
| Anotação TimesFM | `_agreement_for_side` | **estender** | sell+down=concorda; sell+up=discorda | buy+up continua concorda |
| Candidato TimesFM | `candidates` só `up` | **estender** | `down` → venda | up continua elegível |
| Fila TV | `c2_demo_ingest.enqueue_pending` | **reusar** | reemissão na abertura usa a mesma fila | stem/idempotência distinta |
| Assinatura | `signal_copy.sign` | **reusar** | reemitir = novo id + sent_at + HMAC | TTL antigo recusado |
| Adiamento | ingest recusa; worker `OUTSIDE_SESSION` | **novo** depósito JSON | entradas **e** fechamentos C2 (STC/BTC); **não** é a corretora | closed → 0 POST; close na abertura se posição existir |
| Livro / PnL | `v4_realized_ledger`, `v4_fill_position_check`, `v4_broker_snapshot`, `panel_ops_data` | **estender** | FIFO curto; posição short | long FIFO inalterado |
| Painel | `panel_ops_html` já imprime `side` cru | **estender** rótulo LONG/SHORT + lista adiada | sem POST de ordem no GET | SSR lista |

### Lacunas (não tapar com chute)

| Tema | Fato | Tratamento |
|------|------|------------|
| Enum C2 Action | allowlist tem `Action`,`BuySell`,`Side`; **zero** fixture de valor no repo | mapa fail-closed; tokens citados pelo operador (BUY/SELL/SSHORT/BTC) + BTO/STO/STC se aparecerem; desconhecido → `C2_SIDE_UNKNOWN` |
| Cotação Alpaca | não há cliente `data.alpaca` em `src/` | reavaliar com última vela completa do feed público já usado; não inventar host |
| Yahoo sem lote oficial | 1 URL / símbolo | sequencial + cache; 429 aborta o resto do ciclo |
| Skill só long no sizer | `SizeError` | função nova; vendor intocado |
| Frente `vendor/` vazia | testes originais precisam `UPSTREAM_DIR` | skip honesto com `_vendor_ready()` |
| `next_open` | existe no skill | **não usar** — polling 30 s + `entry.session` |

---

## Technical Brief — Sprint N91

sprint: N91  
modulos: [config/sp500.json, src/sp500_universe.py, src/us_equity_symbol.py, src/timesfm_series.py, src/timesfm_scan.py, src/signal_copy.py, src/c2_demo_ingest.py, src/tradingview_webhook.py, src/gate_b_risk.py, src/gate_b_session.py, src/short_size.py, src/market_defer.py, src/paper_audit.py, src/paper_gateway.py, src/paper_gateway_queue.py, src/signal_paper_runner.py, src/tradingview_worker.py, src/portfolio_risk_v4.py, src/v4_realized_ledger.py, src/v4_fill_position_check.py, src/v4_broker_snapshot.py, src/v4_equity_feed.py, src/panel_ops_data.py, src/panel_ops_html.py, src/original.py, scripts/run.sh, scripts/v4_ops_main.sh]  
gerado_em: 2026-12-07

### Quality Constraints

- Maintain: `LIVE_TRADING_ENABLED=false`; paper/demo only; no live host/key.
- Maintain: vendor pin `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`; do not edit `vendor/day-trader-skill`; `trader-*` only via `src/original.py`.
- Maintain: long path behaviour (prices, caps, cash-only for **new longs**, Gate A/B codes for longs) unchanged.
- Maintain: `signal_copy` TTL max 60 s; deferred signals are **re-issued** (new `signal_id`, `sent_at`, HMAC), never by widening TTL.
- Maintain: TimesFM modules never import `process_after_gate_b`; paper only via existing TV pending + tv-worker.
- Maintain: US class shares as dotted canonical (`BRK.B`); one helper; Yahoo chart path maps `.`→`-`; Alpaca keeps the dot. Do not strip dots in C2.
- Maintain: TV ingest accepts US `sell` and **does not** reject `OUTSIDE_SESSION` — enqueue; worker defers.
- Maintain: `paper_gateway_queue` persists `side` `short` for sell entries (never hardcoded `long` on a sell).
- Maintain: `signal_copy.preflight` and `signal_paper_runner` candidate echo `signal['side']`.
- Avoid: fabricating S&P tickers; inventing C2 Action values not in recovered fields; extended hours; crypto in this sprint; third EasyPanel app.
- Avoid: submitting to Alpaca when regular session is closed (`entry.session` / optional clock `is_open`; **no** `next_open`).
- Avoid: short without shortable + easy_to_borrow check (fail-closed).
- Avoid: treating `SHORT_POSITION_FOUND` as audit failure when short paper is enabled (informational).

### Technical Advisory

- [ABORDAGEM] Closed market → persist deferred JSON (not broker), including C2 STC/BTC closes. Open → entries re-size/re-sign; closes submit if position still exists (closing reduces risk). Short qty from new lab sizer mirroring 50/5000 BRL; vendor `risk.check` with `allow_short` only for sell entries. Vendor R:R already `abs(target−ref)/abs(ref−stop)` — Gate B `min_reward_risk: 2.0` applies; lab `paper_gateway` must mirror `(entry-target)/(stop-entry)` for shorts.
- [RISCO] 500 Yahoo GETs + one CPU forecast of 500 series; short squeeze / borrow fail; overtrading still capped by 3 positions and TimesFM source toggle default off.
- [OPORTUNIDADE] Reuse `entry.session` on the existing 30 s worker loop (no `next_open`); `forecast_many` batch; `enqueue_pending`.

> EXPIRES at end of Sprint N91.

### Caps numéricos (derivados ou travados — não inventar limiar de estratégia)

| Nome | Valor | Origem |
|------|-------|--------|
| Risco por operação | R$ 50 | operador + `signal_copy.validate` |
| Nocional | R$ 5.000 | operador + validate |
| Posições abertas | 3 | `TIGHT_DEFAULTS` / `max_open_positions` |
| TTL do sinal | 1–60 s (padrão 30) | `signal_copy` — **não** relaxar |
| Intervalo varredura TimesFM | 900 s | `TIMESFM_SCAN_INTERVAL_SEC` já existe |
| Teto inferência CPU | **450 s** (metade do intervalo) | derivado; env `TIMESFM_INFER_TIMEOUT_SEC` pode sobrescrever |
| TTL cache Yahoo | 900 s | igual ao intervalo de varredura |
| Pausa entre GETs Yahoo | 100 ms | derivado: 500×(pedido+pausa) cabe na janela de 900 s |
| Intervalo trabalhador | 30 s | `TV_WORKER_INTERVAL_SEC` já existe — abertura «em tempo real» neste laço |
| `max_symbols` | nullable como hoje; vazio = lista S&P inteira | já existe no settings TimesFM |
| Sem horário estendido | travado | operador |
| Sem cripto nesta sprint | travado | operador |

---

### Task N91.0 — Revalidar o reuso e o pino do skill antes de escrever código

**Entrega:** Confirmação de que o calendário de pregão, o sizer de compra e o risco do skill serão reusados; pino Docker igual ao documento; lacuna da venda a descoberto gravada sem patch no skill.  
**Como conferir:** Rodar a verificação do vendor e os testes de pino; se o checkout faltar nesta frente, pular com o padrão já usado — não fingir que o `main` foi revisado.  
**Por quê:** Sem pino e sem lacuna explícita o pacote ou altera o skill ou inventa um segundo sizer longo.

**Detalhe técnico**

P (docs + read-only verify). Re-check `git ls-remote` vs `docs/VENDOR-PIN.md` SHA `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Do not bump. Confirm `original.py` APIs `size_trade`, `bracket_order`, `check`, `session`. Confirm `size_trade` raises when `side != "buy"`. Confirm `entry.session` in vendor `trader-entry/entry.py`. **Do not wire `next_open`.** Confirm `c2_signal_feed.sanitized_record` fields `Action`,`BuySell`,`Side`. Confirm `entry.yahoo_symbol` maps `.`→`-` (mirror in lab helper; do not require original for series). No product `src/` edits.

**Pre-code (must pass before any N91.1+ edit):**

```text
git merge-base --is-ancestor c27904b HEAD
```

Exit 0 = front contains N90 merge. If not, STOP and merge/rebase onto `origin/main` first.

**Files (N91.0):**
- `docs/VENDOR-PIN.md` (read)
- `Dockerfile` (read `ARG UPSTREAM_COMMIT`)
- `tests/test_image_pin.py`
- `src/vendor_verify.py`
- `src/original.py`
- `src/c2_signal_feed.py`
- `src/tradingview_webhook.py` (read ingest long-only + OUTSIDE_SESSION)

**Acceptance:**

```text
git merge-base --is-ancestor c27904b HEAD
python3 src/vendor_verify.py
PYTHONPATH=src python3 -m unittest tests.test_image_pin
```

`UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill`. Empty front `vendor/` → skip original-calling tests with `_vendor_ready()`.

---

### Task N91.1 — Versionar a lista S&P 500 e alimentar o universo

**Entrega:** Uma lista datada dos constituintes no repositório, usada pela varredura e pelo universo de estratégia nos EUA.  
**Como conferir:** A lista tem data, fonte e centenas de símbolos reais; a varredura lê esses nomes; o teto opcional de símbolos continua cortando do começo da lista.  
**Por quê:** Operar «pelo menos o S&P 500» sem inventar ticker nem baixar a lista em silêncio a cada ciclo.

**Detalhe técnico**

**Estado atual**: `config/universe.json` = AAPL, MSFT + B3/cripto/FOREX. `timesfm_scan.universe` = esse JSON + símbolos do journal.  
**Estado desejado**: `config/sp500.json` `{as_of, source, source_retrieved_at, symbols:[...]}` sourced at **execute** from a public reference (Wikipedia «List of S&P 500 companies» constituent table or another public TOS-safe dump). Record exact URL + retrieval date. **Do not fabricate tickers.** If the public fetch fails, STOP — do not commit a guessed list. Loader `src/sp500_universe.py`. `timesfm_scan.universe` prepends US_EQUITY rows from that list, then non-US rows from `universe.json`, then journal; `_cap_universe(max_symbols)` unchanged. Periodic review = documentation in the JSON note (cadence still open — see operator decisions). No runtime auto-update.

**Class shares (LOCKED):** keep dotted form consistently. Canonical lab/Alpaca symbol `BRK.B` matching `[A-Z]{1,5}(\.[A-Z])?`. Single helper `src/us_equity_symbol.py` reused by `signal_copy.validate`, `c2_demo_ingest._symbol_from_c2` (**stop stripping dots**), `sp500_universe`, and `v4_equity_feed` Yahoo path (`.` → `-`, e.g. `BRK-B`; vendor `entry.yahoo_symbol` already does this — mirror, do not load original for the series path). Alpaca asset/order APIs keep `BRK.B`. Unrepresentable tokens fail-closed.

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief above}

Melhoria: static versioned S&P 500 list feeds TimesFM scan and US strategy universe.
Objetivo: (1) At execute, retrieve constituents from a public reference; write `config/sp500.json` with `as_of`, `source`, `source_retrieved_at`, unique uppercase tickers via helper `us_equity_symbol` regex `[A-Z]{1,5}(\.[A-Z])?` — **keep** `BRK.B` dotted (do not map to BRKB). (2) `src/us_equity_symbol.py`: `normalize_us_symbol` (canonical dotted) + `yahoo_chart_symbol` (`.`→`-`). Reuse in sp500 loader, signal_copy, c2_demo_ingest, v4_equity_feed URL path. (3) `src/sp500_universe.py` load + validate. (4) `timesfm_scan.universe` consumes it. (5) Unittest: fixture includes `BRK.B`; bad ticker skipped; `max_symbols=2` caps; empty file fail-closed; Yahoo path for `BRK.B` contains `BRK-B`. No live HTTP in unittest. LIVE false.
Arquivos: config/sp500.json, src/us_equity_symbol.py, src/sp500_universe.py, src/timesfm_scan.py, src/v4_equity_feed.py, tests/test_sp500_universe.py, tests/test_us_equity_symbol.py, docs/N91-SP500.md (source+date only).
reuse_targets:
  - component: src/timesfm_scan.py universe
    reuse_as: extend
    convergence_check: rg "sp500" src/timesfm_scan.py src/sp500_universe.py
  - component: config/universe.json
    reuse_as: keep
    note: keep B3/crypto/FOREX rows; do not delete
  - component: vendor entry.yahoo_symbol
    reuse_as: mirror
    note: lab helper '.'→'-' without loading original for series
    convergence_check: rg "yahoo_chart_symbol|replace\\(\".\", \"-\"\\)|replace\\('\\.', '-'" src/us_equity_symbol.py src/v4_equity_feed.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-secrets-sp500
        target: config/sp500.json
        check: python3 -c "import json; json.load(open('config/sp500.json')); assert 'sk_live' not in open('config/sp500.json').read()"
        pass_condition: exit 0
  - class: deploy-wiring
    guardrails:
      - id: no-third-app
        target: Dockerfile
        check: rg "LIVE_TRADING_ENABLED=false" Dockerfile && test ! -f docker-compose.sp500.yml
        pass_condition: exit 0
Cenários de teste: load fixture ≥3 symbols including BRK.B; cap; invalid symbol dropped; universe includes US from list plus B3 from universe.json; yahoo_chart_symbol('BRK.B')=='BRK-B'.

---

### Task N91.2 — Colocar cache, lote e teto de tempo na varredura de cerca de quinhentos nomes

**Entrega:** A varredura aguenta a lista grande sem martelar o provedor de velas nem travar a CPU sem teto.  
**Como conferir:** Na segunda passagem os mesmos nomes reusam cache; um 429 não inventa preço; se a inferência estourar o tempo, a rodada falha aberta sem número falso.  
**Por quê:** Quinhentos pedidos seguidos levam a banimento; um forecast único de quinhentas séries pode estourar o intervalo de quinze minutos.

**Detalhe técnico**

**Estado atual**: `closes_for` chama `fetch_public_candles` 1h/1mo **por símbolo**, sem cache. `scan` empilha séries e chama `forecast_many` uma vez (já é lote). Sem teto de wall-clock além do fail-open do modelo.  
**Estado desejado**: cache de closes no volume de relatórios, TTL = `TIMESFM_SCAN_INTERVAL_SEC` (900). Sequential fetch + 100 ms pause (derived). HTTP 429/503 → stop remaining fetches this cycle, skip with `YAHOO_RATE_LIMIT`, no fabricated bars. `forecast_many` wrapped with timeout **450 s** or `TIMESFM_INFER_TIMEOUT_SEC` if set; on timeout snapshot `UNAVAILABLE` / note `INFER_TIMEOUT`, `orders_sent=0`. Do not change default scan interval. Crypto still skipped for **enqueue** this sprint (operator); series for B3 may still run but paper enqueue stays US.

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: Yahoo cache + pacing + CPU cap for ~500 symbols.
Objetivo: extend `timesfm_series.closes_for` with injectable cache/sleep/clock. Cache key market|symbol|interval|period. Unittest fake opener: first call counts 1; second within TTL counts 1. 429 → reason YAHOO_RATE_LIMIT, remaining symbols skipped. Scan records skipped. Infer timeout: fake forecaster sleep > cap → UNAVAILABLE no points. Do not call live Yahoo in unittest. Do not import process_after_gate_b. LIVE false.
Arquivos: src/timesfm_series.py, src/timesfm_scan.py, tests/test_timesfm_series.py, tests/test_timesfm_scan.py
reuse_targets:
  - component: src/v4_equity_feed.py fetch_public_candles
    reuse_as: call
    convergence_check: rg "fetch_public_candles" src/timesfm_series.py
  - component: src/timesfm_context.py forecast_many
    reuse_as: call
    convergence_check: rg "forecast_many" src/timesfm_scan.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-broker-in-series
        target: src/timesfm_series.py
        check: rg "ALPACA_|OANDA|sk_live" src/timesfm_series.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: cache hit; 429 skip; timeout UNAVAILABLE; FOREX still INSUFFICIENT/MARKET_UNSUPPORTED.

---

### Task N91.3 — Aceitar venda a descoberto na validação, no mapa Collective2 e no selo

**Entrega:** Um sinal de venda com stop acima e alvo abaixo passa na prévia de risco; compra continua igual; o selo da previsão trata venda como concorda quando o modelo aponta para baixo.  
**Como conferir:** Teste de compra antigo verde; venda simétrica aceita; venda com stop abaixo recusada; token Collective2 desconhecido não vira ordem.  
**Por quê:** Hoje qualquer venda cai como «só compra»; o mapa Collective2 ainda grava compra em toda linha.

**Detalhe técnico**

**Estado atual**: `side != buy` → `LONG_*_ONLY`; `not (entry>stop>0 and target>entry)` → `INVALID_PRICES`; risk `qty*(entry-stop)`. C2 map always buy + `entry>stop` + synthetic target above. Annotate non-buy → `neutro`. `portfolio_risk_v4` `side != buy` → `LONG_ONLY`; entry/stop `entry <= stop` invalid (long geometry).  
**Estado desejado**: US_EQUITY (this sprint’s paper path) accepts `side in (buy, sell)` and `asset_class=us_equity`. Long geometry unchanged. Short: `stop > entry > 0` and `entry > target > 0`; risk `qty*(stop-entry)`; notional `qty*entry`; same 50/5000 BRL / fx. B3/FOREX **keep long-only** this sprint (no shortable check). `preflight` result **`side` from the signal** (`signal['side']`), never hardcoded `'buy'`. US symbol via helper `[A-Z]{1,5}(\.[A-Z])?`.  
C2: read `Action` or `BuySell` or `Side` (recovered names). Map case-insensitive: BUY/BTO → open long; SELL/SSHORT/STO → open short **only when the token means open**; STC → close long (not a new short entry); BTC → cover (not a new long entry). Unknown → `C2_SIDE_UNKNOWN`. Close tokens do **not** enqueue a new entry ticket (`C2_EXIT_NOT_ENTRY`); they **do** enter the deferred store when the market is closed (N91.7) and, when open, submit a close if a matching paper position exists (N91.5). `_symbol_from_c2`: **stop stripping dots**; keep `BRK.B`. Do not invent extra API fields.  
**Webhook ingest (`tradingview_webhook.ingest`):** accept US `side in (buy, sell)` + `asset_class=us_equity`. **Do not** return `OUTSIDE_SESSION` at ingest — enqueue (202 QUEUED) 24h; worker defers. Flip tests: `test_invalid_direction` → sell queues; `test_outside_session_weekend` → queues (not 422). Still reject non-US / garbage side.  
Annotate: buy+up=concorda, buy+down=discorda, sell+down=concorda, sell+up=discorda, else neutro.

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: symmetric short validation; C2 side map; TimesFM agreement for sell; TV ingest 24h.
Objetivo: extend `signal_copy.validate` / `preflight` (`side` echoed); `c2_demo_ingest.map_c2_active_order_to_ticket` + `_symbol_from_c2` keep dots; `tradingview_webhook.ingest` accept sell and enqueue outside session; `timesfm_scan._agreement_for_side`; `portfolio_risk_v4.evaluate` US short geometry + planned risk abs. Keep TTL. Keep B3/FOREX long-only. Tests: existing long cases unmodified; short accepted; preflight.side=='sell'; BRK.B validates; short wrong geometry INVALID_PRICES; short over cap RISK_OR_NOTIONAL_LIMIT; test_short_blocked replaced by US short-ok + B3 short still blocked. C2: Action STO/SSHORT → sell + stop above; STC/BTC → C2_EXIT_NOT_ENTRY (not a new entry; still deferrable); BRK.B kept; missing/unknown → C2_SIDE_UNKNOWN. Webhook: sell 202; weekend/closed 202 QUEUED not OUTSIDE_SESSION. LIVE false. Never print C2_API4_KEY.
Arquivos: src/signal_copy.py, src/c2_demo_ingest.py, src/tradingview_webhook.py, src/timesfm_scan.py, src/portfolio_risk_v4.py, src/us_equity_symbol.py, tests/test_signal_copy.py, tests/test_c2_demo_ingest.py, tests/test_portfolio_risk_v4.py, tests/test_tradingview_webhook.py
reuse_targets:
  - component: src/signal_copy.py validate
    reuse_as: extend
    convergence_check: rg "sell|LONG_US_EQUITY_ONLY" src/signal_copy.py
  - component: src/c2_signal_feed.py sanitized_record
    reuse_as: call
    note: field names Action BuySell Side only
    convergence_check: rg "Action|BuySell|Side" src/c2_demo_ingest.py
  - component: src/tradingview_webhook.py ingest
    reuse_as: extend
    note: accept sell; do not reject OUTSIDE_SESSION; enqueue; worker defers
    convergence_check: rg "OUTSIDE_SESSION|sell" src/tradingview_webhook.py tests/test_tradingview_webhook.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-c2-key-print
        target: src/c2_demo_ingest.py
        check: rg "print\(.*C2_API4_KEY|sk_live" src/c2_demo_ingest.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: long parity; short symmetric; preflight.side from signal; BRK.B ok; C2 unknown fail-closed; C2 keeps BRK.B; annotate sell+down concorda; webhook sell+closed → QUEUED not 422.

---

### Task N91.4 — Dimensionar a venda no laboratório e checar se o ativo é vendável

**Entrega:** Quantidade da venda a descoberto nasce de uma função pequena do laboratório com os mesmos tetos; ativo sem aluguel fácil é recusado; a compra continua usando o skill original.  
**Como conferir:** Compra ainda usa o dimensionamento original; venda não altera a pasta do skill; simulação «não vendável» bloqueia sem enviar ordem.  
**Por quê:** O skill recusa qualquer lado que não seja compra — patch lá quebraria o pino.

**Detalhe técnico**

**Estado atual**: `size_with_upstream` always `side: buy` → `size_trade`. Gate B `allow_short: False`; `min_reward_risk: 2.0`. Vendor `risk.check` already computes R:R as `abs(target−ref)/abs(ref−stop)` for both sides (equivalent to `(entry-target)/(stop-entry)` on a short). `paper_gateway.ticket_gate` R:R is long-only (`target-entry>=2*(entry-stop)`). `paper_audit.get_json` allowlist 3 endpoints; `audit()` flags `SHORT_POSITION_FOUND` as failure. `paper_gateway` / `signal_paper_runner` hardcode buy; `paper_gateway_queue` persist `'long'`; cash-only; flag existing shorts.  
**Estado desejado**: `src/short_size.py` — qty from risk 50 BRL and notional 5000 BRL / fx, stop **above** entry, integer shares ≥1, else None+reason. Do **not** copy vendor file; mirror caps only. Long still `original.budget.size_trade` + `bracket_order`.  
Gate B: `signal_to_bracket_order` uses `signal['side']` (`buy`|`sell`). `config_for_fx`: `allow_short True` only when side is sell (US). Keep `allow_margin False` for **long**; for short entries, account must report `shorting_enabled` (from `/v2/account` already fetched) — fail-closed `SHORTING_DISABLED`. Asset check: GET `/v2/assets/{symbol}` (canonical dotted, e.g. `BRK.B`) via extended allowlist; require `shortable` and `easy_to_borrow`; else `NOT_SHORTABLE` / `NOT_EASY_TO_BORROW`. No live HTTP in unittest (inject opener). **R:R:** do not reimplement vendor formula; keep `min_reward_risk: 2.0` and pass sell brackets into `risk.check`. Extend `paper_gateway.ticket_gate` so shorts require `(entry-target) >= 2*(stop-entry)` (same 2:1 as longs).  
`paper_gateway.order_body` / `account_gate`: US short allowed with short geometry; **long** still cash-only; short does not use `CASH_ONLY_NO_MARGIN` (uses buying_power / shorting_enabled). Remove block `EXISTING_SHORT_EXPOSURE` as hard fail; still block duplicate **same symbol** position. `signal_paper_runner.make_order` **and** portfolio candidate ~L155: `side=signal['side']` (not hardcoded buy). `paper_gateway_queue.persist_intent`: persist `'short'` when signal side is sell, `'long'` when buy — **no hardcoded `'long'`**.  
`paper_audit.audit()`: when short paper is enabled, `SHORT_POSITION_FOUND` is **informational** (notes / non-blocking), not a failure flag; still list `short_symbols`. Optional `/v2/clock` allowlist for `is_open` only — **not required** if `entry.session` is used (N91.7).

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: lab short sizer + Alpaca shortable/ETB + Gate B side + persist short + runner side + audit informational.
Objetivo: new `short_size.size_short_trade(plan, fx)` mirroring validate caps. Wire `timesfm_scan.size_with_upstream` to call it when direction down / side sell; long still original. Extend `paper_audit.get_json` allowlist with `/v2/assets/` prefix (and optional `/v2/clock` `is_open` only) — reject anything else. `gate_b_risk.signal_to_bracket_order` side from signal; `min_reward_risk` 2.0 relies on vendor abs() R:R — add unittest that a 2:1 short passes and a 1:1 short is rejected. `paper_gateway.ticket_gate` short 2:1. `paper_gateway_queue` persist short/long from signal. `signal_paper_runner` ~L155 and `make_order` use `signal['side']`. `paper_audit.audit()`: SHORT_POSITION_FOUND informational when shorts enabled. Tests: vendor dir not modified (rg SizeError still in vendor size.py); long size_trade still used; short qty respects cap; not shortable → reject, orders_sent=0; get_json still raises on unknown endpoint; persist_intent sell→short; candidate side sell. LIVE false. No secrets in logs.
Arquivos: src/short_size.py, src/gate_b_risk.py, src/paper_audit.py, src/paper_gateway.py, src/paper_gateway_queue.py, src/signal_paper_runner.py, src/timesfm_scan.py, tests/test_short_size.py, tests/test_paper_gateway.py, tests/test_gate_b_risk.py, tests/test_paper_gateway_queue.py, tests/test_signal_paper_runner.py
reuse_targets:
  - component: src/original.py budget.size_trade
    reuse_as: call
    note: long only; do not patch vendor
    convergence_check: rg "size_trade" src/timesfm_scan.py src/short_size.py
  - component: src/paper_audit.py get_json
    reuse_as: extend
    convergence_check: rg "/v2/assets" src/paper_audit.py
  - component: src/paper_gateway_queue.py persist_intent
    reuse_as: extend
    convergence_check: rg "short|'long'" src/paper_gateway_queue.py
  - component: src/original.py risk.check
    reuse_as: call
    note: min_reward_risk 2.0; vendor already abs() R:R for shorts
    convergence_check: rg "min_reward_risk" src/gate_b_risk.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: allowlist-get
        target: src/paper_audit.py
        check: rg "GET endpoint not allowlisted" src/paper_audit.py
        pass_condition: exit 0
  - class: deploy-wiring
    guardrails:
      - id: live-false
        target: Dockerfile
        check: rg "LIVE_TRADING_ENABLED=false" Dockerfile
        pass_condition: exit 0
Cenários de teste: long unchanged; short sizer caps; 2:1 short R:R pass / 1:1 fail; not shortable fail-closed; unknown GET rejected; persist sell→short; runner candidate side from signal; audit SHORT_POSITION_FOUND informational.

---

### Task N91.5 — Tratar saída, livro e resultado de posição vendida

**Entrega:** Fechar uma compra (vender) e cobrir uma venda (comprar) entram no livro e no painel sem fingir que toda venda é lucro de compra.  
**Como conferir:** Histórico de compra-só continua batendo; uma abertura vendida + cobertura gera resultado; posição short no instantâneo não derruba mais o recorte só por existir.  
**Por quê:** Hoje o livro trata venda sem lote comprado como erro, e o instantâneo recusa posição short.

**Detalhe técnico**

**Estado atual**: FIFO buy opens lot, sell requires existing long (`SHORT_OR_MISSING_BUY_HISTORY`). Fill check `position.side != long` → `SHORT_POSITION_NOT_SUPPORTED`. Broker snapshot `side != long` → `SHORT_POSITION`. Panel PnL uses `realized_gross_pnl_usd` from snapshots.  
**Estado desejado**: Ledger: sell with no long lots **opens short lots**; buy against short lots **covers** (realized = entry_short − cover, fees). Long FIFO unchanged. Fill check: allow `side=short` with **negative** net matching activity (sell − buy). Snapshot: accept short; notional = abs(market_value); keep `complete False` / pnl unverified flags. Panel: show side SHORT; PnL for shorts from same gross field when fill confirmed — do not invent FX.  
C2 STC/BTC from N91.3: **not a new entry**. If market closed → **same deferred store as entries** (N91.7). If market open (or after re-eval at open): if matching open paper position on symbol, submit **closing** order through existing Gate A/B + paper runner (`sell` to close long, `buy` to cover short). Closing **reduces risk** — still submit the close when the position exists even if the original entry setup would now be invalid. Fail-closed if no position (`NO_POSITION_TO_CLOSE`). Do not hang a close on the broker while the market is closed. Bracket TP/SL already close; this is extra explicit C2 exit.

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: short lots in FIFO ledger, fill check, broker snapshot, optional C2 close.
Objetivo: extend `v4_realized_ledger.calculate` without breaking long FIFO tests. `v4_fill_position_check.compare` accepts short broker qty as negative. `v4_broker_snapshot.build_snapshot` accepts side short. Wire C2_EXIT_NOT_ENTRY path to close-if-position helper in ingest/worker — fail-closed no position. Tests: existing long FIFO; short open+cover pnl sign; snapshot short does not raise SHORT_POSITION; close without position blocked orders_sent=0. LIVE false.
Arquivos: src/v4_realized_ledger.py, src/v4_fill_position_check.py, src/v4_broker_snapshot.py, src/c2_demo_ingest.py, src/panel_ops_data.py, tests/test_v4_realized_ledger.py, tests/test_v4_fill_position_check.py, tests/test_v4_broker_snapshot.py
reuse_targets:
  - component: src/v4_realized_ledger.py calculate
    reuse_as: extend
    convergence_check: rg "short|cover|SHORT_OR_MISSING" src/v4_realized_ledger.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-live-ledger
        target: src/v4_realized_ledger.py
        check: rg "LIVE_TRADING_ENABLED" src/v4_realized_ledger.py
        pass_condition: exit 0
Cenários de teste: long FIFO parity; short cover; snapshot short accepted; no-position close blocked.

---

### Task N91.6 — Transformar previsão para baixo em candidato de venda

**Entrega:** Previsão apontando para baixo vira candidato SHORT com stop na faixa de cima e alvo no ponto previsto, só enfileirado se o interruptor e os critérios de sempre estiverem ligados.  
**Como conferir:** Direção para cima continua compra; para baixo, venda; interruptor desligado → zero arquivo novo na fila.  
**Por quê:** A varredura já calcula `down` e hoje descarta como «não é alta».

**Detalhe técnico**

**Estado atual**: `candidates` eligible only `direction==up`. `_ticket_prices` requires `target > entry > stop`. `_build_ticket_body` `side: buy`.  
**Estado desejado**: `up` → long candidate (unchanged geometry: stop=min q10, target=point_end). `down` → short candidate: entry=last_close, stop=max(q90) **above** entry, target=point_end **below** entry; if geometry fails → not eligible `INVALID_SHORT_GEOMETRY`. Eligibility still requires operator criteria + `signal_source_on` for enqueue. `size_with_upstream` uses N91.4 short sizer for sell. Idempotency `tfm-{SYM}-{day}-h{horizon}-S` vs `-L` so long/short same day do not collide. Enqueue still `enqueue_pending` + HMAC. Toggle off → 0 writes.

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: TimesFM down → short candidate → same TV queue when toggle+criteria+size ok.
Objetivo: extend candidates, _ticket_prices, _build_ticket_body, size_with_upstream. Do not import process_after_gate_b. Keep strategy_key=signal_copy. Tests: up path unchanged; down eligible with sell geometry; toggle off 0 enqueue; original size_trade not called for sell. LIVE false.
Arquivos: src/timesfm_scan.py, tests/test_timesfm_scan.py, tests/test_timesfm_enqueue.py
reuse_targets:
  - component: src/c2_demo_ingest.py enqueue_pending
    reuse_as: call
    convergence_check: rg "enqueue_pending" src/timesfm_scan.py
  - component: src/short_size.py
    reuse_as: call
    convergence_check: rg "size_short_trade|short_size" src/timesfm_scan.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-process-after-in-timesfm
        target: src/timesfm_scan.py
        check: rg "process_after_gate_b" src/timesfm_scan.py src/timesfm_series.py src/timesfm_context.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: up long parity; down short ticket; toggle off 0 writes.

---

### Task N91.7 — Adiar até a abertura, reavaliar e reemitir o sinal

**Entrega:** Com a bolsa fechada o sinal não vai à corretora; na abertura cada item adiado é revisto com preço fresco e ou entra pelo caminho de sempre ou é descartado com motivo.  
**Como conferir:** Relógio fechado → nenhuma ordem enviada à corretora (nem entrada nem fechamento Collective2); na abertura, setup de entrada estourado some da fila com motivo; entrada intacta vira sinal novo; fechamento STC/BTC ainda é enviado se a posição existir.  
**Por quê:** Operador: executar em tempo real; se mostrou chamada, revisar quando abrir; **não** pendurar ordem com bolsa fechada.

**Detalhe técnico**

**Estado atual**: webhook ingest rejects `OUTSIDE_SESSION`. `evaluate_signed_signal` → `OUTSIDE_SESSION` reject. Worker always `process_after_gate_b` after validate. TTL 30–60 s. Worker loop 30 s. No `/v2/clock`.  
**Estado desejado**: `src/market_defer.py`. `is_us_regular_open(now)` uses `gate_b_session.within_regular_session` (`original.entry.session`) on the existing **30 s** worker poll. Optional `/v2/clock` `is_open` if already allowlisted — **do not depend on `next_open`**. **No extended hours.** Crypto not deferred (out of sprint).  
Ingest (webhook + C2 enqueue) **always queues** 24h. Worker `process_one` after validate success, **before** Gate B broker path: if US_EQUITY and not open → write deferred store under reports (`webhooks/deferred/*.json`) with original payload + `deferred_at` + `defer_reason=MARKET_CLOSED` + `kind=entry|close`; journal `DEFERRED_UNTIL_OPEN`; `orders_sent=0`; **do not** call `process_after_gate_b`; **do not** POST broker (injectable broker_post assert 0). **C2 STC/BTC closes are deferred the same way as entries.**  
At start of each worker `--once` when open: for each deferred file:
- **Entry:** (1) fresh last complete bar via `timesfm_series.closes_for` / `v4_equity_feed` (no new Alpaca data host), (2) TimesFM rows: refresh snapshot row or re-run `forecast_many` for that symbol if checkpoint on — on UNAVAILABLE discard `FORECAST_UNAVAILABLE`, (3) geometry: long last<=stop or last>=target discard; short last>=stop or last<=target discard (`STOP_HIT` / `TARGET_ALREADY_HIT`), (4) re-size (long original / short lab), (5) **new** `signal_id` `{old}-open-{yyyymmddHHMM}`, new `sent_at`, ttl 30, `sign()`, enqueue pending, delete deferred, record `released` or `discarded`+reason. Never reuse expired HMAC.
- **Close (STC/BTC):** re-evaluate = **if the paper position still exists, still submit the close** (closing reduces risk; do not require the original entry geometry to remain valid). If no position → `NO_POSITION_TO_CLOSE` / discard. Re-issue close ticket with new `signal_id`/`sent_at`/HMAC like entries.
Do not treat `OUTSIDE_SESSION` as a silent pass at ingest; defer is a **worker** status, not Gate B `paper_allowed`. B3 session unchanged this sprint (no B3 deferral requirement).

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: defer-until-open store; re-issue at open; never broker when closed; C2 closes deferred too.
Objetivo: market_defer.py + tradingview_worker.process_one + existing tv-worker loop (30s) — no third supervisor, **no next_open**. Open check = `original.entry.session` via `within_regular_session` (optional clock `is_open` only). Tests: closed → 0 broker POST (entry and STC/BTC close); open + stale **entry** geometry discarded; open + valid entry → new signal_id in pending; open + close + position exists → submit close even if entry geometry would fail; open + close + no position → discard NO_POSITION_TO_CLOSE; old deferred payload would EXPIRED_OR_FUTURE_SIGNAL if submitted as-is. Unittest fake session/feed. LIVE false. No extended hours flag.
Arquivos: src/market_defer.py, src/tradingview_worker.py, src/gate_b_session.py, src/c2_demo_ingest.py, scripts/run.sh, tests/test_market_defer.py, tests/test_tradingview_worker.py
reuse_targets:
  - component: src/gate_b_session.py within_regular_session
    reuse_as: call
    note: 30s poll; do not call next_open
    convergence_check: rg "within_regular_session|entry.session" src/market_defer.py src/gate_b_session.py && (rg "next_open" src/market_defer.py src/tradingview_worker.py; test $? -ne 0)
  - component: src/signal_copy.py sign
    reuse_as: call
    convergence_check: rg "sign\(" src/market_defer.py
  - component: src/paper_gateway_queue.py process_after_gate_b
    reuse_as: call
    note: only after open re-issue reaches worker pending; never from timesfm_* 
    convergence_check: rg "process_after_gate_b" src/tradingview_worker.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-broker-when-closed
        target: src/market_defer.py
        check: rg "paper-api.alpaca|/v2/orders" src/market_defer.py; test $? -ne 0
        pass_condition: no broker URLs in defer module
  - class: caller-level
    convergence_check: PYTHONPATH=src python3 -m unittest tests.test_tradingview_worker tests.test_market_defer
Cenários de teste: closed 0 POST (entry+close); open discard invalidated entry; open re-issue new id; open close-with-position submits; open close-without-position discards; TTL not widened; rg next_open absent in defer/worker.

---

### Task N91.8 — Mostrar LONG ou SHORT e a lista aguardando abertura

**Entrega:** Sinais e Ordens mostram o lado por extenso; a lista «aguardando abertura» traz motivo e o que aconteceu quando abriu.  
**Como conferir:** Abrir Sinais — candidato de venda diz SHORT; item adiado aparece separado; depois da abertura, desfecho visível sem inventar fill.  
**Por quê:** Sem isso você não vê se o laboratório adiou ou se a corretora recusou.

**Detalhe técnico**

**Estado atual**: HTML prints raw `side` (`buy`). TimesFM candidates in panel from snapshot. No deferred list.  
**Estado desejado**: Map buy→LONG, sell→SHORT in Sinais + Ordens (open + history). New panel block «Aguardando abertura» from deferred store: symbol, side, reason, deferred_at, outcome (`pending` / `released` / `discarded` + reason). GET must not infer TimesFM or hit broker. No PATCH that places orders. Update OPERATOR-PANEL-MAP in this sprint only if that doc already maps Sinais/Ordens (keep honest).

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: panel LONG/SHORT + deferred list.
Objetivo: panel_ops_data load_deferred_signals; panel_ops_html labels. Tests in test_panel_ops: buy→LONG, sell→SHORT, deferred row renders aguardando abertura, discarded reason shown. GET orders_sent=0. LIVE false.
Arquivos: src/panel_ops_data.py, src/panel_ops_html.py, docs/OPERATOR-PANEL-MAP.md, tests/test_panel_ops.py
reuse_targets:
  - component: src/panel_ops_data.py load_panel_timesfm
    reuse_as: extend
    convergence_check: rg "aguardando|SHORT|deferred" src/panel_ops_data.py src/panel_ops_html.py
guardrail_contract:
  - class: secrets
    guardrails:
      - id: no-secrets-html
        target: src/panel_ops_html.py
        check: rg "HF_TOKEN|sk_live|ALPACA_SECRET" src/panel_ops_html.py; test $? -ne 0
        pass_condition: no matches
Cenários de teste: LONG/SHORT labels; deferred list; GET no broker.

---

### Task N91.9 — Fechar a bateria de testes e o checklist de um rebuild

**Entrega:** Prova de que compra não regressou, venda é simétrica, adiamento não chama corretora, lista S&P carrega, e um único checklist de nomes de variável.  
**Como conferir:** A bateria de testes listada abaixo verde (ou pulo honesto se o skill original faltar nesta frente); homologação ganha uma linha N91 sem pretender fill.  
**Por quê:** Pacote único urgente só fecha com evidência, não com HTTP 200.

**Detalhe técnico**

P (tests + docs). No new product behaviour. Document unittest runner (`pytest` unavailable in this environment). Append `docs/HOMOLOGATION.md` + `docs/TEST-EVIDENCE.md` with **what actually ran**. Deploy checklist env **names only** (section below).

**executor_prompt**:
### Quality Brief (Sprint N91)
{paste Technical Brief}

Melhoria: regression battery + one-rebuild checklist.
Objetivo: run the unittest list in this task (explicit modules + `unittest discover -s tests`) with `UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill` and `PYTHONPATH=src`. Record skip vs fail honestly. Confirm `git merge-base --is-ancestor c27904b HEAD`. Confirm `rg next_open src/market_defer.py src/tradingview_worker.py` non-zero. LIVE false. No fill claim.
Arquivos: docs/HOMOLOGATION.md, docs/TEST-EVIDENCE.md, tests/test_tradingview_worker.py (create if missing)

**Acceptance (must run / skip honestly):**

```text
UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill \
PYTHONPATH=src python3 -m unittest \
  tests.test_signal_copy \
  tests.test_gate_b_risk \
  tests.test_gate_b_session \
  tests.test_c2_demo_ingest \
  tests.test_v4_broker_snapshot \
  tests.test_portfolio_risk_v4 \
  tests.test_signal_paper_runner \
  tests.test_paper_gateway \
  tests.test_v4_realized_ledger \
  tests.test_v4_fill_position_check \
  tests.test_timesfm_scan \
  tests.test_timesfm_series \
  tests.test_sp500_universe \
  tests.test_short_size \
  tests.test_market_defer \
  tests.test_tradingview_worker \
  tests.test_tradingview_webhook \
  tests.test_panel_ops
```

If `tests.test_tradingview_worker` does not exist yet, **create it** in N91.7/N91.9 (webhook tests already exist: `tests/test_tradingview_webhook.py`).

Then full discovery with vendor pin:

```text
UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill \
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Empty front `vendor/` is expected; host `UPSTREAM_DIR` supplies the pin. Skip original-calling tests only via `_vendor_ready()`. Do not claim fill. LIVE false. Include this exact list in the N91.9 `executor_prompt`.

---

## Riscos (topo)

1. **Aluguel / short squeeze:** papel paper ainda pode recusar (não shortable / não ETB / `shorting_enabled` falso) — fail-closed; perda de venda a descoberto é teoricamente ilimitada mesmo com stop.
2. **Overtrading com ~500 nomes:** interruptor TimesFM continua **desligado** por padrão; teto de 3 posições e critérios vazios = zero fila; mesmo assim varredura CPU/RAM sobe.
3. **Banimento Yahoo:** 500 charts/ciclo; cache+pausa+abort em 429; série ausente ≠ preço inventado.
4. **CPU/RAM TimesFM:** um `forecast_many` de ~500 séries no torch CPU; teto 450 s; timeout → UNAVAILABLE; primeira carga de pesos já pesada (N90).
5. **Corrida TTL vs trabalhador (30 s vs 30 s):** ingest e worker no mesmo laço; adiamento precisa gravar **antes** do expire; reemissão na abertura é sinal **novo**.
6. **Frente sem N90:** N91.0 exige `git merge-base --is-ancestor c27904b HEAD` antes de código.

## Decisões do operador (travadas vs abertas)

**Travadas**

- Lista S&P estática versionada no repo; revisão periódica (cadência ainda aberta).
- Venda espelha tetos da compra (R$ 50 / R$ 5.000 / fx).
- Stop da venda acima; alvo abaixo.
- Sinal 24 h (webhook **enfileira** fora de sessão; trabalhador adia); **não** submeter com bolsa fechada; reavaliar na abertura; sem ordem pendurada.
- Fechamentos C2 (STC/BTC) também adiados; na abertura, enviar o close se a posição existir.
- Reemitir (novo id/hora/assinatura), não alargar TTL. **Não** usar `next_open`.
- Classes de ação com ponto (`BRK.B`) canônicas; Yahoo `BRK-B`; helper único.
- Sem horário estendido; sem cripto nesta sprint.
- Skill intocado; sizer curto = lacuna documentada.
- `LIVE_TRADING_ENABLED=false`.
- Um pacote, um deploy, dois serviços.

**Ainda abertas (não bloqueiam o plano se o execute usar o derivado)**

1. **Cadência de revisão da lista S&P** — trimestral vs reconstituição do índice. Execute grava a data; não agenda sozinho.
2. **Sobrescrever o teto de inferência** — plano deriva 450 s; você pode setar `TIMESFM_INFER_TIMEOUT_SEC`.
3. **Pausa Yahoo 100 ms** — derivada; se o provedor banir, subir a pausa é ops (mesmo nome de env se quiserem `YAHOO_FETCH_PAUSE_MS` — só criar se precisar no execute, não é limiar de trade).

Não é decisão aberta: ligar a fonte TimesFM (continua desligada até você armar no painel).

---

## Checklist de deploy (um rebuild — nomes só)

Serviços: `trading-lab` e `trading-lab-webhook` (mesma imagem). **Não** criar app.

| Nome | Função |
|------|--------|
| `LIVE_TRADING_ENABLED` | permanece `false` |
| `TIMESFM_ENABLED` | já N90 — varredura |
| `TIMESFM_CHECKPOINT` | já N90 |
| `TIMESFM_HORIZON` | opcional |
| `TIMESFM_INFER_TIMEOUT_SEC` | teto CPU (derivado 450 se vazio) |
| `TIMESFM_SCAN_INTERVAL_SEC` | cadência (default 900) |
| `TIMESFM_SCAN_AUTOSTART` | loop no supervisor |
| `TV_WORKER_INTERVAL_SEC` | default 30 — laço de abertura |
| `HF_HOME` | cache dos pesos |
| `DASHBOARD_ROOT` | relatórios + deferred + cache de velas |
| `TV_QUEUE_DIR` | fila pendente (não é o depósito adiado) |
| `USD_BRL_REFERENCE` | fx da validação |
| `SIGNAL_COPY_SECRET` | HMAC (não imprimir valor) |
| `ALPACA_PAPER_TRADE` | paper |
| `ALPACA_BASE_URL` | host paper já validado |
| `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` | nomes só — nunca valores |
| `LEDGER_DATABASE_URL` | livro |
| `UPSTREAM_DIR` / `UPSTREAM_COMMIT` | pino skill |

**Não** criar env que dimensione ordem. Interruptor TimesFM fonte + critérios = painel/ledger como N90.  
Pós-rebuild (você): migrate se houver; conferir lista S&P no painel/universo; com bolsa fechada um sinal de teste **não** aparece na corretora; na abertura, ou ordem paper pelo caminho antigo ou descarte com motivo. HTTP 200 / fila / `PAPER_GATEWAY_QUEUE_ONLY` **não** é fill.

---

## Contratos afetados

- Sinal: `side=sell` US_EQUITY; geometria short; `preflight.side` deixa de ser sempre buy; símbolo `[A-Z]{1,5}(\.[A-Z])?`.
- Webhook TV: aceita `sell`; **não** recusa `OUTSIDE_SESSION` no ingest (enfileira).
- Collective2 ingest: mapa Action/BuySell/Side; saídas STC/BTC não são entrada nova; pontos no ticker preservados.
- Livro de intenção paper: `side` `short` em entrada sell (não `'long'` hardcoded).
- Alpaca paper GET: `/v2/assets/{symbol}` na allowlist (símbolo canônico com ponto); `/v2/clock` opcional só `is_open`; POST `/v2/orders` com `side=sell` só após portões e mercado aberto.
- Depósito adiado: JSON no volume de relatórios (não corretora); inclui closes C2.
- Painel: rótulos LONG/SHORT; bloco aguardando abertura.
- Sem chave nova no catálogo; sem contrato cross-repo.
- `bom_ref`: BOM-2, BOM-3, BOM-4.

## Assumido

- ID N91 livre (ROADMAP sem bloco N91; sessão N90). Pai confirma ao inserir ROADMAP.
- ISSUES preview não gravado neste arquivo (pedido: somente o briefing).
- Verificador: `auditor_subagent_id: N91.plan-verifier`, evidência `docs/.briefs/N91.plan-verifier.md` (12 findings, PASS_WITH_FIXES aplicados neste briefing).
- Cadência de revisão S&P e override do teto de inferência não mudam arquivos sozinhas.
- N91.0 confirma `git merge-base --is-ancestor c27904b HEAD` (a frente já deve conter o merge).

## Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `AGENTS.md` | Git First; NO_TRADE |
| `ENGINEERING_RULES.md` | REUSE FIRST; `src/original.py` |
| `.cursor/rules/10-general.mdc` | sem terceiro EasyPanel; LIVE false |
| `.cursor/rules/20-backend-python.mdc` | só paper-gateway fala com corretora |
| `.cursor/rules/40-markets.mdc` | Alpaca não é B3/FOREX; LIVE false |
| `.cursor/rules/60-testing.mdc` | assertar recusa; sem corretora live no teste |
| `docs/N90-TIMESFM.md` | scan 900 s; `max_symbols`; env names |
| `docs/.briefs/N90-TIMESFM-STRATEGIES.plan.md` | formato legível; um rebuild |
| `docs/VENDOR-PIN.md` | SHA `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `docs/PROJECT-BRIEF.md` | Plano de Montagem BOM-2/3/4; LONG e SHORT |
| `config/universe.json` | AAPL, MSFT, BBAS3, BBDC4, ITUB4, BTCBRL, ETHBRL, EURUSD |
| `src/signal_copy.py` | `LONG_US_EQUITY_ONLY`; `preflight` `side:'buy'`; TTL 1–60; caps 50/5000; regex sem ponto |
| `src/c2_signal_feed.py` | `Action`,`BuySell`,`Side` na allowlist |
| `src/c2_demo_ingest.py` | `side: 'buy'`; `replace('.', '')` |
| `src/tradingview_webhook.py` | `side!='buy'`; `OUTSIDE_SESSION` no ingest |
| `src/gate_b_risk.py` | `allow_short: False`; `min_reward_risk: 2.0`; `side: 'buy'` no colchete |
| `src/gate_b_session.py` | `original.entry.session` |
| `src/paper_audit.py` | GET allowlist; `SHORT_POSITION_FOUND` |
| `src/paper_gateway.py` | `ONLY_LONG_US_EQUITY_PAPER_SUPPORTED`; R:R só long |
| `src/paper_gateway_queue.py` | persist `side: 'long'` |
| `src/signal_paper_runner.py` | `make_order` e candidato ~L155 `side:'buy'` |
| `tests/test_tradingview_webhook.py` | `test_invalid_direction`; `test_outside_session_weekend` |
| `src/timesfm_scan.py` | `direction != up`; `size_trade` buy; intervalo 900 |
| `src/timesfm_series.py` | `fetch_public_candles` 1h/1mo |
| `src/timesfm_context.py` | `forecast_many` lote |
| `src/tradingview_worker.py` | validate → Gate B → `process_after_gate_b` |
| `src/portfolio_risk_v4.py` | `LONG_ONLY` |
| `src/v4_realized_ledger.py` | `SHORT_OR_MISSING_BUY_HISTORY` |
| `src/v4_fill_position_check.py` | `SHORT_POSITION_NOT_SUPPORTED` |
| `src/v4_broker_snapshot.py` | `SHORT_POSITION` |
| `src/original.py` | `size_trade`, `bracket_order`, `check`, `session` |
| `scripts/v4_ops_main.sh` | TimesFM 900 s; tv-worker 30 s |
| `docs/proposals/N58-collective2-api4-search.md` | API4 general; sem enum Action |

## Gate da sprint

Unittest N91.9 verde: paridade long; short simétrico; adiamento 0 POST com fechado; descarte na abertura; lista S&P carrega e respeita teto; vendor intocado; LIVE false; um rebuild. Sem fill inventado.

## Próximo passo (pai)

1. Correções PASS_WITH_FIXES aplicadas neste arquivo.  
2. PASS → bloco `## Sprint N91` no ROADMAP e `/pmo sprint`.  
3. EXECUTE: N91.0 `git merge-base --is-ancestor c27904b HEAD` **antes** de código de produto.
