# Drift — contrato plataforma × `main` (N66)

> Fonte alvo: `docs/PRODUCT-PLATFORM.md` · mockup: `docs/design/mockups/sinais.md`  
> Snapshot código: pós-N64 @ `front/sinais-raw-path`

## Resumo

| Área | Contrato / mockup | `main` hoje | Sprint |
|------|-------------------|-------------|--------|
| Nome seção hero | **Sinais** — pré-aprovação multiplataforma | **Inbox pérola** (N62/N63) | N67 |
| Fila principal | C2 + Prodígio elegíveis + TV ingerido (Feature 4/15d) | Top 10 só `prodigy` 15d `reported_pnl_sum` | N67 |
| Prodígio | Sub-sessão histórico **&lt; 6 meses** | Rank 15d na hero + pool pesquisa legado | N67 |
| Métricas na linha | Vitals na tabela principal | Parcial na pérola; TV/C2 fora da hero | N67 |
| Adotar demo C2 | Botão na fila (N64) | OK no código; fila quase vazia por N62 | N67 |
| Refresh partial | Não apagar outras fontes | OK (N55–N60); hero ignora fila multi | N67 |
| Operação demo | Defaults operáveis + `demo_operation_on` | Aviso `demo_operation_off`; N65 pausado | N65 pós-N69 |
| Pérola curada cap 10 | `INBOX-PEARL.md` | **100+ C2** na hero pós-PR #90 (raw discover) | **N69** |

## Mockup × implementação

| Mockup (`sinais.md`) | Implementação |
|----------------------|---------------|
| `h1 Sinais` | OK |
| `## 1. Pré-aprovação` multiplataforma | Drift: `pearl-hero` + copy pérola |
| Botão Atualizar na seção 1 | OK (N53/N54) |
| h3 Candidatos Prodígio (pesquisa) sob operação | Pool secundário existe; falta sub **&lt;6m** explícito |
| Critérios somente leitura | N63 bloco na hero |

## Issues

| ID | Relação |
|----|---------|
| **ISS-019** | Parcial — adopt N64; proveniência fill ainda aberta |
| **ISS-022** | Aberto — redesign; N66 define alvo; N67 fecha gap lista |
| **ISS-024** | Fechado (refresh); fila hero regressou em N62 |
| **ISS-025** | TV scan fora — mantido |

## Aceite N67

Hero lista ≥1 plataforma quando fixtures N55 presentes; copy «Sinais»; sub-sessão Prodígio jovem documentada em pytest.