---
planner_subagent_id: plan-only
auditor_subagent_id: plan-only
audited_at: null
findings_count: 0
severity_summary:
  CRITICAL: 0
  HIGH: 0
  MEDIUM: 0
  LOW: 0
audit_evidence_path: null
sprint_id: N103
category: N
planner: planejador-melhorias
status: draft
plan_only: true
titulo_humano: Tá Barato olha o balanço, sem número inventado
review: pendente
sprint_atual: null
blocked_by_operator: []
operator_locked:
  - Data 2026-12-17
  - LIVE_TRADING_ENABLED permanece false
  - A definição de barato deixa de ser a queda de 5% em 5 barras de 1h
  - Todo corte é parâmetro seu, sem padrão no código
  - Parâmetro vazio ou dado ausente gera motivo explícito e não gera ticket
  - Entrada, stop e alvo continuam em compose_structural_levels
  - B3 fora: não há fonte de balanço da B3 no repositório
  - Vendor não é editado; facts.py é chamado, não copiado
  - DCF de um estágio fica travado neste plano (Gordon sobre caixa operacional menos capex)
  - Tá Barato é só compra. Venda devolve TB_LONG_ONLY antes de qualquer busca na SEC. Sem espelho Tá caro
  - Exceção deliberada à meta da plataforma de estratégias long e short
  - Comparação relativa é contra a história do próprio papel, não contra setor nem pares
  - Janela, quantidade mínima de pontos, média ou mediana, e desconto são parâmetros sem padrão
  - Teste pode marcar ok verdadeiro no ticket de compra quando injeta os cortes
git_first:
  worktree_head: 32dd6eab4dd3d087df88ea53bb2ec007125df7ea
  branch: front/ta-barato-fundamentals
  base: 32dd6eab4dd3d087df88ea53bb2ec007125df7ea
  vendor_checkout_sha: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  vendor_checkout_path: /home/igor/cursor/trading-lab/vendor/day-trader-skill
  vendor_facts: trader-analyst/facts.py
  history_gap: facts.series cobre EPS trimestral; nenhum callable devolve série de patrimônio
---

# Sprint N103 — Tá Barato pelo balanço

> Rascunho `/pmo plan` · frente `front/ta-barato-fundamentals` · base `32dd6ea` · `plan_only: true`
> Esta sprint fica no roadmap e **não** vira a sprint ativa. Este plano não grava `sprint_atual`.
> `LIVE_TRADING_ENABLED` permanece false. O vendor não é editado.

## Classificação

Categoria **N**, feature sem tabela nova: os cortes entram no JSON de operação que já existe e a leitura de balanço é função nova em cima de `trader-analyst/facts.py`. Achado F-058. O painel de recusas já está em `main` (N102). Um pull request.

```yaml
category: N
subtype: feature-sem-dominio
confidence: alta
plan_only: true
sprint_atual: null
this_sprint: N103
sprint_size: large
one_pr: true
live_trading: false
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
decisions_locked_on: 2026-12-17
```

> Status: planejada
> titulo_humano: Tá Barato olha o balanço, sem número inventado
> plan_only: true

### Em uma frase

Tá Barato passa a olhar o balanço do próprio papel, só na compra, e cada corte — inclusive a janela da história dessa empresa — só existe se você gravar o número.

### O que muda para você

- Um papel não entra como barato só porque caiu. A queda de 5% deixa de ser a definição.
- Você grava os cortes de P/L, P/VP, dividendo, ROE, dívida, desconto do fluxo de caixa e o desconto contra a história desta empresa. Campo vazio aparece como motivo e não vira ticket.
- A comparação é do papel com ele mesmo: o P/L e o P/VP de hoje contra a história desta empresa. Não há cesta de pares nem setor.
- Tá Barato só compra. Papel caro não gera ordem e não há tela espelho de venda nesta sprint.
- A página mostra o que deu para calcular e o que faltou. Entrada, stop e alvo, quando um ticket de compra existir, continuam saindo da estrutura que você já configura. Papel da B3 fica de fora.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Tá Barato deixa de ser a queda de 5% | Um papel que só caiu no preço não ganha ticket por isso |
| 2 | Fatores de balanço na leitura, cada um com motivo se faltar dado ou parâmetro | No painel, ver P/L, P/VP, dividendo, ROE, dívidas, o desconto e a comparação com a história do papel, ou o motivo de cada um |
| 3 | Nenhum corte vem de fábrica | Sem você gravar o número, o motivo diz que o parâmetro está vazio e não sai ticket |
| 4 | Compra completa quando os cortes e a estrutura estão preenchidos | No teste, com os números injetados e a estrutura presente, o ticket de compra fecha; sem ordem enviada |
| 5 | Tá Barato só compra | Pedido de venda não busca balanço e não gera ordem |
| 6 | B3 fora desta conta | Papel da B3 não entra nesta análise |

## Git First

Pin do vendor, conferido nesta revisão: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` em `/home/igor/cursor/trading-lab/vendor/day-trader-skill`. Esse checkout não está dentro desta worktree. Worktree `front/ta-barato-fundamentals` em `32dd6eab4dd3d087df88ea53bb2ec007125df7ea`.

`trader-analyst/facts.py`:

| Função | O que devolve |
|--------|----------------|
| `user_agent` | Lê `SEC_USER_AGENT`. Sem agente válido, devolve vazio |
| `facts_for(companyfacts, concept, unit_hint=None)` | Lista crua de um conceito `us-gaap`, qualquer tag, não só as de `CONCEPTS` |
| `periods(facts)` | Mapa `(início, fim)` para fatos com `start`, formulários 10-Q, 10-K, 20-F, 40-F. Fato instantâneo (sem `start`) fica de fora |
| `quarterly` / `series(companyfacts, key)` | Série trimestral. `series` só aceita chave de `CONCEPTS` |
| `analyse(companyfacts, quarters=6)` | Até N trimestres recentes mais o lucro por ação dos últimos doze meses (`ttm.eps_diluted`). Não é o histórico longo |
| `ticker_ciks` | Mapa do emissor |

`CONCEPTS` tem receita, custo, lucro bruto, lucro operacional, lucro líquido e `eps_diluted`. Não tem ação em circulação, dividendo, patrimônio, EBITDA, dívida, caixa, fluxo de caixa nem capex.

Histórico de lucro por ação: `facts.series(companyfacts, "eps_diluted")` devolve o mapa trimestral completo (`end` → valor). O P/L atual continua o preço dividido pelo `ttm.eps_diluted` de `analyse`. O P/L de cada ponto da história do próprio papel usa a soma de quatro trimestres dessa série, com o mesmo teto de 300 dias que `analyse` já usa para os últimos doze meses. `facts_for` + `periods` também enxergam o fato anual de duração (10-K, 330 a 380 dias), a mesma janela de `src/swing_radar.py` `sec_fundamentals`. Não copiar o cliente HTTP.

Lacuna documentada — patrimônio: nenhum callable devolve a série de valor patrimonial. `series` recusa tag fora de `CONCEPTS`. `periods` descarta fato sem `start`, e patrimônio (`StockholdersEquity`) e ações (`CommonStockSharesOutstanding`) são instantâneos. `facts_for` devolve a lista crua. O código novo, mínimo, fica só em `src/ta_barato_fundamentals.py`: agrupar essa lista por `end`, ficar com o arquivamento mais recente (`filed`, `accn`), formulário 10-K. Não editar o vendor e não colocar a tag em `CONCEPTS`.

Preço histórico: não usar `swing_radar.yahoo_daily` (intervalo fixo de nove meses) nem `v4_equity_feed` (`RANGES` só até três meses). Reusar o que já aceita o intervalo que você gravar: `trader-scanner/scan.py` `chart_path(sym, rng, interval)` e `yahoo_get(path)`, já exigidos por `load_original` em `src/original.py`, e `series_from_result` no mesmo módulo para ler o fechamento. `src/native_strategy_scan.py` já chama `chart_path` + `yahoo_get` com três meses para outro fim; essa chamada antiga não muda e não serve de janela desta sprint.

`src/original.py` ainda não carrega `trader-analyst`. A tarefa N103.2 acrescenta `load_analyst` ao lado de `load_original`, sem colocar o módulo na lista obrigatória de `load_original`.

## Inventário de reuso

| Capacidade | Onde está | Decisão |
|------------|-----------|---------|
| EPS dos últimos doze meses | `facts.analyse` | Chamar via carregador novo. Não copiar o arquivo |
| Série trimestral de EPS | `facts.series` chave `eps_diluted` | Reusar para o P/L histórico do próprio papel |
| Conceito avulso, inclusive patrimônio cru | `facts.facts_for` | Chamar com a lista fechada deste brief |
| Série de patrimônio | não existe | Lacuna. Agrupar a lista de `facts_for` no arquivo novo. Vendor intocado |
| Janela anual de 10-K | `src/swing_radar.py` `sec_fundamentals` | Mesma duração (330 a 380 dias) e o mesmo formulário |
| Preço diário na janela que você gravar | `scan.chart_path` + `scan.yahoo_get` + `scan.series_from_result` | Chamar pelo scanner que `load_original` já carrega. Teste injeta as barras |
| Identidade do emissor | `facts.ticker_ciks` | Reusar |
| Agente da SEC | `facts.user_agent` | Sem a variável, motivo `SEC_USER_AGENT_MISSING` e nenhuma chamada HTTP |
| Níveis | `compose_structural_levels` em `src/timesfm_scan.py`, já usado por `_compose_ta_barato_levels` | Manter |
| Recusas na página | `rejections` da N102 | Acrescentar a amostra de fatores |
| Enum sem padrão | `STRUCTURE_DETECTORS` em `src/operation_params.py` | Mesmo desenho para média ou mediana |

Lacuna de leitura atual: não existe P/L, P/VP, dividendo, ROE, alavancagem, DCF nem comparação com a história do papel. A tela vigente é `inspect` em `src/market_opportunities.py` (queda contra `DROP_RADAR`).

## Contrato dos fatores

Parâmetros novos em `operation_params.DEFAULT_SETTINGS`, todos `None`. O save recusa o que não for número finito quando a chave numérica vier preenchida. Não escolhe padrão no lugar do vazio. Não existe chave de pares.

| Chave | O que você grava | Motivo se vazio |
|-------|------------------|-----------------|
| `tb_pe_max` | P/L máximo (preço / lucro por ação dos últimos doze meses) | `TB_PE_UNSET` |
| `tb_pb_max` | P/VP máximo | `TB_PB_UNSET` |
| `tb_dy_min` | Dividend yield mínimo, em fração (0,03 é 3%) | `TB_DY_UNSET` |
| `tb_roe_min` | ROE mínimo, em fração | `TB_ROE_UNSET` |
| `tb_net_debt_ebitda_max` | Dívida líquida / EBITDA máximo | `TB_NET_DEBT_EBITDA_UNSET` |
| `tb_net_debt_equity_max` | Dívida líquida / patrimônio máximo | `TB_NET_DEBT_EQUITY_UNSET` |
| `tb_dcf_discount_rate` | Taxa de desconto, em fração | `TB_DCF_UNSET` |
| `tb_dcf_growth` | Crescimento, em fração | `TB_DCF_UNSET` |
| `tb_dcf_margin_of_safety` | Margem de segurança, fração entre 0 inclusive e 1 exclusive | `TB_DCF_UNSET` ou `TB_DCF_MARGIN_INVALID` |
| `tb_history_window` | Texto repassado como `rng` para `chart_path`, sem troca por outro intervalo | `TB_HISTORY_PARAMS_UNSET` |
| `tb_history_min_points` | Inteiro ≥ 1: quantos pontos anuais da própria empresa a referência precisa | `TB_HISTORY_PARAMS_UNSET` |
| `tb_history_stat` | `mean` ou `median`. O plano não escolhe | `TB_HISTORY_PARAMS_UNSET` |
| `tb_history_discount` | Desconto exigido contra a referência, fração entre 0 inclusive e 1 exclusive | `TB_HISTORY_PARAMS_UNSET` ou `TB_HISTORY_DISCOUNT_INVALID` |

Qualquer uma das quatro chaves de história vazia bloqueia com `TB_HISTORY_PARAMS_UNSET`. Texto fora de `mean`/`median`, janela vazia ou só com espaço, e desconto fora da faixa recusam no save.

Fontes, uma busca `companyfacts` por símbolo na compra, testes com fetcher e barras injetados:

| Fator | Conta | Fonte | Se faltar |
|-------|-------|-------|-----------|
| Preço atual | último fechamento que o ticket já recebe | — | `NO_BARS` como hoje |
| P/L atual | preço / EPS dos últimos doze meses | `analyse` → `ttm.eps_diluted` | `MISSING_EPS`; EPS ≤ 0 → `PE_EPS_NOT_POSITIVE` |
| P/VP atual | preço / (patrimônio / ações) | `facts_for` `StockholdersEquity` e `CommonStockSharesOutstanding` (ações, não USD), último 10-K | `MISSING_BOOK` ou `MISSING_SHARES` |
| História do P/L | em cada fim de período anual, fechamento naquela data ou no pregão anterior / soma de quatro trimestres de `series` (`eps_diluted`) com o teto de 300 dias já usado em `analyse` | `facts.series` + barras | ponto inválido não entra; amostra curta → `TB_HISTORY_INSUFFICIENT` |
| História do P/VP | em cada fim de 10-K, fechamento / (patrimônio / ações) instantâneos daquele `end` | lista de `facts_for`, agrupada no código novo | idem |
| Dividendo | dividendo por ação / preço | `CommonStockDividendsPerShareDeclared`. Se não existir, `PaymentsOfDividendsCommonStock` / ações | `MISSING_DIVIDEND` |
| ROE | lucro líquido dos últimos doze meses / patrimônio | lucro de `analyse`; patrimônio acima | `MISSING_ROE_INPUTS`; patrimônio ≤ 0 → `ROE_EQUITY_NOT_POSITIVE` |
| Dívida líquida | longo prazo + parcela corrente + empréstimos curtos − caixa | `LongTermDebt`, `LongTermDebtCurrent`, `ShortTermBorrowings`, `CashAndCashEquivalents` | ausência → `MISSING_DEBT` ou `MISSING_CASH`. Ausência não vira zero |
| EBITDA | o valor publicado | só `EarningsBeforeInterestTaxesDepreciationAndAmortization` | `MISSING_EBITDA`. Não some depreciação |
| DCF | Gordon de um estágio | `NetCashProvidedByUsedInOperatingActivities` menos `PaymentsToAcquirePropertyPlantAndEquipment` | `MISSING_CASH_FLOW` |

Janela anual dos fatos de duração: formulário `10-K`, 330 a 380 dias, o critério de `sec_fundamentals`.

Referência da própria empresa, travada como leitura do que você respondeu (não é limiar; os quatro campos são seus):

- A referência do P/L é a média ou a mediana, conforme `tb_history_stat`, dos P/L históricos válidos. A do P/VP, o mesmo estatístico, em separado.
- Ponto com EPS ≤ 0 ou patrimônio ≤ 0 ou sem fechamento na data não entra na conta.
- Se os pontos válidos forem menos que `tb_history_min_points`, o motivo é `TB_HISTORY_INSUFFICIENT`. Não calcule referência com amostra curta.
- Passa se o múltiplo atual for menor ou igual a referência × (1 − desconto). Senão `TB_PE_ABOVE_OWN_HISTORY` ou `TB_PB_ABOVE_OWN_HISTORY`.
- A busca de preço histórico só ocorre quando as quatro chaves de história estão preenchidas. Janela vazia não chama `yahoo_get`.

DCF, travado (os três números são seus):

- Caixa livre = fluxo de caixa operacional − capex, do último ano comparável.
- Taxa de desconto menor ou igual ao crescimento: `DCF_RATE_NOT_ABOVE_GROWTH`.
- Valor por ação = (caixa livre × (1 + crescimento) / (taxa − crescimento)) / ações.
- Passa se o preço for menor ou igual a valor por ação × (1 − margem de segurança).

Ordem do motivo principal, o primeiro que existir:

1. `TB_LONG_ONLY` se o lado for venda. Sem SEC, sem Yahoo, sem `screen_ta_barato_short`.
2. `MARKET_FUNDAMENTALS_UNAVAILABLE` se o mercado não for ação americana (B3 incluída). Sem HTTP.
3. `SEC_USER_AGENT_MISSING`
4. Motivo de dado ausente da tabela
5. Motivo de parâmetro vazio, inclusive `TB_HISTORY_PARAMS_UNSET`
6. `TB_HISTORY_INSUFFICIENT`
7. Corte não atendido: `TB_PE_ABOVE_MAX`, `TB_PB_ABOVE_MAX`, `TB_PE_ABOVE_OWN_HISTORY`, `TB_PB_ABOVE_OWN_HISTORY`, `TB_DY_BELOW_MIN`, `TB_ROE_BELOW_MIN`, `TB_NET_DEBT_EBITDA_ABOVE_MAX`, `TB_NET_DEBT_EQUITY_ABOVE_MAX`, `TB_DCF_ABOVE_VALUE`, `DCF_RATE_NOT_ABOVE_GROWTH`
8. Motivo que `compose_structural_levels` já devolve, inclusive `STRUCTURE_PARAMS_UNSET`

O objeto `factors` lista o estado de cada fator mesmo quando o ticket não sai. `build_ta_barato_ticket` deixa de chamar `inspect` e `screen_ta_barato_short`. As duas podem permanecer no comando de sombra. `DROP_RADAR` não entra no ticket.

O teste pode marcar `ok: True` num ticket de compra quando injeta todos os cortes, a janela, o estatístico, o desconto, o balanço falso e as barras, e a estrutura devolve níveis. Isso não é ordem enviada. O código de produção continua sem número de fábrica. Não há atalho que pule a história do próprio papel.

## Decisões travadas

- Método do desconto de fluxo: Gordon de um estágio, como no contrato.
- B3 sem fonte no repositório: fora do escopo. Motivo explícito se o ticket for chamado com mercado B3.
- Lado venda, 2026-12-17: Tá Barato é só compra. Papel caro não gera ordem. Não há espelho “Tá caro” nesta sprint. Venda devolve `TB_LONG_ONLY` antes de qualquer busca na SEC. Exceção deliberada à meta da plataforma “todas as estratégias long e short”, escolhida por você: as outras estratégias seguem nos dois lados; esta não.
- Comparação relativa, 2026-12-17, resposta literal: “não é em relação ao setor, mas sim em relação ao próprio papel/empresa”. Sem pares e sem setor. A janela (texto da busca de preço e quantidade mínima de pontos anuais), a escolha entre média e mediana, e o desconto contra a referência da própria empresa são parâmetros seus, sem padrão. Vazio bloqueia com `TB_HISTORY_PARAMS_UNSET`. História curta bloqueia com `TB_HISTORY_INSUFFICIENT`.
- Com as duas regras definidas, o teste de compra pode chegar a `ok: True` com cortes injetados. Nenhum limiar nasce no código.

## Ondas

Arquivos da mesma onda são disjuntos.

0. `N103.0`, `N103.6`
1. `N103.1`, `N103.2`
2. `N103.3`
3. `N103.4`
4. `N103.5`

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Depende de | Arquivos |
|--------|---------|--------|------------|----------|
| [ ] | P | N103.0 Registrar a base e o reuso do balanço | — | `docs/.briefs/N103-GIT-FIRST-REUSE.md` |
| [ ] | M | N103.1 Abrir os cortes do Tá Barato sem número padrão | N103.0 | `src/operation_params.py`, `tests/test_operation_params.py` |
| [ ] | M | N103.2 Ler o balanço pelo módulo que já existe no vendor | N103.0 | `src/ta_barato_fundamentals.py`, `src/original.py`, `tests/test_ta_barato_fundamentals.py` |
| [ ] | M | N103.3 Trocar a definição de barato no ticket | N103.1, N103.2 | `src/market_opportunities.py`, `src/native_strategy_scan.py`, `tests/test_ta_barato_ticket.py`, `tests/test_native_strategy_scan.py`, `tests/test_n99_long_short_symmetry.py` |
| [ ] | M | N103.4 Mostrar os fatores e o motivo na página | N103.3 | `src/panel_ops_data.py`, `src/panel_ops_html.py`, `tests/test_panel_n103_html.py` |
| [ ] | P | N103.6 Escrever as fontes e as lacunas | N103.0 | `docs/TA-BARATO-FUNDAMENTALS.md` |
| [ ] | P | N103.5 Rodar a suíte sem rede | N103.4 | nenhum arquivo de produto |

## Tarefas

### Task N103.0 — Registrar a base e o reuso do balanço

**Entrega:** Inventário com o commit do vendor, o que já calcula histórico e a lacuna do patrimônio.
**Como conferir:** Abrir o inventário e ver o lucro por ação trimestral como reuso, e o patrimônio por período como lacuna, com o nome da função que não existe.
**Por quê:** A regra do repositório manda cravar o commit antes de trocar a estratégia.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N103-GIT-FIRST-REUSE.md
bom_ref: BOM-2

**executor_prompt**:
Repita o Git First no pin `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` (checkout em `/home/igor/cursor/trading-lab/vendor/day-trader-skill`, fora desta worktree). Cite `user_agent`, `facts_for`, `periods`, `series`, `analyse`, `ticker_ciks` e `CONCEPTS` em `trader-analyst/facts.py`. Registre que `series(companyfacts, "eps_diluted")` devolve o mapa trimestral e que `analyse` limita as linhas a `quarters`. Registre a lacuna: nenhum callable devolve série de `StockholdersEquity` nem de `CommonStockSharesOutstanding`; `periods` exige `start`. Cite `chart_path`, `yahoo_get` e `series_from_result` em `trader-scanner/scan.py` como a busca de preço cuja janela vem do parâmetro. Confirme que `src/original.py` ainda não carrega `trader-analyst` e que `load_original` já exige `yahoo_get` e `chart_path`. Não edite o vendor. Não leia `.env`. Não copie `facts.py` para `src/`.

**Aceite:** o arquivo distingue reuso e a lacuna do patrimônio. Remoto inacessível para a implementação.

### Task N103.1 — Abrir os cortes do Tá Barato sem número padrão

**Entrega:** O painel de operação ganha um campo para cada corte, inclusive a janela da história do próprio papel, e todo campo nasce vazio.
**Como conferir:** Salvar sem o campo deixa vazio. Salvar um número grava esse número. Salvar texto no lugar de número, ou uma opção que não seja média nem mediana, recusa e não grava.
**Por quê:** Sem o corte gravado por você, o código não tem como dizer se o papel está barato nem contra qual história.

**Detalhe técnico**

depends_on: [N103.0]
files:
  - src/operation_params.py
  - tests/test_operation_params.py

**executor_prompt**:
Acrescente em `DEFAULT_SETTINGS`, todas `None`: `tb_pe_max`, `tb_pb_max`, `tb_dy_min`, `tb_roe_min`, `tb_net_debt_ebitda_max`, `tb_net_debt_equity_max`, `tb_dcf_discount_rate`, `tb_dcf_growth`, `tb_dcf_margin_of_safety`, `tb_history_window`, `tb_history_min_points`, `tb_history_stat`, `tb_history_discount`. Sem `tb_peer_rule`. Inclua em `_KNOWN_KEYS` pelo caminho que `DEFAULT_SETTINGS` já alimenta. Números: finitos, no mesmo save dos outros. `tb_dcf_margin_of_safety` e `tb_history_discount`, se preenchidos, ≥ 0 e < 1; senão o save recusa. `tb_history_min_points`, se preenchido, inteiro ≥ 1. `tb_history_window`, se preenchida, texto não vazio depois do trim; não substitua por `5y`, `10y` nem `max`. `tb_history_stat`, se preenchido, só `mean` ou `median`, no mesmo desenho de `STRUCTURE_DETECTORS` (vazio permanece `None`). Não escolha 10, 15, 0,05, média nem mediana no lugar do vazio. Não leia `.env`. Não edite `market_opportunities.py`.
Testes: chave ausente carrega `None`; número válido grava; `NaN` recusa; `stat` fora do par recusa; desconto ≥ 1 recusa.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n103-1-no-threshold-literal
        target: src/operation_params.py
        check: 'rg -n "tb_(pe_max|history_stat|history_window|history_discount).: [^N]" src/operation_params.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/operation_params.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_operation_params

**Aceite:** nenhum default numérico novo e nenhum default `mean` ou `median`.

### Task N103.2 — Ler o balanço pelo módulo que já existe no vendor

**Entrega:** Uma função que devolve os fatores do contrato, ou o motivo do que faltou, sem buscar a rede no teste.
**Como conferir:** O teste com balanço falso devolve o P/L quando há lucro por ação e preço. Devolve motivo explícito quando o EBITDA não veio. Devolve motivo de história curta quando os pontos do próprio papel não atingem o mínimo injetado. Sem agente da SEC, não chama a busca.
**Por quê:** O vendor já lê o balanço publicado e a série de lucro por ação. O patrimônio por período é a única conta que esse módulo não entrega pronta.

**Detalhe técnico**

depends_on: [N103.0]
files:
  - src/ta_barato_fundamentals.py
  - src/original.py
  - tests/test_ta_barato_fundamentals.py
bom_ref: BOM-2

**executor_prompt**:
Em `src/original.py`, crie `load_analyst(repo=None)` no mesmo desenho de `load_original`, exigindo chamáveis `user_agent`, `facts_for`, `periods`, `series`, `analyse`, `ticker_ciks`. Não acrescente `analyst` ao dicionário `SCRIPTS`. `LIVE_TRADING_ENABLED` diferente de false continua recusando.
`src/ta_barato_fundamentals.py`: `evaluate_fundamentals(symbol, price, params, *, companyfacts=None, fetcher=None, price_bars=None) -> dict` com `factors` e `reason` na ordem do contrato. Uma busca do JSON. Janela anual igual à de `sec_fundamentals` (10-K, 330 a 380 dias). P/L atual via `analyse` (`ttm.eps_diluted`). História de P/L via `series(..., "eps_diluted")`, soma de quatro trimestres com o teto de 300 dias que `analyse` já usa. História de P/VP: agrupar a lista de `facts_for` para `StockholdersEquity` (USD) e `CommonStockSharesOutstanding` (ações), por `end`, arquivamento mais recente (`filed`, `accn`), só 10-K. Não edite o vendor. Não trate tag ausente como zero. Não sintetize EBITDA.
Referência: `mean` ou `median` conforme o parâmetro, sem escolher um dos dois no código. Múltiplo atual ≤ referência × (1 − desconto). Quatro chaves de história vazias → `TB_HISTORY_PARAMS_UNSET` e não leia `price_bars`. Pontos válidos abaixo de `tb_history_min_points` → `TB_HISTORY_INSUFFICIENT`. Fechamento do ponto: último close diário em ou antes do `end`, dentro das barras recebidas.
Gordon como no contrato. Sem `SEC_USER_AGENT` válido segundo `facts.user_agent`, devolva `SEC_USER_AGENT_MISSING` e não chame o fetcher. Não leia `.env`. Não imprima o agente. Não copie `facts.py`. Mercado não entra aqui.
Testes 100% com fetcher, `companyfacts` e `price_bars` injetados. Sem rede. Cubra amostra suficiente com reason vazio quando os cortes injetados passam, e `TB_HISTORY_INSUFFICIENT` quando os pontos não bastam. Os números ficam no teste.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n103-2-no-agent-literal
        target: src/ta_barato_fundamentals.py
        check: 'rg -n "SEC_USER_AGENT\\s*=\\s*[''\\\"]" src/ta_barato_fundamentals.py src/original.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: trader-analyst/facts.py
    reuse_as: call
    convergence_check: python3 -m unittest tests.test_ta_barato_fundamentals
  - component: src/swing_radar.py
    reuse_as: pattern
    convergence_check: rg "330 <= duration" src/swing_radar.py

**Aceite:** `load_original` segue importando sem `trader-analyst`. Nenhum teste abre socket. Vendor sem diff.

### Task N103.3 — Trocar a definição de barato no ticket

**Entrega:** O ticket de compra passa a depender do balanço e da história do próprio papel. A venda não gera ordem. A queda de preço deixa de gerar ticket.
**Como conferir:** Uma queda grande com fundamentos faltando não vira ticket. A venda não dispara busca de balanço. A compra, no teste, com cortes injetados, história suficiente e estrutura preenchida, fecha o ticket sem enviar ordem.
**Por quê:** Você definiu barato pelo balanço do próprio papel, e só na compra.

**Detalhe técnico**

depends_on: [N103.1, N103.2]
files:
  - src/market_opportunities.py
  - src/native_strategy_scan.py
  - tests/test_ta_barato_ticket.py
  - tests/test_native_strategy_scan.py
  - tests/test_n99_long_short_symmetry.py

**executor_prompt**:
`build_ta_barato_ticket`: lado `sell` devolve `{'ok': False, 'reason': 'TB_LONG_ONLY'}` sem chamar a SEC, sem `yahoo_get` e sem `screen_ta_barato_short`. Não implemente espelho de venda. Lado `buy` e mercado diferente de `US_EQUITY`: `MARKET_FUNDAMENTALS_UNAVAILABLE`, sem HTTP. Lado `buy` em ação americana chama `evaluate_fundamentals`. Se alguma chave de história estiver vazia, não chame `yahoo_get`. Se as quatro estiverem preenchidas, busque as barras com `chart_path(symbol, tb_history_window, '1d')`, `yahoo_get` e `series_from_result` do scanner que `load_original` já carrega, e passe as barras para `evaluate_fundamentals`. Não reutilize o literal `3mo` dessa outra chamada do scan, nem `yahoo_daily`, nem o teto de três meses do feed v4. Se houver `reason`, devolva `ok` falso, o motivo e `factors`. Só sem motivo fundamental chame `_compose_ta_barato_levels`. Stop e alvo continuam esse helper. Não use `DROP_RADAR` neste caminho. `inspect` e `screen_ta_barato_short` podem ficar no comando de sombra; o ticket não os chama.
No scan nativo, a amostra em `rejections` pode incluir `factors`. Não aumente o teto de 5. Não mude momentum nem reversão média.
Testes: queda de 10% não produz ticket; venda é `TB_LONG_ONLY` e o fetcher da SEC não é chamado; história sem parâmetro é `TB_HISTORY_PARAMS_UNSET` e `yahoo_get` não é chamado; história curta é `TB_HISTORY_INSUFFICIENT`; compra com fatores, história e estrutura ok devolve `ok: True` com entrada, stop e alvo. Os cortes desse caso moram no teste, não em `DEFAULT_SETTINGS`. Atualize `tests/test_n99_long_short_symmetry.py` para exigir `TB_LONG_ONLY` na venda, não um ticket de venda — exceção desta estratégia à meta long e short. `orders_sent` permanece 0. `ok: True` não é fill.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n103-3-no-live
        target: src/market_opportunities.py
        check: 'rg -n "LIVE_TRADING_ENABLED\\s*=\\s*true" src/market_opportunities.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/ta_barato_fundamentals.py
    reuse_as: call
    convergence_check: python3 -m unittest tests.test_ta_barato_ticket tests.test_native_strategy_scan tests.test_n99_long_short_symmetry
  - component: src/original.py
    reuse_as: call
    convergence_check: rg "chart_path" src/market_opportunities.py
  - component: src/timesfm_scan.py
    reuse_as: call
    convergence_check: rg "compose_structural_levels" src/market_opportunities.py

**Aceite:** `DROP_BELOW_RADAR_THRESHOLD` não é mais motivo do ticket. LIVE false. Há um teste de compra com `ok` verdadeiro e `orders_sent` 0.

### Task N103.4 — Mostrar os fatores e o motivo na página

**Entrega:** A lista nativa mostra os fatores calculados e o motivo que impediu o ticket, em português.
**Como conferir:** O HTML do teste, com uma amostra que traz P/L e o motivo de história curta, mostra os dois textos. Amostra de venda mostra a frase de que esta estratégia só compra.
**Por quê:** Sem isso você só veria um código cru e não saberia qual fator faltou.

**Detalhe técnico**

depends_on: [N103.3]
files:
  - src/panel_ops_data.py
  - src/panel_ops_html.py
  - tests/test_panel_n103_html.py

**executor_prompt**:
Se `load_native_board` ainda não repassa `factors` dentro de `rejections`, repasse sem recalcular. No HTML do quadro nativo, para cada amostra que trouxer `factors`, mostre o valor ou o motivo daquele fator. Traduza os códigos do contrato (`TB_PE_UNSET`, `MISSING_EBITDA`, `TB_LONG_ONLY`, `TB_HISTORY_PARAMS_UNSET`, `TB_HISTORY_INSUFFICIENT`, `TB_PE_ABOVE_OWN_HISTORY`, `TB_PB_ABOVE_OWN_HISTORY`, `MARKET_FUNDAMENTALS_UNAVAILABLE`, e os demais do contrato) no dicionário de frases que a página já tem. Não inclua frase de pares nem de lado de venda ainda em aberto: esses motivos saíram do contrato. Frase curta, sem número que o código não recebeu. Não busque a SEC nem a Yahoo na renderização. Não edite `market_opportunities.py`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n103-4-no-secret
        target: src/panel_ops_html.py
        check: 'rg -n "SEC_USER_AGENT\\s*=\\s*[''\\\"]" src/panel_ops_html.py src/panel_ops_data.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/panel_ops_html.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_panel_n103_html

**Aceite:** o teste não precisa de rede.

### Task N103.6 — Escrever as fontes e as lacunas

**Entrega:** Uma página que diz de onde vem cada fator, que a estratégia só compra, e o que o repositório não tem.
**Como conferir:** Abrir o texto e achar a SEC, a comparação com a história do próprio papel, a frase de que o patrimônio por período não vem pronto do vendor, e a frase de que a B3 ficou de fora.
**Por quê:** O ticket vai falhar por dado ausente com frequência. Você precisa saber que isso é lacuna, não pane.

**Detalhe técnico**

depends_on: [N103.0]
files:
  - docs/TA-BARATO-FUNDAMENTALS.md

**executor_prompt**:
Escreva `docs/TA-BARATO-FUNDAMENTALS.md` em português com a tabela de fontes deste brief, a decisão do Gordon, a decisão de só compra (exceção à meta long e short), a comparação com a história do próprio papel, a lacuna de `facts.series` para patrimônio, e a B3 fora de escopo. Diga que `SEC_USER_AGENT` é variável do serviço, com e-mail de contato, e que o plano não lê `.env`. Não cole agente, chave nem limiar de exemplo. Não apresente a queda de 5% como definição vigente. Não descreva cesta de pares.

**Aceite:** o arquivo não contém segredo nem um P/L padrão.

### Task N103.5 — Rodar a suíte sem rede

**Entrega:** A suíte local fecha sem rede e sem ordem enviada.
**Como conferir:** O comando da suíte termina verde e a conta real segue desligada.
**Por quê:** A troca de definição mexe em teste antigo de simetria e de ticket.

**Detalhe técnico**

depends_on: [N103.4]
files: []

**executor_prompt**:
Rode `python3 -m unittest discover -s tests` sem rede. Não suba Docker. Não chame a SEC nem a Yahoo. Se um teste antigo ainda esperar ticket de Tá Barato por queda de preço, ou um ticket de venda, atualize o teste para o motivo novo e registre o arquivo. Não edite `src/` nesta tarefa. O caso com `ok: True` só existe se os cortes estiverem no teste. Não grave default em produção para fazer a suíte passar. `orders_sent` não é fill.

**Aceite:** suíte verde, vendor não modificado, LIVE false.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `docs/ROADMAP.md` | ## Sprint N103 — Tá Barato pelo balanço |
| `docs/FINDINGS.md` | F-058 |
| `docs/PROJECT-BRIEF.md` | ## Plano de Montagem |
| `docs/.briefs/N102-native-reasons-currency.plan.md` | ## Contrato das recusas |
| `ENGINEERING_RULES.md` | # Engineering rule 1 — REUSE FIRST |
| `.cursor/rules/10-general.mdc` | `LIVE_TRADING_ENABLED` stays false |
| `src/market_opportunities.py` | def build_ta_barato_ticket |
| `src/swing_radar.py` | def sec_fundamentals |
| `src/swing_radar.py` | def yahoo_daily |
| `src/original.py` | def load_original |
| `src/operation_params.py` | DEFAULT_SETTINGS |
| `src/operation_params.py` | STRUCTURE_DETECTORS |
| `src/structural_levels.py` | REASON_PARAMS_UNSET |
| `src/native_strategy_scan.py` | def _ta_barato_opportunities |
| `src/v4_equity_feed.py` | RANGES |
| `src/strategy_catalog.py` | UPSTREAM_VENDOR_PIN |

### Contratos afetados

- `operation_settings.json` ganha chaves `tb_*` opcionais, default `None`, inclusive janela, pontos mínimos, estatístico e desconto da história própria. Arquivo antigo sem as chaves continua válido. Não há chave de pares.
- `build_ta_barato_ticket` muda o motivo. Com `ok` verdadeiro o ticket de compra traz entrada, stop, alvo e `levels_source`. Esta sprint produz esse caso no teste, com cortes injetados. `orders_sent` permanece 0.
- Venda devolve `TB_LONG_ONLY` e não busca a SEC.
- `rejections` pode incluir `factors` na amostra. Contagem e teto de cinco símbolos permanecem os da N102.
- Nenhuma coluna nova. Nenhuma ordem. `LIVE_TRADING_ENABLED` permanece false.
- B3 não ganha fonte de balanço.
- Vendor `day-trader-skill` não é editado.

### Assumido

Nenhuma. A venda (só compra) e a comparação com a história do próprio papel foram respondidas em 2026-12-17 e estão em Decisões travadas. Não há hipótese em aberto que autorize mudar arquivo.

### O que só você faz

1. Gravar `SEC_USER_AGENT` no serviço, com um e-mail de contato, como a SEC pede. Sem isso a leitura nem começa.
2. Gravar no painel cada corte: P/L, P/VP, dividendo, ROE, as duas dívidas, taxa, crescimento, margem de segurança, a janela da busca de preço, quantos pontos anuais da própria empresa entram na conta, se a referência é média ou mediana, e o desconto contra essa referência. Vazio bloqueia.
3. Gravar também os parâmetros de estrutura, se ainda estiverem vazios. Stop e alvo dependem deles.
4. Se existir uma fonte de balanço da B3 que você queira usar, dizer qual é. Hoje não há nenhuma no repositório, e a B3 fica de fora.
