# Release MASTER-OPERAR (pacote único)

> `LIVE_TRADING_ENABLED=false` · uma build EasyPanel · 2026-12-03

## Incluído neste pacote

| Entrega | Descrição |
|---------|-----------|
| N65 | Laço `c2-demo-ingest` → `tv-worker` (já em main) |
| N77 | Toggle **Operação demo** Central + Sinais |
| Feed C2 | Orçamento configurável `C2_CLOSED_TRADES_COLLECT_BUDGET_SEC` (default **45s**); ids **adotados primeiro** no collect |
| Active orders | `c2-active-feed` no v4-ops (poll ids paper copy ~120s) |
| Telemetria | Último ciclo laço demo visível na aba **Sinais** |

## Operador

1. **Ligar operação demo** no painel.
2. Opcional EasyPanel: `C2_CLOSED_TRADES_COLLECT_BUDGET_SEC=60` se `time_budget` persistir.
3. **Um Deploy** após merge deste pacote — não precisa deploy por micro-PR.

## Pacote MASTER-FINAL (N79)

- Cache contagem raw C2 (`scandir` + mtime)
- `/sinais` paint **lean** (sem TimesFM no primeiro paint)
- Auditoria SSR cap 40 linhas
- `docs/PLATFORM-FINALIZED.md`

## Fora do pacote

- ISS-025 (busca TV)
- Conta real / `LIVE_TRADING_ENABLED=true`
- Auditoria performance multi-tenant (outros produtos)