# PACOTÃO N88 — C2 active feed HTTPError → snapshot no disco

## Problema (logs operador)

`c2-active-feed` com `HTTPError` (ex. chave demo / 403) **não gravava** `active-orders-latest.json` → laço `no_active_orders_report`.

## Correção

Em falha HTTP/rede: grava stub com `note: C2_API_HTTP_<code>`; pérola mostra instantâneo; ingest propaga nota honesta.

## Operador

- `DASHBOARD_ROOT=/app/reports` ok
- **403** = chave C2 sem acesso às estratégias adotadas — troca chave ou assinatura C2; não é bug pérola
- Pode remover `APP_GIT_SHA` do EasyPanel (opcional)