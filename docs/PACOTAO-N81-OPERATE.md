# PACOTÃO N81 — Operar + visibilidade (pós-épico)

> Um Deploy · `LIVE_TRADING_ENABLED=false`

## Conteúdo

1. **Idempotência** `c2-demo-ingest` — não duplica `signal_id` na fila (`ALREADY_QUEUED`)
2. **Orçamento C2** default **60s**; banner mostra `C2_CLOSED_TRADES_COLLECT_BUDGET_SEC` quando definido
3. **Versão do painel** — `APP_GIT_SHA` **ou** env EasyPanel `APP_GIT_SHA=<commit>` **ou** arquivo `reports/intelligence/deploy_git_sha.txt`
4. **Saúde** — semáforo Central inclui componente `c2_demo_ingest`
5. **Central** — mesma linha do laço demo que Sinais

## EasyPanel (recomendado num único deploy)

```env
APP_GIT_SHA=2ab5c6d
C2_CLOSED_TRADES_COLLECT_BUDGET_SEC=90
```

## Fora do PACOTÃO

- ISS-025 API TV
- Live trading