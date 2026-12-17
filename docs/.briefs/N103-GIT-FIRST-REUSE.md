# N103 — Git First e inventário de reuso (Tá Barato / balanço)

Registro lido na frente `front/ta-barato-fundamentals` em **2026-12-17**, antes de implementação em `src/` desta sprint (tarefa N103.0).

## Commits verificados

| Referência | SHA |
|------------|-----|
| `git rev-parse HEAD` na frente | `b0f2c8d6e47873ce3aa3c9daacf95a2ee8908c54` |
| Plano N103 (`git_first.worktree_head` no brief) | `32dd6eab4dd3d087df88ea53bb2ec007125df7ea` |
| Checkout vendor (`/home/igor/cursor/trading-lab/vendor/day-trader-skill`) | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `UPSTREAM_VENDOR_PIN` em `src/strategy_catalog.py` | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| GitHub `Jakeschincariol/day-trader-skill` (`git ls-remote … HEAD`) | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |

O pin local coincide com o remoto e com a constante do repositório. Vendor fora desta worktree; **não editar** arquivos em `/home/igor/cursor/trading-lab/vendor/day-trader-skill`. Não copiar `facts.py` para `src/`.

`LIVE_TRADING_ENABLED` permanece **false**. Esta sprint não habilita ordem real.

## Módulo `trader-analyst/facts.py` (vendor, pin acima)

### `CONCEPTS`

O dicionário `CONCEPTS` em `trader-analyst/facts.py` mapeia apenas: receita, custo, lucro bruto, lucro operacional, lucro líquido e `eps_diluted` (tags `us-gaap` alternativas por chave). Não inclui patrimônio, ações em circulação, dividendo, dívida, caixa, EBITDA, fluxo de caixa nem capex.

### Funções a chamar (não reimplementar)

| Função | Arquivo | Papel para N103 |
|--------|---------|-----------------|
| `user_agent` | `trader-analyst/facts.py` | Lê `SEC_USER_AGENT` (ou config). Sem agente válido devolve `None`; a implementação deve recusar com `SEC_USER_AGENT_MISSING` e não abrir HTTP. |
| `facts_for` | `trader-analyst/facts.py` | Lista crua de um conceito `us-gaap` qualquer (ex.: `StockholdersEquity`, `CommonStockSharesOutstanding`), não limitada a `CONCEPTS`. |
| `periods` | `trader-analyst/facts.py` | Mapa `(start, end) → fato` só para fatos com campo `start` e formulários 10-Q/10-K/20-F/40-F. Fato instantâneo (sem `start`) fica de fora. |
| `series` | `trader-analyst/facts.py` | Série trimestral apenas para chaves de `CONCEPTS`; retorna tupla `(mapa_por_end, conceitos_usados)`. |
| `analyse` | `trader-analyst/facts.py` | Relatório recente: linhas limitadas ao parâmetro `quarters` (default 6); calcula `ttm` (inclui `ttm.eps_diluted`) com teto de 300 dias nos últimos quatro trimestres de EPS. |
| `ticker_ciks` | `trader-analyst/facts.py` | Mapa ticker → (CIK, nome) via `company_tickers.json`. |

### Reuso explícito: lucro por ação trimestral

- `facts.series(companyfacts, "eps_diluted")` monta o mapa trimestral completo (`end` → valor e metadados) a partir dos conceitos listados em `CONCEPTS["eps_diluted"]`, via `quarterly` → `periods`.
- `facts.analyse(companyfacts, quarters=N)` usa `series` para todas as chaves de `CONCEPTS`, mas **corta** `rows` aos `N` fins de período mais recentes (`ends = sorted(...)[:quarters]`). O P/L atual no contrato N103 usa `ttm.eps_diluted` de `analyse`, não o histórico longo das linhas.
- Histórico de P/L do próprio papel: reusar o mapa de `series(..., "eps_diluted")` e somar quatro trimestres com o mesmo teto de 300 dias que `analyse` já aplica em `ttm`.

### Lacuna: patrimônio e ações por período

**Não existe** no vendor nenhum callable que devolva série pronta de `StockholdersEquity` nem de `CommonStockSharesOutstanding`.

Motivos no código upstream:

1. `facts.series` só aceita `key` presente em `CONCEPTS`; patrimônio e ações não estão no dicionário.
2. `facts.periods` exige `"start"` em cada fato; patrimônio e ações em XBRL costumam ser instantâneos (só `end`), então `periods` os descarta.
3. `facts.facts_for(companyfacts, concept)` **sim** devolve a lista crua — é o ponto de entrada para agrupar por `end` no código novo.

Trabalho previsto (N103.2): em `src/ta_barato_fundamentals.py` apenas, agrupar a saída de `facts_for` por `end`, manter o arquivamento mais recente (`filed`, `accn`), filtrar 10-K; **sem** alterar o vendor nem acrescentar tags em `CONCEPTS`.

## Preço histórico (janela do operador)

| Função | Arquivo | Uso |
|--------|---------|-----|
| `chart_path` | `trader-scanner/scan.py` | Monta o path Yahoo v8; o argumento `rng` é o texto gravado em `tb_history_window` (sem substituir por default no código). |
| `yahoo_get` | `trader-scanner/scan.py` | GET no path retornado por `chart_path`. |
| `series_from_result` | `trader-scanner/scan.py` | Extrai listas de fechamento (`c`) e timestamps a partir do JSON do gráfico. |

Não usar para esta sprint: `src/swing_radar.py` `yahoo_daily` (intervalo fixo ~9 meses) nem `src/v4_equity_feed.py` `RANGES` (teto curto). O padrão de janela anual de **fatos de duração** alinha-se a `src/swing_radar.py` `sec_fundamentals` (formulário 10-K, duração entre 330 e 380 dias) — reuso de critério, não cópia do cliente HTTP da SEC.

## Ponte upstream no Trading Lab

`src/original.py` `load_original` carrega só entry, exit, risk, budget e scanner (`SCRIPTS`). **Ainda não** carrega `trader-analyst`; a tarefa N103.2 adicionará `load_analyst` ao lado, sem incluir analyst em `SCRIPTS`.

`load_original` já **exige** callables `yahoo_get` e `chart_path` no módulo `trader-scanner/scan.py` (lista `required` do script `scanner`).

## Inventário reuso × lacuna (N103)

| Capacidade | Onde está | Decisão |
|------------|-----------|---------|
| EPS TTM (P/L atual) | `facts.analyse` → `ttm.eps_diluted` | Chamar via `load_analyst` (N103.2). Não copiar arquivo. |
| Série trimestral de EPS | `facts.series`, chave `eps_diluted` | Reusar para P/L histórico do próprio papel. |
| Conceito avulso (patrimônio, ações, dívida, etc.) | `facts.facts_for` | Chamar com tags do contrato N103. |
| Série de patrimônio / ações | **não existe** (`series` + `periods` não cobrem) | Lacuna: agrupar lista de `facts_for` em `src/ta_barato_fundamentals.py`. |
| Janela anual 10-K | `src/swing_radar.py` `sec_fundamentals` | Mesmo critério 330–380 dias e formulário. |
| Barras diárias na janela gravada | `scan.chart_path` + `scan.yahoo_get` + `scan.series_from_result` | Via scanner já carregado por `load_original`. |
| CIK / nome | `facts.ticker_ciks` | Reusar. |
| Agente SEC | `facts.user_agent` | Sem variável válida: motivo explícito, zero HTTP. |
| Níveis entrada/stop/alvo | `compose_structural_levels` / `_compose_ta_barato_levels` | Manter; fora do escopo de mudança do vendor. |
| Cortes sem default | `operation_params.DEFAULT_SETTINGS` (N103.1) | Estender; não preencher limiares no código. |
| Definição vigente de “barato” | `src/market_opportunities.py` `inspect` / queda | Substituir em N103.3 por fundamentos; não é reuso do vendor. |
| B3 / balanço | — | Fora de escopo: sem fonte no repositório (`MARKET_FUNDAMENTALS_UNAVAILABLE`). |

## Lacunas de produto (resumo)

- Não há P/L, P/VP, dividendo, ROE, alavancagem, DCF nem comparação com história própria no ticket hoje.
- Patrimônio por período não vem pronto do vendor — única conta que exige código novo além de chamadas a `facts.py`.
- Tá Barato passa a ser só compra; venda não consulta SEC (decisão travada no plano).

Se o remoto do vendor ficar inacessível numa rodada futura, registrar **Git First remoto não verificado** e interromper alterações em `src/` até nova conferência. Nesta tarefa N103.0 o remoto foi acessível.