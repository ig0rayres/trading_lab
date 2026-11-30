# N70.0 — Inventário hero Sinais × performance

> Sprint **N70** · 2026-11-30 · `LIVE_TRADING_ENABLED=false`

## Alvo (N63 + N69)

| Camada | Comportamento esperado | Estado pós-N69 |
|--------|------------------------|----------------|
| Pérola (hero) | ≤10 linhas; Inbox pérola; métricas por linha | OK — `build_preapproval_queue` + cap |
| Prodígio &lt;6m | Subbloco na pérola, não lista gigante | OK — nota + subset |
| Secundários | `<details>` fechados | Parcial — **ainda montam HTML completo no SSR** |

## Gargalo atual

`render_signals_page` sempre chama:

- `_signals_operating_section_html`
- `_signals_inventory_html`
- `_signals_collective2_section_html`
- `_signals_prodigy_pool_html`
- `_signals_adoption_html`
- `_signals_audit_section_html` (**signals[]** inteiro)

Mesmo recolhidos, o servidor gera todas as `<tr>` antes do primeiro byte — risco TTFB/payload em ambientes com inventário grande.

## Plano N70.1–N70.2

1. **N70.1** — Ordem visual: pérola → Prodígio jovem → um `<details>` “Mais sinais e auditoria” agrupando o restante (ISS-022 parcial).
2. **N70.2** — Placeholder leve nos `<details>` fechados (contagem + link “carregar” via endpoint existente ou lazy fragment) **ou** omitir linhas além de N nas seções pesadas até `open`.

## Fora de N70

- Menu global RoboQuant → **N73**
- Backtest → **N74**

## Aceite

- pytest `test_panel_ops.py` verde
- Operador: abertura `/sinais` perceptível após deploy (N70.3 + homolog)