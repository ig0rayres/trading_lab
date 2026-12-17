# Tá Barato — fundamentos e lacunas (N103)

Página para o operador: de onde vêm os números da estratégia **Tá Barato**, o que o repositório **não** entrega pronto, e o que depende **só de você** no painel e no serviço.

`LIVE_TRADING_ENABLED` continua **false**. Esta sprint não envia ordem nem liga conta real.

## O que a estratégia faz nesta sprint

Na **compra**, o sistema lê o balanço do **próprio papel** (ações americanas com dados na SEC), compara cada fator com os **cortes que você gravou** e, quando aplicável, com a **história dessa mesma empresa** — não com setor nem com lista de concorrentes.

Cada corte numérico no painel é **obrigatório**: campo vazio vira motivo explícito e **não** gera ticket. O código **não** inventa limiar de fábrica.

Entrada, stop e alvo, quando um ticket de compra fecha, continuam saindo da **estrutura** que você já configura (`compose_structural_levels`), como nas outras estratégias nativas.

## Só compra (exceção à meta long e short)

A plataforma busca, em geral, estratégias que operem **compra e venda**. **Tá Barato é exceção deliberada:** nesta sprint é **somente compra**.

- Pedido de **venda** devolve o motivo `TB_LONG_ONLY` **antes** de qualquer busca na SEC ou no Yahoo.
- Não há espelho “Tá caro” nem ticket de venda por fundamentos nesta entrega.
- Papel que não passa nos cortes **não** vira ordem pelo lado oposto.

As demais estratégias seguem nos dois lados; esta não.

## Comparação com a história do próprio papel

A leitura relativa é **interna à empresa**:

- O P/L e o P/VP de hoje são confrontados com a **média ou a mediana** (você escolhe no painel) dos múltiplos históricos **válidos** daquele símbolo.
- Janela de preço histórico, quantidade mínima de pontos anuais, estatístico (`mean` / `median`) e desconto contra a referência são **parâmetros seus**, todos obrigatórios. Vazio bloqueia com `TB_HISTORY_PARAMS_UNSET`. Poucos pontos válidos bloqueiam com `TB_HISTORY_INSUFFICIENT`.
- **Não** há chave de pares, cesta nem benchmark de setor neste contrato.

## Desconto de fluxo de caixa (Gordon)

O desconto de fluxo de caixa desta sprint é **Gordon de um estágio**, travado no plano:

- **Caixa livre** = fluxo de caixa das operações menos capex (último ano comparável nos conceitos us-gaap abaixo).
- Você grava **taxa de desconto**, **crescimento** e **margem de segurança** no painel. Se a taxa não for maior que o crescimento, o motivo é `DCF_RATE_NOT_ABOVE_GROWTH`.
- O preço precisa ficar **abaixo** do valor por ação derivado do modelo, após a margem de segurança que você definiu (`TB_DCF_ABOVE_VALUE` se não passar).

## Agente da SEC (`SEC_USER_AGENT`)

A SEC exige um **User-Agent** identificável, em geral com **e-mail de contato**.

- No serviço **`trading-lab`**, defina a variável de ambiente **`SEC_USER_AGENT`** (valor com seu contato, conforme a política da SEC).
- O módulo vendido `trader-analyst/facts.py` lê essa variável via `user_agent`. Sem agente válido, o motivo é **`SEC_USER_AGENT_MISSING`** e **nenhuma** chamada HTTP à SEC é feita.
- Este plano e o código de produção **não leem** arquivo `.env` da sua máquina; o que vale é o que está configurado no **ambiente do serviço**.

Não documente nem cole aqui o valor do agente, chaves de API nem connection strings.

## Uma busca por símbolo na compra

Em cada avaliação de **compra** elegível, o fluxo usa **uma** resposta `companyfacts` por símbolo e deriva os fatores da tabela abaixo. Testes podem injetar fetcher e barras; em produção, dado ausente vira motivo — é **lacuna de dado ou parâmetro**, não “pane” genérica.

## Tabela de fontes dos fatores

| Fator | Conta | Fonte | Se faltar |
|-------|-------|-------|-----------|
| Preço atual | Último fechamento que o ticket já recebe | — | `NO_BARS` (como hoje) |
| P/L atual | Preço / lucro por ação dos últimos doze meses | `analyse` → `ttm.eps_diluted` | `MISSING_EPS`; EPS ≤ 0 → `PE_EPS_NOT_POSITIVE` |
| P/VP atual | Preço / (patrimônio / ações) | `facts_for` em `StockholdersEquity` e `CommonStockSharesOutstanding` (ações, não USD), último 10-K | `MISSING_BOOK` ou `MISSING_SHARES` |
| História do P/L | Em cada fim de período anual: fechamento na data ou pregão anterior; EPS = soma de quatro trimestres de `series` (`eps_diluted`) com o mesmo teto de dias usado em `analyse` | `facts.series` + barras Yahoo na janela que você gravou | Ponto inválido não entra; amostra curta → `TB_HISTORY_INSUFFICIENT` |
| História do P/VP | Em cada fim de 10-K: fechamento / (patrimônio / ações) instantâneos daquele `end` | Lista de `facts_for`, agrupada no código novo em `src/ta_barato_fundamentals.py` | Idem |
| Dividendo | Dividendo por ação / preço | `CommonStockDividendsPerShareDeclared`; se não existir, `PaymentsOfDividendsCommonStock` / ações | `MISSING_DIVIDEND` |
| ROE | Lucro líquido dos últimos doze meses / patrimônio | Lucro de `analyse`; patrimônio como acima | `MISSING_ROE_INPUTS`; patrimônio ≤ 0 → `ROE_EQUITY_NOT_POSITIVE` |
| Dívida líquida | Longo prazo + parcela corrente + empréstimos curtos − caixa | `LongTermDebt`, `LongTermDebtCurrent`, `ShortTermBorrowings`, `CashAndCashEquivalents` | Ausência → `MISSING_DEBT` ou `MISSING_CASH` (ausência **não** vira zero) |
| EBITDA | Valor publicado | Somente `EarningsBeforeInterestTaxesDepreciationAndAmortization` | `MISSING_EBITDA` (não se soma depreciação artificialmente) |
| DCF (Gordon) | Valor intrínseco por ação | `NetCashProvidedByUsedInOperatingActivities` menos `PaymentsToAcquirePropertyPlantAndEquipment` | `MISSING_CASH_FLOW` |

**Janela dos fatos anuais de duração:** formulário **10-K**, entre **330 e 380 dias** de duração — mesmo critério já usado em `sec_fundamentals` em `src/swing_radar.py`.

**Preço histórico:** a janela é o texto que você grava em `tb_history_window`, repassado ao scanner (`chart_path` + `yahoo_get` + `series_from_result` via `load_original`). Não reutiliza o intervalo fixo de nove meses do swing radar nem os `RANGES` curtos do feed v4 para este fim.

## O que o vendor `facts.py` já cobre — e o que não cobre

O pin do vendor é o do repositório mãe (`trader-analyst/facts.py`). O arquivo **não é editado** nesta sprint; só é **chamado**.

| Função | Papel |
|--------|--------|
| `user_agent` | Lê `SEC_USER_AGENT` |
| `facts_for(companyfacts, concept, …)` | Lista crua de um conceito us-gaap (não só o catálogo `CONCEPTS`) |
| `periods(facts)` | Mapa por intervalo com `start`; fatos **instantâneos** (sem `start`) ficam de fora |
| `series(companyfacts, key)` | Série trimestral, **somente** chaves em `CONCEPTS` |
| `analyse(companyfacts, quarters=…)` | Trimestres recentes + `ttm.eps_diluted`; **não** é histórico longo sozinho |
| `ticker_ciks` | Mapa emissor → CIK |

`CONCEPTS` inclui receita, custos, lucros e `eps_diluted`. **Não** inclui ações em circulação, dividendo, patrimônio, EBITDA, dívida, caixa, fluxo nem capex — esses entram via `facts_for` com tags fechadas neste plano.

### Lacuna: patrimônio e `facts.series`

- `facts.series` atende **EPS trimestral** (`eps_diluted`) para montar o histórico de P/L do próprio papel.
- **Nenhum callable do vendor devolve série pronta de patrimônio (valor contábil).**
  - `series` **recusa** tag fora de `CONCEPTS`.
  - `periods` **descarta** fatos sem `start`; patrimônio (`StockholdersEquity`) e ações (`CommonStockSharesOutstanding`) costumam ser **instantâneos**.
- O caminho mínimo no produto: usar `facts_for`, agrupar por data de fim (`end`), ficar com o arquivamento mais recente (`filed`, `accn`) em **10-K**, no módulo novo `src/ta_barato_fundamentals.py` — **sem** colocar a tag em `CONCEPTS` no vendor.

Quando o ticket falha por dado de balanço ou parâmetro vazio, trate como **comportamento esperado** até você preencher cortes ou até existir fonte — não como falha intermitente do serviço.

## B3 fora de escopo

**Não há fonte de balanço da B3 no repositório.** Papéis **B3** não entram nesta análise de fundamentos.

Se o fluxo de Tá Barato for chamado para mercado que não é ação americana com SEC, o motivo é **`MARKET_FUNDAMENTALS_UNAVAILABLE`** — **sem** HTTP à SEC ou ao Yahoo para esse caso.

Se no futuro você quiser usar uma fonte de balanço da B3, precisa **indicar qual fonte** e tratar em sprint própria; hoje o código não a possui.

## O que só você grava (resumo)

1. **`SEC_USER_AGENT`** no serviço, com e-mail de contato válido.
2. **Cada corte** no JSON de operação: P/L máximo, P/VP máximo, dividend yield mínimo, ROE mínimo, limites de dívida líquida (EBITDA e patrimônio), taxa, crescimento e margem de segurança do DCF, mais os quatro campos da **história do próprio papel** (janela, pontos mínimos, média ou mediana, desconto). Vazio bloqueia.
3. **Parâmetros de estrutura** (detector, barras, zigzag, ATR) se ainda estiverem vazios — sem eles stop e alvo estruturais não fecham.

O painel de recusas (N102) pode mostrar amostra dos **fatores** calculados ou faltantes; a ordem dos motivos segue o contrato da sprint N103 no plano técnico.

## Referência técnica

Detalhe completo de contratos, motivos e tarefas: `docs/.briefs/N103-ta-barato-fundamentals.plan.md`.