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

1. **N70.1** — **Feito:** pérola → `<details id="sinais-more-details">` com sub-seções aninhadas.
2. **N70.2** — **Feito:** cap SSR (audit/inventário/pool/C2/história) com nota honesta; lista completa em `GET /api/signals`.

## Fora de N70

- Menu global RoboQuant → **N73**
- Backtest → **N74**

## Aceite

- pytest `test_panel_ops.py` verde
- Operador: abertura `/sinais` perceptível após deploy (N70.3 + homolog)