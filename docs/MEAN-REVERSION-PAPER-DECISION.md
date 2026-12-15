# Promoção das famílias nativas a paper limitado (N100.9 / N100.6–N100.7)

Autorização do operador: **2026-12-15**, pacote N100, com este desenho:

1. `momentum`, `ta_barato` e `mean_reversion` saem de `UPSTREAM_FORMULA_BLOCKED_KEYS` / `NEVER_PAPER_KEYS` (conjuntos vazios desde N100.6);
2. a fase padrão em **instalação nova** passa a ser `paper_limited` para as três chaves;
3. os tickets saem com `strategy_key` próprio (`momentum`, `ta_barato`, `mean_reversion`);
4. a fase em produção só muda quando o operador usa o seletor em **Estratégias** (ou SQL de emergência);
5. o envio real continua atrás das chaves PAPER_*, que seguem desligadas no código.

`LIVE_TRADING_ENABLED` continua false. Este documento não é evidência de fill nem de edge. **Não há replay validado** para nenhuma das três famílias neste pacote; paper limitado serve para **observar** comportamento na conta demo, não para provar vantagem.

## Decisões travadas (2026-12-15)

| ID | Conteúdo |
|----|----------|
| D-MOM | Compra: fechamento acima do máximo dos cinco anteriores e volume acima de 1,5× a média. Stop: fundo ZigZag abaixo da entrada − K×ATR (M=2, K=1). Alvo: entrada + 1,5× risco. Venda: espelho com topo ZigZag e alvo entrada − 1,5× risco. `levels_source`: `lab_momentum`. |
| D-TB | Compra: queda ≥ `DROP_RADAR` e repique já em `market_opportunities.inspect`. Venda: alta ≥ `DROP_RADAR` a partir do vale e rejeição espelhada. Stop/alvo: `compose_structural_levels`. `event_reviewed` fica false no produtor; catalisador não bloqueia o ticket (D-TB-FLAGS). |
| D-MR | Compra: tag upstream `oversold_bounce` (`find_setups`). Venda: RSI da véspera > 70 e fechamento para baixo. Estrutura horária via `compose_structural_levels`. Varredura diária só em `US_EQUITY` (`daily_closes` descarta o dia aberto). |
| D-TB-FLAGS | Bloqueiam ticket: `QUALITY_UNVERIFIED`, `VOLATILITY_UNAVAILABLE`, `REVERSAL_UNCONFIRMED`, `DROP_BELOW_RADAR_THRESHOLD`. `CATALYST_NOT_REVIEWED` **não** bloqueia. |
| Liga/desliga | Fase no painel. Produtores varrem sempre; Gate B + `structure_queue_enabled` decidem fila. Sem flag nova por família. |
| Mercado | Venda enfileirada só em `US_EQUITY`, sujeita a `shorting_enabled` na conta paper. B3 e cripto: só compra no corredor; venda → `INVALID_TICKET`. |

### `quality_verified` (Tá Barato)

Definição **exata no código** (`src/timesfm_series.py`, `quality_verified_from_feed_bars`):

- Barras horárias completas do fetch público (`v4_equity_feed` para US; Tá Barato no produtor nativo só `US_EQUITY`), com OHLC validado e **barra em curso excluída** pelo parser;
- pelo menos seis barras com `complete: True`;
- **não** é verificação cruzada entre fontes;
- **não** há checagem de staleness no flag — apenas integridade da série devolvida pelo fetch;
- o envio (`--submit`) continua sujeito à janela de sessão existente (`gate_b_session`) e ao snapshot gravado no intervalo do radar.

### Cadência do laço nativo

- **Coleta** (rede): supervisor do radar do dia, intervalo `DAY_RADAR_INTERVAL_SEC` (default 900 s), comando `native-strategies` sem `--submit`.
- **Enfileiramento**: worker TV, intervalo `TV_WORKER_INTERVAL_SEC` (default 30 s), `native-strategies --submit` lê o snapshot em `intelligence/native_strategy_opportunities.json` (descarta snapshot mais velho que **2×** `DAY_RADAR_INTERVAL_SEC`, mesma regra do TimesFM).
- **Universo**: **momentum** = candidatos `DAY_SYMBOLS` do radar do dia (intraday NY); **Tá Barato** e **mean reversion** = `timesfm_scan.universe(root)` com cap `max_symbols` — nas três famílias o enqueue/paper usa **somente `US_EQUITY`**.
- **Critérios mínimo**: vale só para sinais externos. Decisão do operador em 2026-12-15: momentum, Tá Barato e reversão média são as estratégias que alimentam a votação de critérios, então o ticket nativo (provider `native_strategy`) não passa por `evaluate_signal_criteria` no worker; decide pela fase, Gate B e risco (`tradingview_worker._is_native_strategy_signal`).

## Momentum e Tá Barato (parágrafos operador)

**Momentum (D-MOM):** tickets via `lab.build_momentum_ticket(..., session_day=NY hoje, last_completed_bar_only=True)` chamado em `native_strategy_scan._momentum_opportunities`; universo = candidatos do radar do dia (`DAY_SYMBOLS`). Paper não confirma que o breakout com volume supera custos ou slippage.

**Tá Barato (D-TB):** tickets via `market_opportunities.build_ta_barato_ticket` após `inspect`; universo TimesFM com cap, enqueue só `US_EQUITY`. Shadow registry continua com `orders_sent: 0`; fila paper só com fase + gates.

**Mean reversion (D-MR):** tickets via `mean_reversion.build_mean_reversion_ticket`; universo TimesFM com cap, só `US_EQUITY`.

## Mean reversion — histórico que não se mistura com ORB

`docs/REQUIREMENTS.md` Feature 1 cita média R e profit factor **negativos no replay ORB 1R/2R**. Isso é histórico do **rompimento da abertura**, não desta chave `mean_reversion`. Este dossiê **não** afirma média R nem profit factor para `mean_reversion` — não há replay desta família no repositório.

## O que mudou no código (N100.6–N100.7)

| Peça | Antes | Depois |
|------|-------|--------|
| `NEVER_PAPER_KEYS` | incluía `mean_reversion` | vazio |
| `UPSTREAM_FORMULA_BLOCKED_KEYS` | bloqueava momentum/ta_barato | vazio |
| `DEFAULT_PHASE_BY_KEY` (seed novo) | research/shadow | `paper_limited` nas três chaves nativas |
| Produtor | inexistente | `native_strategy_scan.py` + supervisor 900s/30s |
| Tickets | — | `strategy_key` nativo, assinatura `native_strategy` |

## Passo do operador em produção (depois do deploy)

Conferir fase:

```sql
SELECT strategy_key, phase, updated_at FROM strategy_states
 WHERE strategy_key IN ('momentum','ta_barato','mean_reversion') AND deleted_at IS NULL;
```

Promover (preferir painel **Estratégias** → seletor, trilha em `trigger_changes`):

```sql
UPDATE strategy_states SET phase = 'paper_limited', updated_at = now()
 WHERE strategy_key IN ('momentum','ta_barato','mean_reversion') AND deleted_at IS NULL;
```

Conferir prontidão: seção **Prontidão paper** na mesma página (N100.2) — switches PAPER_*, fila estrutural, snapshot nativo, limite de venda.

## Rollback

Fase (imediato):

```sql
UPDATE strategy_states SET phase = 'shadow', updated_at = now()
 WHERE strategy_key IN ('momentum','ta_barato','mean_reversion') AND deleted_at IS NULL;
```

Código (novo deploy): recolocar chaves em `NEVER_PAPER_KEYS` / `UPSTREAM_FORMULA_BLOCKED_KEYS` e remover/desligar `native-strategies` no supervisor se desejado.

## Validação (repositório, sem rede)

- `tests/test_momentum_ticket.py`, `tests/test_ta_barato_ticket.py`, `tests/test_mean_reversion_signal.py`
- `tests/test_native_strategy_scan.py`
- `tests/test_n99_long_short_symmetry.py` (N100.8)
- `tests/test_strategy_catalog.py` (fases paper das três chaves)

Em produção: com PAPER_* desligados, esperado fila ou preview com `orders_sent = 0`. HTTP 200 ou `QUEUED` **não** é fill.

## Não verificado

- Fases atuais no Postgres de produção.
- Valores reais de PAPER_* no EasyPanel.
- `shorting_enabled` da conta Alpaca paper.
- Edge ou desempenho real das três famílias.