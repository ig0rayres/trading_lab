# PACOTÃO N85 — Plataforma demo FINALIZADA (selo)

> Um Deploy · `LIVE_TRADING_ENABLED=false` · homolog operador **2026-12-04** `051895a`

## Selo operacional

Todos os critérios de `docs/PLATFORM-FINALIZED.md` **OK** no escopo demo/paper:

| # | Critério | Evidência |
|---|----------|-----------|
| 1 | Login + Feed | Prints operador |
| 2 | Pérola + adoção | Feed pérola |
| 3 | Demo ligada | Faixa verde |
| 4 | Laço C2 | Linha N65 OK |
| 5 | Refresh | `sources_ok` + parcial esperado |
| 6 | Paper | Central: `ledger queued_intent` + fills; Ordens |

## Entregas código N85

1. Login → **`/sinais`** (pérola primeiro)
2. Copy pérola: **centro da plataforma** (título + nav)
3. Linha épico atualizada (#100–#108 finalizada)
4. Docs + `TEST-EVIDENCE` stamp

## Fora do selo (backlog explícito)

- ISS-025 busca TradingView marketplace
- Live / conta real
- `no_adopted_c2_ids` quando só há adoção **Prodígio** (laço C2 exige id **Collective2** aprovado)

## Deploy

```env
APP_GIT_SHA=<commit pós-merge N85>
```