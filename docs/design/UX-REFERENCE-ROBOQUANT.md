# Referência UX — RoboQuant × Trading Lab

> **Campanha:** PLATAFORMA-RESTRUCT · **Planejamento:** 2026-11-30 (operador)  
> **Objetivo:** mesma *lógica de telas e interação* que [RoboQuant](https://roboquant.org/) (Feed → decisão → execução → conta → performance), **adaptada** ao Lab (cópia de sinais de terceiros + paper + gates).  
> **Não é** fork Kotlin nem dependência Maven; **é** mapa de produto/UI.

## Princípio de adaptação

| RoboQuant | Trading Lab (alvo) |
|-----------|-------------------|
| Feed (dados) | **Atualizar candidatos** + coleta C2/TV/Prodígio (`discovery`) |
| Strategy (sinais) | **Inbox pérola** + assinar/adotar (terceiros; catálogo interno em `/estrategias`) |
| Trader / ordens | **Ordens** + laço demo (**N65**) |
| Broker / Account | Paper Alpaca (Gates A/B); live fora |
| Backtest `run(feed, strategy)` | **Pesquisa/backtest** research-only (sem métricas inventadas; fills honestos) |
| Performance / equity | **Performance** + inventário fill-only |
| Jupyter / notebooks | Fora do corte imediato; painel web primeiro |

**Conflito explícito:** operador pediu **inbox de terceiros** como pérola; RoboQuant centra **estratégia própria**. Solução: **duas colunas** no produto — (A) Sinais/pérola, (B) Estratégias/backtest — mesma *navegação* tipo RoboQuant.

## Mapa de telas alvo (paridade UX)

| # | RoboQuant (conceito) | Rota Lab (alvo) | Estado hoje |
|---|----------------------|-----------------|-------------|
| 1 | Overview / run | Central + saúde | parcial (N37) |
| 2 | Feed / data | Sinais — refresh + discovery | N69 |
| 3 | Strategy | Inbox pérola + `/estrategias` | parcial |
| 4 | Broker / account | Paper status + gates | parcial |
| 5 | Backtest run | **Nova:** Backtest (research) | gap |
| 6 | Performance | Performance + histórico | parcial |
| 7 | Journal / audit | Auditoria ingresso | existe |

## Interações obrigatórias (aceite RESTRUCT UX)

- Navegação principal fixa (como app RoboQuant), não “salada” de seções (ISS-022).
- Um CTA principal por estado (já N37/N38).
- Backtest: formulário mínimo (período, origem, estratégia **ou** provedor assinado) → resultado **sem** prometer fill.
- Performance: só fills confirmados (Feature 10) com gráfico/tabela legível.
- Performance de **abertura**: hero cap 10 (N69); telas pesadas lazy (N70+).

## Fora de escopo desta referência

- Clonar marca, logos ou assets proprietários do RoboQuant.
- Substituir `src/` Python por Kotlin.
- Live trading sem autorização.
- Inventar edge ou thresholds de backtest.

## Sprints (ROADMAP)

- **N72** — inventário telas + wireframes paridade  
- **N73** — shell navegação (menu global)  
- **N74** — superfície Backtest research-only  
- **N75** — Performance UX paridade  
- **N70/N71** — permanecem (hero + auditoria técnica)

`LIVE_TRADING_ENABLED=false`