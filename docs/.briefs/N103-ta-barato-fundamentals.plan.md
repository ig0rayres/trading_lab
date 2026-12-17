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
sprint_atual: N102
blocked_by_operator:
  - Lado venda (Tá caro) — não implementar fórmula
  - Regra de comparação com pares — ticket de compra não sai enquanto estiver vazia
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
git_first:
  worktree_head: d90470a39dfb6dbd4e415da618731629cfae8079
  branch: front/signals-fx-value
  origin_main: d90470a39dfb6dbd4e415da618731629cfae8079
  vendor_checkout_sha: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  vendor_facts: trader-analyst/facts.py
  next_sprint_id_mcp: "docs/FRAMEWORK-ROADMAP.md nao encontrado; N103 = N101 + 2"
---

# Sprint N103 — Tá Barato pelo balanço

> Rascunho `/pmo plan` · mesma frente `front/signals-fx-value` · `plan_only: true`
> Esta sprint fica no roadmap e **não** é a `sprint_atual`. A sessão ativa continua na N102 até o fim dela.
> `LIVE_TRADING_ENABLED` permanece false. O vendor não é editado.

## Classificação

Categoria **N**, feature sem tabela nova: os cortes entram no JSON de operação que já existe e a leitura de balanço é função nova em cima de `trader-analyst/facts.py`. Achado F-058. Depende da N102 só porque o painel de recusas nasce lá; o código desta sprint pode esperar a N102 mergeada.

```yaml
category: N
subtype: feature-sem-dominio
confidence: alta
plan_only: true
sprint_atual: N102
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

Tá Barato deixa de ser uma queda de preço e passa a juntar os fatores de balanço que você pediu, cada um com um número que só você grava — sem esse conjunto, o papel não vira ticket.

### O que muda para você

- Um papel não entra como barato só porque caiu. A queda de 5% deixa de ser a definição.
- Você grava os cortes de P/L, P/VP, dividendo, ROE, dívida e do desconto. Vazio aparece como motivo e não vira ticket.
- A página mostra o que deu para calcular e o que faltou. Entrada, stop e alvo, quando um ticket existir, continuam saindo da estrutura que você já configura.
- A venda e a comparação com pares ficam paradas até você dizer a regra. Enquanto a comparação não tiver regra, a compra também não sai.
- Papel da B3 fica de fora: o repositório não tem fonte de balanço da B3.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Tá Barato deixa de ser a queda de 5% | Um papel que só caiu no preço não ganha ticket por isso |
| 2 | Fatores de balanço na leitura, cada um com motivo se faltar dado ou parâmetro | No painel, ver P/L, P/VP, dividendo, ROE, dívidas e o desconto, ou o motivo de cada um |
| 3 | Nenhum corte vem de fábrica | Sem você gravar o número, o motivo diz que o parâmetro está vazio e não sai ticket |
| 4 | Entrada, stop e alvo continuam nos níveis de estrutura | Quando um ticket existir, stop e alvo vêm da estrutura; sem estrutura, o motivo é o de estrutura vazia |
| 5 | Venda e comparação com pares ficam sem regra até você confirmar | A venda não gera ticket. A compra também não, enquanto a comparação com pares não tiver a regra que você definir |
| 6 | B3 fora desta conta | Papel da B3 não entra nesta análise |

## Git First

O mesmo pin da N102: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. `trader-analyst/facts.py` nesse checkout expõe `user_agent`, `facts_for`, `analyse`, `ticker_ciks`. `analyse` entrega EPS diluído dos últimos doze meses, lucro líquido, receita e margens. Não entrega ação em circulação, dividendo, patrimônio, EBITDA, dívida, caixa, fluxo de caixa, capex nem pares. `facts_for` aceita qualquer conceito `us-gaap` que o JSON traga; a lista de conceitos desta sprint está no contrato abaixo e não mora no vendor.

`src/swing_radar.py` `sec_fundamentals` já lê o mesmo `companyfacts` e só devolve receita e lucro anuais de 10-K (janela de 330 a 380 dias). Reusar essa janela. Não duplicar o cliente HTTP se `facts.py` já busca o JSON.

`src/original.py` hoje não carrega `trader-analyst`. A tarefa N103.2 acrescenta um carregador ao lado de `load_original`, sem colocar o módulo na lista obrigatória que quebra quem não tem o arquivo de analista no caminho antigo.

## Inventário de reuso

| Capacidade | Onde está | Decisão |
|------------|-----------|---------|
| EPS e lucro dos últimos doze meses | `trader-analyst/facts.py` `analyse` | Chamar via carregador novo. Não copiar o arquivo para `src/` |
| Conceito avulso do XBRL | `facts_for` | Chamar com a lista fechada deste brief |
| Janela anual de 10-K | `src/swing_radar.py` `sec_fundamentals` | Mesma duração e o mesmo formulário. Não reimplementar a conta de receita |
| Identidade do emissor | `facts.ticker_ciks` | Reusar. Sem mapa paralelo |
| Agente da SEC | `facts.user_agent` lê `SEC_USER_AGENT` | Sem a variável, motivo `SEC_USER_AGENT_MISSING` e nenhuma chamada HTTP |
| Níveis | `compose_structural_levels` em `src/timesfm_scan.py`, já usado por `_compose_ta_barato_levels` | Manter. Sem stop percentual novo |
| Recusas na página | `rejections` da N102 | Acrescentar a amostra de fatores. Não criar outro quadro |

Lacuna: não existe leitura de P/L, P/VP, dividendo, ROE, alavancagem nem DCF. A tela atual é `inspect` em `src/market_opportunities.py` (queda contra `DROP_RADAR` de 5% no pico de 5 barras de 1h).

## Contrato dos fatores

Parâmetros novos em `operation_params.DEFAULT_SETTINGS`, todos `None`. O save recusa o que não for número finito quando a chave vier preenchida. Não escolhe padrão no lugar do vazio.

| Chave | O que você grava | Motivo se vazio |
|-------|------------------|-----------------|
| `tb_pe_max` | P/L máximo (preço dividido pelo lucro por ação dos últimos doze meses) | `TB_PE_UNSET` |
| `tb_pb_max` | P/VP máximo | `TB_PB_UNSET` |
| `tb_dy_min` | Dividend yield mínimo, em fração (0,03 é 3%) | `TB_DY_UNSET` |
| `tb_roe_min` | ROE mínimo, em fração | `TB_ROE_UNSET` |
| `tb_net_debt_ebitda_max` | Dívida líquida / EBITDA máximo | `TB_NET_DEBT_EBITDA_UNSET` |
| `tb_net_debt_equity_max` | Dívida líquida / patrimônio máximo | `TB_NET_DEBT_EQUITY_UNSET` |
| `tb_dcf_discount_rate` | Taxa de desconto, em fração | `TB_DCF_UNSET` |
| `tb_dcf_growth` | Crescimento, em fração | `TB_DCF_UNSET` |
| `tb_dcf_margin_of_safety` | Margem de segurança, fração entre 0 inclusive e 1 exclusive | `TB_DCF_UNSET` ou `TB_DCF_MARGIN_INVALID` |

`tb_peer_rule` pode existir na UI como campo vazio. Esta sprint não interpreta texto nenhum nesse campo. O motivo é sempre `PEER_RULE_UNCONFIRMED`.

Fontes, uma busca `companyfacts` por símbolo, testes com fetcher injetado:

| Fator | Conta | Conceito `us-gaap` | Se faltar |
|-------|-------|--------------------|-----------|
| Preço | último fechamento das barras que o ticket já recebe | — | `NO_BARS` como hoje |
| P/L | preço / EPS diluído dos últimos doze meses | `analyse` → `eps_diluted` | `MISSING_EPS`; EPS menor ou igual a zero → `PE_EPS_NOT_POSITIVE` |
| P/VP | preço / (patrimônio / ações) | `StockholdersEquity`; `CommonStockSharesOutstanding` (unidade de ações, não USD) | `MISSING_BOOK` ou `MISSING_SHARES` |
| Dividendo | dividendo por ação / preço | `CommonStockDividendsPerShareDeclared`. Se esse conceito não existir, `PaymentsOfDividendsCommonStock` dividido pelas ações | `MISSING_DIVIDEND` |
| ROE | lucro líquido dos últimos doze meses / patrimônio | lucro de `analyse`; patrimônio acima | `MISSING_ROE_INPUTS`; patrimônio menor ou igual a zero → `ROE_EQUITY_NOT_POSITIVE` |
| Dívida líquida | dívida de longo + parcela corrente + empréstimos curtos − caixa | `LongTermDebt`, `LongTermDebtCurrent`, `ShortTermBorrowings`, `CashAndCashEquivalents` | qualquer um ausente → `MISSING_DEBT` ou `MISSING_CASH`. Não trate ausência como zero |
| EBITDA | o valor publicado | só `EarningsBeforeInterestTaxesDepreciationAndAmortization` | `MISSING_EBITDA`. Não some depreciação ao lucro operacional |
| DCF | Gordon de um estágio | fluxo: `NetCashProvidedByUsedInOperatingActivities`; capex: `PaymentsToAcquirePropertyPlantAndEquipment` | `MISSING_CASH_FLOW` |

Janela anual: formulário `10-K`, duração entre 330 e 380 dias, o mesmo critério de `sec_fundamentals`. Fatos que não caem na mesma janela não entram na conta.

DCF, travado neste plano (não é limiar; os três números são seus):

- Caixa livre = fluxo de caixa operacional − capex, do último ano comparável.
- Se a taxa de desconto for menor ou igual ao crescimento: `DCF_RATE_NOT_ABOVE_GROWTH`.
- Valor por ação = (caixa livre × (1 + crescimento) / (taxa − crescimento)) / ações.
- Passa se o preço for menor ou igual a valor por ação × (1 − margem de segurança).

Ordem do motivo principal do ticket, o primeiro que existir:

1. `SEC_USER_AGENT_MISSING`
2. `MARKET_FUNDAMENTALS_UNAVAILABLE` (qualquer mercado que não seja ação americana; B3 incluída)
3. motivo de dado ausente da tabela
4. motivo de parâmetro vazio
5. `PEER_RULE_UNCONFIRMED`
6. motivo de corte não atendido (`TB_PE_ABOVE_MAX`, `TB_PB_ABOVE_MAX`, `TB_DY_BELOW_MIN`, `TB_ROE_BELOW_MIN`, `TB_NET_DEBT_EBITDA_ABOVE_MAX`, `TB_NET_DEBT_EQUITY_ABOVE_MAX`, `TB_DCF_ABOVE_VALUE`, `DCF_RATE_NOT_ABOVE_GROWTH`)
7. motivo que `compose_structural_levels` já devolve, inclusive `STRUCTURE_PARAMS_UNSET`

O objeto `factors` lista o estado de cada fator mesmo quando o ticket não sai. A venda (`sell`) devolve `SHORT_SIDE_UNCONFIRMED` antes de buscar a SEC.

`build_ta_barato_ticket` deixa de chamar `inspect` e `screen_ta_barato_short`. Essas duas funções podem permanecer para o comando de sombra que já existe; o nome da estratégia no ticket deixa de nascer delas. `DROP_RADAR` não entra no ticket.

Nenhum teste desta sprint marca `ok: True` no ticket completo: a comparação com pares não tem regra. O helper `_compose_ta_barato_levels` continua testável direto. Não crie um atalho de teste que fure o peer.

## Decisões travadas

- Método do desconto: Gordon de um estágio, como no contrato. Se você quiser outro método, diga antes da execução e o plano muda. Não fica em aberto dentro da tarefa.
- B3 sem fonte no repositório: fora do escopo. Motivo explícito se alguém chamar o ticket com mercado B3. O scanner nativo já ignora mercado que não seja ação americana.
- Lado venda e pares: ver Assumido. Não inventar.

## Ondas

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

**Entrega:** Inventário com o commit do vendor e a lista do que `facts.py` já calcula e do que não calcula.
**Como conferir:** Abrir o inventário e ver EPS e lucro como reuso, e dividendo, patrimônio, EBITDA, dívida, caixa e pares como lacuna.
**Por quê:** A regra do repositório manda cravar o commit antes de trocar a estratégia.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N103-GIT-FIRST-REUSE.md
bom_ref: BOM-2

**executor_prompt**:
Repita o Git First da N102.0. Além do pin `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, abra `trader-analyst/facts.py` no checkout e cite `user_agent`, `facts_for`, `analyse`, `ticker_ciks` e `CONCEPTS`. Confirme que `CONCEPTS` não tem ação em circulação, dividendo, EBITDA nem dívida. Confirme que `src/original.py` ainda não carrega esse módulo. Não edite o vendor. Não leia `.env`. Não copie `facts.py` para `src/`.

**Aceite:** o arquivo distingue reuso e lacuna. Remoto inacessível para a implementação.

### Task N103.1 — Abrir os cortes do Tá Barato sem número padrão

**Entrega:** O painel de operação ganha um campo para cada corte, e o campo nasce vazio.
**Como conferir:** Salvar sem o campo deixa `None`. Salvar um número finito grava esse número. Salvar texto ou infinito recusa e não grava.
**Por quê:** Sem o corte gravado por você, o código não tem como dizer se o papel está barato.

**Detalhe técnico**

depends_on: [N103.0]
files:
  - src/operation_params.py
  - tests/test_operation_params.py

**executor_prompt**:
Acrescente em `DEFAULT_SETTINGS` as chaves do contrato, todas `None`: `tb_pe_max`, `tb_pb_max`, `tb_dy_min`, `tb_roe_min`, `tb_net_debt_ebitda_max`, `tb_net_debt_equity_max`, `tb_dcf_discount_rate`, `tb_dcf_growth`, `tb_dcf_margin_of_safety`. Inclua em `_KNOWN_KEYS` pelo caminho que `DEFAULT_SETTINGS` já alimenta. Valide como os outros números do save: finito. `tb_dcf_margin_of_safety`, se vier preenchida, tem que ser maior ou igual a zero e menor que 1; senão o save recusa. Vazio continua `None`. Não escolha 10, 15, 0,05 nem qualquer outro corte. Não leia `.env`. Não edite `market_opportunities.py`.
Testes: chave ausente no arquivo antigo carrega `None`; número válido grava; `NaN` recusa.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n103-1-no-threshold-literal
        target: src/operation_params.py
        check: 'rg -n "tb_pe_max.: [^N]" src/operation_params.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/operation_params.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_operation_params

**Aceite:** nenhum default numérico novo para essas chaves.

### Task N103.2 — Ler o balanço pelo módulo que já existe no vendor

**Entrega:** Uma função que devolve os fatores do contrato, ou o motivo do que faltou, sem buscar a rede no teste.
**Como conferir:** O teste com JSON falso de companyfacts devolve P/L quando há EPS e preço; devolve `MISSING_EBITDA` quando o conceito de EBITDA não está no JSON; devolve `SEC_USER_AGENT_MISSING` sem chamar o fetcher.
**Por quê:** O vendor já lê o balanço publicado. O laboratório ainda não pede esses conceitos.

**Detalhe técnico**

depends_on: [N103.0]
files:
  - src/ta_barato_fundamentals.py
  - src/original.py
  - tests/test_ta_barato_fundamentals.py
bom_ref: BOM-2

**executor_prompt**:
Em `src/original.py`, crie `load_analyst(repo=None)` que carrega `trader-analyst/facts.py` do mesmo jeito que `load_original` carrega os outros, exigindo chamáveis `user_agent`, `facts_for`, `analyse`, `ticker_ciks`. Não acrescente `analyst` ao dicionário `SCRIPTS` de `load_original`. `LIVE_TRADING_ENABLED` diferente de false continua recusando, como `load_original` já faz.
`src/ta_barato_fundamentals.py`: função pura `evaluate_fundamentals(symbol, price, params, *, companyfacts=None, fetcher=None) -> dict` com `factors` e `reason` na ordem do contrato. Busca o JSON uma vez. Janela anual igual à de `sec_fundamentals` (10-K, 330 a 380 dias). Lista de conceitos fechada no contrato. Não sintetize EBITDA. Não trate tag ausente como zero. Não implemente pares: `reason` chega em `PEER_RULE_UNCONFIRMED` se todo o resto passar. Gordon como no contrato.
Sem `SEC_USER_AGENT` válido segundo `facts.user_agent`, devolva `SEC_USER_AGENT_MISSING` e não chame o fetcher. Não leia arquivo `.env`. Não imprima o agente. Não copie `facts.py`.
Testes 100% com fetcher ou `companyfacts` injetado. Sem rede. Mercado não entra aqui; o ticket é quem recusa B3.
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

**Aceite:** `load_original` segue importando sem `trader-analyst`. Nenhum teste abre socket.

### Task N103.3 — Trocar a definição de barato no ticket

**Entrega:** O ticket de Tá Barato passa a depender dos fatores de balanço. A queda de preço deixa de gerar compra ou venda.
**Como conferir:** Uma queda grande com fundamentos faltando não devolve `DROP_BELOW_RADAR_THRESHOLD`. A venda devolve `SHORT_SIDE_UNCONFIRMED`. A compra com dados completos e cortes gravados devolve `PEER_RULE_UNCONFIRMED` e não cria ticket. O snapshot guarda a amostra de fatores.
**Por quê:** Você definiu barato pelo balanço. A tela de 5% não responde isso.

**Detalhe técnico**

depends_on: [N103.1, N103.2]
files:
  - src/market_opportunities.py
  - src/native_strategy_scan.py
  - tests/test_ta_barato_ticket.py
  - tests/test_native_strategy_scan.py
  - tests/test_n99_long_short_symmetry.py

**executor_prompt**:
`build_ta_barato_ticket`: lado `sell` devolve `{'ok': False, 'reason': 'SHORT_SIDE_UNCONFIRMED'}` sem chamar a SEC e sem chamar `screen_ta_barato_short`. Lado `buy` chama `evaluate_fundamentals`. Se houver `reason`, devolve `ok` falso, o motivo e `factors`. Só se não houver motivo fundamental chama `_compose_ta_barato_levels`. Stop e alvo continuam esse helper. Não use `DROP_RADAR` neste caminho. Pode deixar `inspect` e `screen_ta_barato_short` para o comando de sombra; o ticket não os chama.
Mercado diferente de `US_EQUITY`: `MARKET_FUNDAMENTALS_UNAVAILABLE`, sem HTTP.
No scan nativo, ao gravar `rejections` (chave da N102), a amostra do símbolo pode incluir `factors` quando o ticket devolver esse objeto. Não aumente o teto de 5. Não mude momentum nem reversão média.
Testes: queda de 10% não produz ticket; venda é `SHORT_SIDE_UNCONFIRMED`; compra com fatores ok e peer ainda não confirmado é `PEER_RULE_UNCONFIRMED` e `ok` falso. Nenhum teste novo com `ok` verdadeiro no ticket completo. Não adicione flag de teste que ignore o peer. Atualize `tests/test_n99_long_short_symmetry.py` para exigir o motivo da venda, não um ticket de venda. `orders_sent` permanece 0.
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
  - component: src/timesfm_scan.py
    reuse_as: call
    convergence_check: rg "compose_structural_levels" src/market_opportunities.py

**Aceite:** `DROP_BELOW_RADAR_THRESHOLD` não é mais motivo do ticket. LIVE false.

### Task N103.4 — Mostrar os fatores e o motivo na página

**Entrega:** A lista nativa mostra os fatores calculados e o motivo que impediu o ticket, em português.
**Como conferir:** O HTML do teste, com uma amostra que traz P/L e o motivo de pares sem regra, mostra os dois textos.
**Por quê:** Sem isso você só veria um código cru e não saberia qual fator faltou.

**Detalhe técnico**

depends_on: [N103.3]
files:
  - src/panel_ops_data.py
  - src/panel_ops_html.py
  - tests/test_panel_n103_html.py

**executor_prompt**:
Se `load_native_board` ainda não repassa `factors` dentro de `rejections`, repasse sem recalcular. No HTML do quadro nativo, para cada amostra que trouxer `factors`, mostre o valor ou o motivo daquele fator. Traduza os códigos do contrato (`TB_PE_UNSET`, `MISSING_EBITDA`, `PEER_RULE_UNCONFIRMED`, `SHORT_SIDE_UNCONFIRMED`, `MARKET_FUNDAMENTALS_UNAVAILABLE`, e os demais do contrato) no dicionário de frases que a página já tem. Frase curta, sem número que o código não recebeu. Não busque a SEC na renderização. Não edite `market_opportunities.py`.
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

**Entrega:** Uma página que diz de onde vem cada fator e o que o repositório não tem.
**Como conferir:** Abrir o texto e achar SEC, a ausência de EBITDA em muitos balanços, a ausência de pares e a frase de que a B3 ficou de fora.
**Por quê:** O ticket vai falhar por dado ausente com frequência. Você precisa saber que isso é lacuna, não pane.

**Detalhe técnico**

depends_on: [N103.0]
files:
  - docs/TA-BARATO-FUNDAMENTALS.md

**executor_prompt**:
Escreva `docs/TA-BARATO-FUNDAMENTALS.md` em português com a tabela de fontes deste brief, a decisão do Gordon, a venda e os pares em aberto, e a B3 fora de escopo. Diga que `SEC_USER_AGENT` é variável do serviço, com e-mail de contato, e que o plano não lê `.env`. Não cole agente, chave nem limiar de exemplo. Não apresente a queda de 5% como definição vigente.

**Aceite:** o arquivo não contém segredo nem um P/L padrão.

### Task N103.5 — Rodar a suíte sem rede

**Entrega:** A suíte local fecha sem rede e sem ordem enviada.
**Como conferir:** O comando da suíte termina verde e LIVE segue false.
**Por quê:** A troca de definição mexe em teste antigo de simetria e de ticket.

**Detalhe técnico**

depends_on: [N103.4]
files: []

**executor_prompt**:
Rode `python3 -m unittest discover -s tests` sem rede. Não suba Docker. Não chame a SEC nem a Yahoo. Se um teste antigo ainda esperar ticket de Tá Barato por queda de preço, atualize o teste para o motivo novo e registre o arquivo. Não edite `src/` nesta tarefa. Não crie um caso com `ok` verdadeiro furando `PEER_RULE_UNCONFIRMED`. `orders_sent` não é fill.

**Aceite:** suíte verde, vendor não modificado, LIVE false.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `docs/ROADMAP.md` | ## Sprint N102 — Motivos nativos, dólar em dólar, câmbio à parte |
| `docs/FINDINGS.md` | F-058 |
| `docs/PROJECT-BRIEF.md` | ## Plano de Montagem |
| `docs/.briefs/N102-native-reasons-currency.plan.md` | ## Contrato das recusas |
| `ENGINEERING_RULES.md` | # Engineering rule 1 — REUSE FIRST |
| `.cursor/rules/10-general.mdc` | `LIVE_TRADING_ENABLED` stays false |
| `src/market_opportunities.py` | def build_ta_barato_ticket |
| `src/swing_radar.py` | def sec_fundamentals |
| `src/original.py` | def load_original |
| `src/operation_params.py` | DEFAULT_SETTINGS |
| `src/structural_levels.py` | REASON_PARAMS_UNSET |
| `src/native_strategy_scan.py` | def _ta_barato_opportunities |
| `src/strategy_catalog.py` | UPSTREAM_VENDOR_PIN |

### Contratos afetados

- `operation_settings.json` ganha chaves `tb_*` opcionais, default `None`. Arquivo antigo sem as chaves continua válido.
- `build_ta_barato_ticket` muda o motivo. O formato do ticket quando `ok` é verdadeiro (entrada, stop, alvo, `levels_source`) permanece, e esta sprint não produz esse caso enquanto os pares não tiverem regra.
- `rejections` pode incluir `factors` na amostra. Contagem e teto de cinco símbolos permanecem os da N102.
- Nenhuma coluna nova. Nenhuma ordem. `LIVE_TRADING_ENABLED` permanece false.
- B3 não ganha fonte de balanço.

### Assumido

- O lado da venda do Tá Barato (o espelho “Tá caro”) não foi definido por você. Esta sprint não grava fórmula de venda. O ticket de venda devolve `SHORT_SIDE_UNCONFIRMED`. Confirme a regra numa conversa seguinte antes de qualquer patch de venda.
- A comparação relativa não tem conjunto de pares nem conta (mediana, desconto, outro). Esta sprint não interpreta `tb_peer_rule`. A compra devolve `PEER_RULE_UNCONFIRMED` mesmo com os outros fatores preenchidos. Confirme a regra antes de uma tarefa que emita ticket.
- Estas duas hipóteses não autorizam editar `src/` para inventar a venda nem os pares. As tarefas desta sprint só gravam a recusa.

### O que só você faz

1. Gravar `SEC_USER_AGENT` no serviço, com um e-mail de contato, como a SEC pede. Sem isso a leitura nem começa.
2. Gravar no painel cada corte (P/L, P/VP, dividendo, ROE, as duas dívidas, taxa, crescimento e margem de segurança). Vazio bloqueia.
3. Gravar também os parâmetros de estrutura, se ainda estiverem vazios. Stop e alvo dependem deles.
4. Responder como a venda deve funcionar.
5. Responder qual é a regra da comparação com pares e de onde vem a lista de pares.
6. Se existir uma fonte de balanço da B3 que você queira usar, dizer qual é. Hoje não há nenhuma no repositório, e a B3 fica de fora.
