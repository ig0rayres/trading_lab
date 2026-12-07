# Sprint N91 — operador (S&P 500, compra/venda, adiamento até abertura)

> Paper apenas · `LIVE_TRADING_ENABLED=false` · um rebuild (`trading-lab` + `trading-lab-webhook`)

## O que mudou

- Universo EUA alimentado pela lista versionada `config/sp500.json` (`as_of`, fonte, símbolos reais).
- Sinais US `buy` (LONG) e `sell` (SHORT) com mesmos tetos: risco R$ 50 e nocional R$ 5.000 (via `USD_BRL_REFERENCE`).
- Geometria SHORT: stop **acima** da entrada, alvo **abaixo**; checagem de ativo vendável (`shortable` + `easy_to_borrow`) antes do POST paper.
- Webhook enfileira 24 h; com pregão US fechado o **tv-worker adia** (não chama Gate B nem corretora).
- Na abertura, sinais adiados são reavaliados com preço fresco, redimensionados se necessário e **reemitidos** (`signal_id` com sufixo `-r<epoch>`, novo `sent_at`, nova assinatura HMAC). TTL **não** é relaxado.
- TimesFM: previsão `down` vira candidato SHORT (mesmos critérios de movimento/faixa, usando valor absoluto do movimento).
- Painel: lado LONG/SHORT; bloco «Aguardando abertura» com motivo e último descarte.

## Lista S&P — revisão trimestral

1. Conferir constituintes em fonte pública (ex. tabela Wikipedia «List of S&P 500 companies»).
2. Atualizar `config/sp500.json`: `as_of`, `source`, `source_retrieved_at`, lista `symbols` (não inventar ticker).
3. Validar `BRK.B` com ponto; Yahoo usa `BRK-B` internamente.
4. Rodar testes `tests.test_sp500_universe` após atualização.
5. Um rebuild dos dois serviços (mesma imagem).

## Venda a descoberto (paper Alpaca)

- Conta paper com **margin/shorting** habilitado na Alpaca.
- Variáveis (nomes apenas): `ALPACA_PAPER_TRADE`, `ALPACA_BASE_URL`, `ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, `PAPER_SHORT_ENABLED` (informativo em auditoria).
- Sem ativo vendável / sem ETB / falha no GET `/v2/assets/{symbol}` → bloqueio fail-closed, `orders_sent=0`.

## Adiamento até abertura

- Depósito: `DASHBOARD_ROOT/webhooks/deferred/*.json` (não é fila da corretora).
- Descartes: `DASHBOARD_ROOT/webhooks/deferred_discarded/` com motivo (`STOP_BREACHED`, `TARGET_ALREADY_HIT`, `PRICE_UNAVAILABLE`, etc.).
- Fechamentos C2 (STC/BTC) seguem a mesma regra de adiamento; na abertura, close só segue se a posição paper existir.
- Relógio: `gate_b_session` (NYSE) ou `/v2/clock` (`is_open` apenas) quando credenciais paper estão configuradas.

## Checklist de um rebuild

| Variável | Função |
|----------|--------|
| `LIVE_TRADING_ENABLED` | permanece `false` |
| `TIMESFM_ENABLED` / `TIMESFM_CHECKPOINT` | varredura N90 |
| `TIMESFM_SCAN_INTERVAL_SEC` | default 900 |
| `TIMESFM_INFER_TIMEOUT_SEC` | teto CPU (derivado 450 s) |
| `TV_WORKER_INTERVAL_SEC` | default 30 — laço de abertura |
| `DASHBOARD_ROOT` | relatórios + deferred |
| `TV_QUEUE_DIR` | fila pendente assinada |
| `USD_BRL_REFERENCE` | FX da validação |
| `SIGNAL_COPY_SECRET` | HMAC dos sinais |
| `ALPACA_*` | paper only |
| `UPSTREAM_DIR` / `UPSTREAM_COMMIT` | pino skill `3d0f4ef…` |

Pós-deploy: com bolsa fechada, sinal de teste não deve aparecer na corretora; na abertura, nova ordem pelo fluxo antigo ou descarte visível no painel. HTTP 200 / fila **não** é fill.