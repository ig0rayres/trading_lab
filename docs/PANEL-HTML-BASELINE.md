# Panel SSR HTML baseline (N71.0)

> `LIVE_TRADING_ENABLED=false` · medido em frente `sinais-raw-path` · commit `7a79336` (#96)

Baseline **empty bundle** (shell RoboQuant + CSS inline; sem dados de ledger).

| Rota | Função | Bytes (UTF-8) | Linhas | Regressão |
|------|--------|---------------|--------|-----------|
| `/central` | `render_central_page` | 15 531 | 152 | `tests/test_panel_html_baseline.py` |
| `/sinais` | `render_signals_page` | 20 488 | 223 | idem |
| `/performance` | `render_performance_page` | 14 440 | 145 | idem |
| `/backtest` | `render_backtest_page` | 16 271 | 188 | idem |

**Teto de CI:** +25% sobre bytes baseline por rota (atualizar esta tabela e `_BASELINE_BYTES` se crescimento for intencional).

## Alvo N71.1 (hipóteses — não implementado)

1. `/sinais` é o maior payload — candidato a lazy/details já parcialmente em `sinais-more-details` (N70).
2. CSS compartilhado duplicado por página — possível extrair só com medida pós-refactor.
3. Nenhum patch sem novo baseline documentado.