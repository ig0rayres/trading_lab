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
sprint_id: N102
category: N
planner: planejador-melhorias
status: draft
plan_only: true
titulo_humano: O painel explica o vazio e o dólar fica em dólar
review: pendente
sprint_atual: N102
next_sprint: N103
open_decision:
  - Lado venda do Tá Barato (espelho Tá caro) — sprint N103, sem fórmula nesta N102
  - Regra da comparação com pares — sprint N103
operator_locked:
  - Data 2026-12-17
  - LIVE_TRADING_ENABLED permanece false
  - Limite americano gravado e editado em dólar; limite B3 permanece em reais
  - Nenhuma conversão silenciosa da linha antiga de centavos de real para dólar
  - Câmbio ao vivo só onde uma conta mistura as duas moedas
  - Faixa do câmbio continua 2 a 12, a que paper_audit já usa
  - Cotação velha acima de 3600 segundos não entra na conta
  - Amostra de recusa limitada a 5 símbolos por motivo, só para a página
  - Sem limiar novo de estratégia
  - Vendor não é editado
git_first:
  worktree_head: d90470a39dfb6dbd4e415da618731629cfae8079
  branch: front/signals-fx-value
  origin_main: d90470a39dfb6dbd4e415da618731629cfae8079
  vendor_checkout_sha: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  vendor_path: /home/igor/cursor/trading-lab/vendor/day-trader-skill
  github_head_matches_pin: true
  verified_by_parent: 2026-12-15
  next_sprint_id_mcp: "docs/FRAMEWORK-ROADMAP.md nao encontrado; IDs N102 e N103 = maior N do docs/ROADMAP.md (N101) + 1 e + 2"
---

# Sprint N102 — Motivos nativos, dólar em dólar, câmbio à parte

> Rascunho `/pmo plan` · worktree `signals-fx-value` · branch `front/signals-fx-value` · base `origin/main` `d90470a` · `plan_only: true`
> A sessão desta frente aponta `sprint_atual=N102` com fase `planning`. Execução espera a revisão do plano.
> `LIVE_TRADING_ENABLED` permanece false. O vendor não é editado.
> A sprint seguinte, N103, troca a definição de Tá Barato. Não entra neste código.

## Classificação

Categoria **N**. O pedido mistura dois defeitos já lidos no código (motivo jogado fora; taxa 5) com uma mudança de moeda que pede coluna nova. A mudança de moeda manda no tipo: é feature com dados, e o desenho da tabela está fechado aqui porque o produto já está na fase 10 e o operador travou a regra em 2026-12-17. Não houve parada para fase anterior. Achados novos vão para `docs/FINDINGS.md` (F-055, F-056, F-057), no mesmo hábito da N101. O MCP `next_sprint_id` não achou `docs/FRAMEWORK-ROADMAP.md` neste repositório; o número sai do maior `## Sprint N` de `docs/ROADMAP.md`.

```yaml
category: N
subtype: feature-com-dominio
confidence: alta
plan_only: true
sprint_atual: N102
sprint_size: large
one_pr: true
one_deploy: trading-lab
live_trading: false
paper_demo_authorized: true
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
decisions_locked_on: 2026-12-17
phase_review: embutida nesta sprint (migration 004, sem backfill)
```

> Status: planejada
> titulo_humano: O painel explica o vazio e o dólar fica em dólar
> plan_only: true

### Em uma frase

O painel passa a dizer por que as estratégias nativas não acharam nada, os limites americanos ficam em dólar, os da B3 ficam em reais, e o câmbio do dia só entra onde as duas moedas precisam se encontrar.

### O que muda para você

- A lista nativa vazia mostra a contagem de motivos e alguns símbolos, e a prontidão avisa quando os parâmetros de estrutura estão vazios.
- Você digita o limite da conta americana em dólar. O valor antigo em reais continua na tabela e não vira dólar sozinho.
- O limite da B3 continua em reais.
- A página mostra o câmbio, a hora e um aviso se ele estiver fora da faixa ou velho. Sem câmbio válido, nenhuma conta usa a taxa 5.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Motivo por estratégia quando a lista nativa vem vazia | Abrir o painel e ver a contagem e uma amostra de símbolos, em vez de só zero |
| 2 | Aviso quando os parâmetros de estrutura estão vazios | Na prontidão, ler que a reversão média e os tickets estruturais esperam você gravar esses campos |
| 3 | Limites da conta americana gravados em dólar, sem converter o valor antigo | Digitar um limite em dólar e ver esse número; o valor antigo em reais segue visível e não vira dólar sozinho |
| 4 | Limites da B3 continuam em reais | O campo em reais da B3 permanece em reais |
| 5 | Câmbio do dia, com hora, faixa e aviso se estiver velho | Na página, ver a cotação, a hora e um aviso se ela estiver fora da faixa de 2 a 12 ou com mais de uma hora |
| 6 | A taxa 5 deixa de entrar quando a variável está vazia | Sem a variável e sem cotação válida, o tamanho da ordem não usa 5 |
| 7 | Roteiro do que continua com você | Abrir o roteiro e achar estrutura, volume do TradingView, banco, chave da Collective2, venda na corretora e a digitação dos limites em dólar |

## O que é código e o que é você

| Item | Tipo | Diagnóstico | Tarefa |
|------|------|-------------|--------|
| Lista nativa com zero e sem motivo | Código | `built['ok']` falso descarta `reason` em `_ta_barato_opportunities`, `_mean_reversion_opportunities` e `_momentum_opportunities` | N102.1, N102.8, N102.9 |
| Parâmetros de estrutura vazios | Você grava + aviso na página | `operation_params.DEFAULT_SETTINGS` deixa detector, pivô, M e K em `None` desde a N98.3 | N102.8, N102.9, roteiro N102.10 |
| Taxa 5 com variável vazia | Código | `operation_params.py` linhas 289, 347 e 437 | N102.2, depois N102.3 |
| Moeda do limite | Código + você digita o dólar | `control_flags` em centavos de real; `us_paper_limits` divide pela taxa; `POST /api/triggers` grava essa divisão | N102.4, N102.3, N102.6, N102.9 |
| Câmbio buscado | Código | `paper_audit.validate_env` recusa cotação buscada | N102.5, uso em N102.3 e na página |

## Git First

Pin do vendor, já conferido em 2026-12-15 e igual a `UPSTREAM_VENDOR_PIN` em `src/strategy_catalog.py`: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Checkout local citado pelo operador: `/home/igor/cursor/trading-lab/vendor/day-trader-skill`. Frente `front/signals-fx-value` em `d90470a39dfb6dbd4e415da618731629cfae8079`, igual a `origin/main` (N101 mergeada, PR #125). Esta rodada de plano não repetiu `git ls-remote`. A tarefa N102.0 repete a conferência antes de editar `src/`. Se o pin divergir, a implementação para.

`src/original.py` continua carregando entry, exit, risk, budget e scanner. Esta sprint não copia esses módulos e não acrescenta `trader-analyst` (isso é a N103).

### Inventário de reuso

| Capacidade | Onde está | Decisão |
|------------|-----------|---------|
| Coleta nativa e snapshot | `src/native_strategy_scan.py` `persist_opportunities_snapshot`, `_persist_status` | Estender com `rejections`. Não criar outro scanner |
| Motivo já devolvido pelo ticket | `build_ta_barato_ticket`, `build_mean_reversion_ticket`, `build_momentum_ticket` | Só ler `reason` quando `ok` é falso. Não mudar a regra de entrada nesta sprint |
| Quadro nativo | `src/panel_ops_data.py` `load_native_board`; `src/panel_ops_html.py` `_n101_native_board_html` | Estender as chaves `native_board` |
| Estrutura vazia | `src/operation_params.py` `DEFAULT_SETTINGS`; `src/structural_levels.py` `STRUCTURE_PARAMS_UNSET` | Avisar. Não preencher padrão |
| Centavos e vista em dólar da N101 | `src/risk_control_flags.py` `us_paper_limits`, `brl_from_cents` | A vista americana deixa de dividir centavos de real. A B3 continua em `brl_from_cents` |
| Gravação auditada | `src/v4_web_dashboard.py` `apply_trigger_patch` | Reusar. O campo `*_usd` passa a gravar centavos de dólar, sem taxa |
| Cliente Yahoo já existente | `src/v4_equity_feed.py` `ENDPOINT`, `_fetch_yahoo_chart_json` | Nova função só para `USDBRL=X`. `parse_chart` continua exigindo `EQUITY` ou `ETF` |
| Faixa do câmbio | `src/paper_audit.py` `validate_env` (2 a 12) | Reusar a faixa. A frase que proíbe buscar câmbio sai, por decisão do operador |
| Ledger | `src/ledger_migrate.py`, `migrations/003_*` | Migration `004`, no mesmo estilo, sem `UPDATE` de backfill |
| Checagem upstream | `trader-risk/check.py` via `src/original.py` | Não reimplementar. O portão só muda o dicionário que já passa |

Lacuna: não existe coluna de limite em dólar, não existe cotação buscada, e o snapshot nativo não guarda o motivo quando o ticket volta `ok` falso.

## Contrato da moeda

Tabela `control_flags`. Migration `004_us_limits`:

- Colunas novas, `bigint NULL`, sem `DEFAULT` e sem `UPDATE`: `us_capital_cents`, `us_max_risk_per_trade_cents`, `us_max_aggregate_risk_cents`, `us_max_daily_loss_cents`, `us_max_weekly_loss_cents`, `us_prodigy_risk_cents`.
- As colunas antigas (`capital_cents`, `max_risk_per_trade_cents`, e as demais de centavos) continuam em reais e servem à B3.
- Nenhuma linha existente é reescrita. NULL significa limite americano ainda não confirmado por você.

`us_paper_limits(flags, fx, equity_usd=None)` mantém a assinatura. `fx` deixa de dividir centavos de real.

- Perda por operação, diária, semanal, agregada e Prodígio saem de `us_*_cents / 100` quando o inteiro não é NULL.
- Se qualquer uma dessas cinco estiver NULL, `limits_currency` é `unconfirmed` e esses valores ficam ausentes. O portão recusa com `LIMITS_CURRENCY_UNCONFIRMED`. Não usa `TIGHT_DEFAULTS` como se fossem dólares.
- `capital_usd` é o patrimônio da corretora quando ele é maior que zero (`broker_equity`). Senão, `us_capital_cents / 100` (`explicit_usd`). Senão, ausente (`unconfirmed`). Patrimônio sozinho não libera a ordem: a perda por operação precisa estar confirmada.
- `max_open_positions` continua o inteiro da linha.
- O retorno inclui `brl_cents` com as chaves antigas, para a B3.
- B3 em `signal_paper_runner._parallel_usd_limits`, quando `price_in_brl` é verdadeiro: teto e perda saem de `brl_from_cents` das colunas antigas. Não multiplica o dólar pela taxa.

`POST /api/triggers`: as chaves `capital_usd_fallback`, `max_risk_per_trade_usd`, `max_daily_loss_usd`, `max_weekly_loss_usd`, `max_aggregate_risk_usd` e `prodigy_risk_usd` gravam as colunas `us_*_cents` com `dólar * 100`, arredondando ao centavo. Sem taxa nessa conta. As colunas em reais não são alteradas por essas chaves.

## Contrato do câmbio

Função nova em `src/v4_equity_feed.py`: `fetch_usd_brl_quote(*, opener=None, now_seconds=None, env=None) -> dict`.

- Símbolo único `USDBRL=X`. URL no `ENDPOINT` que já existe. `quote` com `safe='=.'`.
- Não passa por `validate_symbol` nem por `parse_chart`. O teste de `parse_chart` continua recusando `instrumentType` `CURRENCY` para ação.
- Lê `regularMarketPrice` e `regularMarketTime`. `instrumentType` diferente de `CURRENCY` devolve `UNSUPPORTED_INSTRUMENT` e não inventa preço.
- Faixa: menor que 2 ou maior que 12 devolve `FX_OUT_OF_RANGE`. Constantes no mesmo arquivo; `paper_audit.validate_env` passa a usar essas constantes.
- Sem hora, ou com idade maior que `FX_STALE_AFTER_SEC = 3600`, devolve `FX_STALE`.
- `LIVE_TRADING_ENABLED` diferente de false devolve erro e não busca.
- Teste usa `opener` falso. Sem rede.

Precedência, em `paper_audit.validate_env` e em `operation_params` onde ainda existe conversão de verdade (patrimônio americano mostrado em reais):

1. `USD_BRL_REFERENCE` definida e dentro da faixa: usa esse número e não chama a rede.
2. Senão, a cotação com status `ok`.
3. Senão, `FX_MISSING`, `FX_STALE` ou `FX_OUT_OF_RANGE`. Nunca o texto `'5'`.

A frase `explicit BRL per USD, not fetched or guessed` deixa de ser a regra. O comentário do módulo registra a decisão de 2026-12-17: cotação pública é permitida; chute continua proibido.

`resolve_notional_cap_usd` deixa de dividir o nocional padrão em reais pela taxa. Com limite americano confirmado, o teto é esse dólar. Sem confirmação, devolve `0.0`, no mesmo espírito de `resolve_max_loss_usd` quando falta câmbio.

## Contrato das recusas

`rejections` no `native_strategy_opportunities.json` e no `native_strategy_scan.json`:

```json
{"ta_barato": {"REVERSAL_UNCONFIRMED": {"count": 128, "sample": ["AAPL"]}}}
```

- `count` é o total. `sample` guarda até `REJECTION_SAMPLE_CAP = 5` símbolos, na ordem em que apareceram, sem repetir.
- Cada lado com `ok` falso entra com `built['reason']` ou `NO_SIGNAL`.
- `collect_errors` continua para falha de coleta e exceção. Não duplicar o mesmo fato nos dois lugares.
- Teto de 5 é de página, não de estratégia.

Aviso de estrutura, no pacote do painel, lendo `load_settings`: se `structure_detector`, `structure_pivot_bars`, `structure_zigzag_m` ou `structure_atr_k` for `None`, `structure_params_unset` é verdadeiro e `structure_params_missing` lista os campos. A página diz que a reversão média e os tickets com stop e alvo estruturais esperam esses campos. Não grava padrão.

## Ondas

Arquivos disjuntos dentro da onda. `depends_on` serializa.

0. `N102.0`, `N102.10`
1. `N102.1`, `N102.2`, `N102.4`, `N102.5`
2. `N102.3`
3. `N102.6`, `N102.8`
4. `N102.9`, `N102.12`
5. `N102.11`

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Depende de | Arquivos |
|--------|---------|--------|------------|----------|
| [ ] | P | N102.0 Registrar a base e o reuso | — | `docs/.briefs/N102-GIT-FIRST-REUSE.md` |
| [ ] | M | N102.1 Gravar o motivo quando a estratégia recusa o símbolo | N102.0 | `src/native_strategy_scan.py`, `tests/test_native_strategy_scan.py` |
| [ ] | M | N102.2 Tirar a taxa 5 do caminho sem cotação | N102.0 | `src/operation_params.py`, `tests/test_operation_params.py` |
| [ ] | M | N102.4 Abrir colunas de limite em dólar sem copiar o real | N102.0 | `migrations/004_us_limits_up.sql`, `migrations/004_us_limits_down.sql`, `src/ledger_migrate.py`, `tests/test_ledger_migration.py` |
| [ ] | M | N102.5 Buscar o câmbio do dia com faixa e validade | N102.0 | `src/v4_equity_feed.py`, `src/paper_audit.py`, `tests/test_v4_fx_quote.py`, `tests/test_paper_audit.py` |
| [ ] | M | N102.3 Ler o limite americano em dólar e o da B3 em reais | N102.2, N102.4, N102.5 | `src/risk_control_flags.py`, `src/gate_b_risk.py`, `src/signal_paper_runner.py`, `src/operation_params.py`, `tests/test_risk_control_flags.py`, `tests/test_gate_b_risk.py`, `tests/test_signal_paper_runner.py`, `tests/test_operation_params.py` |
| [ ] | M | N102.6 Gravar o limite americano em centavos de dólar | N102.3 | `src/v4_web_dashboard.py`, `tests/test_panel_triggers.py` |
| [ ] | M | N102.8 Levar recusa, estrutura e câmbio para o pacote da página | N102.1, N102.3, N102.5 | `src/panel_ops_data.py`, `tests/test_panel_n102_data.py`, `tests/test_panel_n101_data.py`, `tests/test_panel_paper_readiness.py` |
| [ ] | M | N102.9 Mostrar recusa, estrutura, moeda e câmbio na página | N102.6, N102.8 | `src/panel_ops_html.py`, `tests/test_panel_n102_html.py`, `tests/test_panel_n101_html.py`, `tests/test_panel_html_baseline.py` |
| [ ] | P | N102.10 Escrever o roteiro do que só o operador faz | N102.0 | `docs/NATIVE-FX-OPERATOR.md` |
| [ ] | M | N102.12 Um leitor de câmbio só, com a cotação ao vivo primeiro | N102.1, N102.5, N102.6, N102.8 | `src/paper_audit.py`, `src/native_strategy_scan.py`, `src/panel_ops_data.py`, `src/signal_copy.py`, `src/timesfm_scan.py`, `src/v4_decision_cycle.py`, `src/v4_run_once.py`, `src/v4_signal_intelligence.py`, `src/v4_web_dashboard.py`, `tests/test_fx_resolver.py`, `tests/test_paper_audit.py` |
| [ ] | P | N102.11 Rodar a suíte sem rede | N102.9, N102.12 | nenhum arquivo de produto |

## Tarefas

### Task N102.0 — Registrar a base e o reuso

**Entrega:** Inventário com o commit da frente, o commit do vendor e a frase de que o risco continua no upstream.
**Como conferir:** Abrir o inventário e ver o pin igual ao que esta sprint cravou, mais a lista do que será reusado.
**Por quê:** A regra do repositório manda cravar o commit antes de mexer no limite e no scanner.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N102-GIT-FIRST-REUSE.md

**executor_prompt**:
Regrave o Git First antes de editar `src/`. Confirme o SHA em `UPSTREAM_DIR` (checkout `/home/igor/cursor/trading-lab/vendor/day-trader-skill` se `UPSTREAM_DIR` não estiver definido) e `git ls-remote https://github.com/Jakeschincariol/day-trader-skill HEAD`. Se divergir de `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, pare.
Registre: `src/original.py` não carrega `trader-analyst` nesta sprint; `us_paper_limits` hoje divide centavos de real; `paper_audit.validate_env` recusa câmbio buscado; `parse_chart` recusa instrumento que não seja `EQUITY` ou `ETF`. Não edite o vendor. Não leia `.env`.
reuse_targets:
  - component: src/original.py
    reuse_as: call
    convergence_check: rg "trader-risk" src/original.py
  - component: src/strategy_catalog.py
    reuse_as: call
    convergence_check: rg "UPSTREAM_VENDOR_PIN" src/strategy_catalog.py

**Aceite:** o arquivo cita os dois SHA e que a N103 é quem carrega `facts.py`. Remoto inacessível vira a frase `Git First remoto não verificado` e a implementação para.

### Task N102.1 — Gravar o motivo quando a estratégia recusa o símbolo

**Entrega:** O arquivo da leitura nativa passa a trazer, por estratégia, quantas vezes cada motivo apareceu e até cinco símbolos de exemplo.
**Como conferir:** Um teste com ticket `ok` falso grava a contagem e a amostra nos dois JSON, e a lista de oportunidades continua vazia.
**Por quê:** Hoje a recusa some e a página só consegue dizer zero.

**Detalhe técnico**

depends_on: [N102.0]
files:
  - src/native_strategy_scan.py
  - tests/test_native_strategy_scan.py

**executor_prompt**:
Em `_ta_barato_opportunities`, `_mean_reversion_opportunities` e `_momentum_opportunities`, quando o ticket volta `ok` falso, acumule `rejections[strategy_key][reason]` com `count` e `sample`. `reason` é `built['reason']` ou `NO_SIGNAL`. Cada lado conta. `REJECTION_SAMPLE_CAP = 5`. Não apague `collect_errors`. Exceção e barra ausente continuam só em `collect_errors`.
`persist_opportunities_snapshot` grava a chave `rejections`. `_persist_status` grava a mesma chave em `native_strategy_scan.json` (no `--submit`, copie do snapshot se ele tiver a chave).
Não mude `DROP_RADAR`, não preencha estrutura, não chame a rede no teste. Não edite `panel_ops_data.py` nem `market_opportunities.py` (a definição de Tá Barato é a N103).
Teste: dois símbolos com `ok` falso e motivos diferentes geram contagens certas; o sexto símbolo do mesmo motivo não entra na amostra; `collect_errors` de `NO_BARS` permanece. `orders_sent` do resultado continua 0.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-1-no-live
        target: src/native_strategy_scan.py
        check: 'rg -n "LIVE_TRADING_ENABLED\\s*=\\s*true" src/native_strategy_scan.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/native_strategy_scan.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_native_strategy_scan

**Aceite:** testes deste arquivo verdes. Nenhum limiar novo.

### Task N102.2 — Tirar a taxa 5 do caminho sem cotação

**Entrega:** Com a variável de câmbio vazia, o código não usa mais a taxa 5.
**Como conferir:** O teste sem a variável não devolve patrimônio em reais nem nocional calculado com 5. A chave de cache não contém `5` nesse caso.
**Por quê:** Três pontos ainda tratam o vazio como se a taxa fosse 5.

**Detalhe técnico**

depends_on: [N102.0]
files:
  - src/operation_params.py
  - tests/test_operation_params.py

**executor_prompt**:
Troque só os três `env.get('USD_BRL_REFERENCE', '5')`:
- `_equity_cache_key` (~289): vazio vira o sufixo `missing`.
- `_fetch_paper_equity_brl` (~347): use `_fx_decimal_from_env`. Sem taxa, devolva `None, 'FX_MISSING'`. Não multiplique.
- `resolve_notional_cap_usd` (~437): sem taxa, devolva `0.0`. Não divida `_DEFAULT_NOTIONAL_BRL`.
Não chame Yahoo nesta tarefa (a cotação entra em N102.3, que depende desta). Não mude `us_paper_limits`. Não leia `.env`. Não crie limiar.
Testes: variável ausente não produz `1000` (5000/5) nem cache `:5`. Variável `5` explícita continua válida dentro da faixa que `_fx_decimal_from_env` já aceita.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-2-no-default-five
        target: src/operation_params.py
        check: 'rg -n "USD_BRL_REFERENCE'', ''5''|USD_BRL_REFERENCE\", ''5''" src/operation_params.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/operation_params.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_operation_params

**Aceite:** os três defaults sumiram. `LIVE_TRADING_ENABLED` não é ligado.

### Task N102.4 — Abrir colunas de limite em dólar sem copiar o real

**Entrega:** O banco ganha colunas de limite em dólar, vazias, e o valor em reais permanece onde está.
**Como conferir:** O teste da migration mostra as colunas novas e a ausência de um `UPDATE` que as preencha a partir dos centavos de real.
**Por quê:** Converter a linha atual em silêncio faria o dólar herdar um número que estava em reais.

**Detalhe técnico**

depends_on: [N102.0]
files:
  - migrations/004_us_limits_up.sql
  - migrations/004_us_limits_down.sql
  - src/ledger_migrate.py
  - tests/test_ledger_migration.py
bom_ref: BOM-4

**executor_prompt**:
Siga o par `003_signal_provider_approvals_up.sql` / `_down.sql` e `ledger_migrate.apply/rollback/status`.
Versão `004_us_limits`. Up: `ALTER TABLE control_flags ADD COLUMN IF NOT EXISTS` para `us_capital_cents`, `us_max_risk_per_trade_cents`, `us_max_aggregate_risk_cents`, `us_max_daily_loss_cents`, `us_max_weekly_loss_cents`, `us_prodigy_risk_cents`, todas `bigint NULL`. Sem `DEFAULT`. Sem `UPDATE`. Sem `INSERT`. Down: `DROP COLUMN IF EXISTS` só dessas seis, na ordem inversa.
`apply` roda 004 depois de 003. `rollback` desfaz 004 antes de 003. `status` ganha `us_limits_applied`.
Testes no estilo de `test_003_up_creates_signal_provider_approvals_only`: o up contém as seis colunas; o up não contém `UPDATE`; o down não derruba `capital_cents`. Não exija Postgres real se os testes atuais leem o SQL. Não leia `.env`. Não rode a migration contra o banco de produção.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-4-no-secret-sql
        target: migrations/004_us_limits_up.sql
        check: 'rg -n "PASSWORD|API_KEY|SECRET" migrations/004_us_limits_up.sql migrations/004_us_limits_down.sql && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/ledger_migrate.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_ledger_migration

**Aceite:** testes de migration verdes. Nenhuma coluna antiga removida no up.

### Task N102.5 — Buscar o câmbio do dia com faixa e validade

**Entrega:** Uma cotação dólar/real com hora, que a auditoria paper usa quando você não gravou a taxa, e que recusa número fora da faixa ou velho.
**Como conferir:** O teste com resposta falsa aceita um preço dentro de 2 a 12 e com hora recente; recusa 1,99, 12,01 e hora antiga. Com a variável preenchida, o teste não chama a rede.
**Por quê:** Você pediu câmbio ao vivo, separado do limite. A regra antiga proibia buscar.

**Detalhe técnico**

depends_on: [N102.0]
files:
  - src/v4_equity_feed.py
  - src/paper_audit.py
  - tests/test_v4_fx_quote.py
  - tests/test_paper_audit.py
bom_ref: BOM-1

**executor_prompt**:
Implemente `fetch_usd_brl_quote` conforme o contrato do câmbio deste brief. Reuse `ENDPOINT`, `MAX_BYTES`, timeout 10 e o User-Agent já escrito. Não altere a condição `instrumentType not in ('EQUITY', 'ETF')` de `_chart_result_meta` nem de `parse_chart`.
`paper_audit.validate_env`: se `USD_BRL_REFERENCE` existir, mantenha a checagem de número e a faixa, agora via as constantes novas. Se não existir, chame a cotação. Status diferente de `ok` levanta `ValueError` com o código (`FX_MISSING`, `FX_STALE`, `FX_OUT_OF_RANGE`, `UNSUPPORTED_INSTRUMENT`). Não use `'5'`. Atualize o docstring: a decisão de 2026-12-17 permite cotação pública e continua proibindo chute.
Testes com `opener` injetado, sem rede. Um teste garante que `parse_chart` com `CURRENCY` ainda levanta `UNSUPPORTED_INSTRUMENT`. `LIVE_TRADING_ENABLED=true` no env injetado não busca. Não imprima chave. Não edite `operation_params.py` (N102.3).
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-5-no-order-host
        target: src/v4_equity_feed.py
        check: 'rg -n "api.alpaca.markets" src/v4_equity_feed.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/v4_equity_feed.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_v4_fx_quote tests.test_paper_audit

**Aceite:** testes novos verdes. O parser de ação não aceita moeda.

### Task N102.3 — Ler o limite americano em dólar e o da B3 em reais

**Entrega:** A recusa e o tamanho da ordem americana usam o dólar gravado. A B3 usa o real gravado. A taxa não transforma um no outro.
**Como conferir:** Com centavos de dólar 1000, a perda por operação é 10 dólares mesmo se a taxa for 5 ou 9. Só com centavos de real, a ordem americana é recusada por limite não confirmado. Na B3, o teto é o centavo de real dividido por 100.
**Por quê:** A vista da N101 ainda divide o real pela taxa e chama isso de dólar.

**Detalhe técnico**

depends_on: [N102.2, N102.4, N102.5]
files:
  - src/risk_control_flags.py
  - src/gate_b_risk.py
  - src/signal_paper_runner.py
  - src/operation_params.py
  - tests/test_risk_control_flags.py
  - tests/test_gate_b_risk.py
  - tests/test_signal_paper_runner.py
  - tests/test_operation_params.py
bom_ref: BOM-4

**executor_prompt**:
Siga o contrato da moeda e o contrato do câmbio deste brief.
`us_paper_limits`: não chame `_brl_cents_to_usd` para os limites. `fx` permanece na assinatura e é ignorado nessa divisão. Inclua `limits_currency` e `brl_cents`. `_FETCH_SQL` e `merge_row` passam a ler as seis colunas `us_*`. Ausência da coluna no banco antigo (antes do 004) equivale a NULL, não a `TIGHT_DEFAULTS` em dólar.
`config_for_fx`: se `limits_currency` não for `USD`, não monte `budget` dividindo real. O caminho de avaliação que já existe deve recusar com `LIMITS_CURRENCY_UNCONFIRMED` e não chamar `risk.check` com número inventado. `min_reward_risk` continua o de `load_settings`. Não reimplemente `trader-risk`.
`_parallel_usd_limits`: ramo `price_in_brl` usa `brl_from_cents` das colunas antigas e não multiplica pela taxa. Ramo americano usa a vista; perda ausente vira `LIMITS_CURRENCY_UNCONFIRMED`.
`operation_params`: onde ainda converte patrimônio americano para reais, precedência do contrato do câmbio (variável, senão `fetch_usd_brl_quote`, senão `FX_MISSING`). `resolve_notional_cap_usd` usa o capital americano confirmado ou `0.0`. Não reintroduza `'5'`. Cache de cotação pode reusar o TTL de 30 s já escrito para o patrimônio. Sem rede no teste: injete a cotação.
Atualize os testes que hoje esperam `centavos de real / 5`. Não edite `v4_web_dashboard.py` nem `panel_ops_*.py`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-3-no-live
        target: src/gate_b_risk.py
        check: 'rg -n "LIVE_TRADING_ENABLED\\s*=\\s*true" src/gate_b_risk.py src/signal_paper_runner.py src/operation_params.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/original.py
    reuse_as: call
    convergence_check: python3 -m unittest tests.test_gate_b_risk tests.test_risk_control_flags tests.test_signal_paper_runner tests.test_operation_params
  - component: src/risk_control_flags.py
    reuse_as: extend
    convergence_check: rg "def us_paper_limits" src/risk_control_flags.py

**Aceite:** `orders_sent` nos testes novos permanece 0. Nenhum limiar de estratégia novo.

### Task N102.6 — Gravar o limite americano em centavos de dólar

**Entrega:** A Central grava o número que você digitou em dólar, em centavos de dólar, com o histórico de gatilho que já existe.
**Como conferir:** Enviar 40 dólares de perda diária grava 4000 na coluna nova e não mexe na coluna em reais. O registro da mudança existe. A gravação não pede taxa.
**Por quê:** Hoje esse campo vira centavos de real usando o câmbio.

**Detalhe técnico**

depends_on: [N102.3]
files:
  - src/v4_web_dashboard.py
  - tests/test_panel_triggers.py
bom_ref: BOM-4

**executor_prompt**:
No mapa que hoje aponta `*_usd` para colunas `*_cents` de real (`capital_usd_fallback` e as cinco de perda), aponte para as colunas `us_*_cents`. A conta é `dólar * 100`, meio para cima, sem `USD_BRL_REFERENCE`. Sem a coluna (migration não aplicada), responda o erro que o save já usa para falha de banco, sem cair na coluna de real.
Não remova a edição das colunas de real se o corpo ainda trouxer a chave antiga em centavos: essa chave continua a B3. Não leia `.env`. Não imprima segredo. Não edite `panel_ops_html.py` (o formulário é N102.9).
Teste: 40 em `max_daily_loss_usd` grava `us_max_daily_loss_cents=4000` e deixa `max_daily_loss_cents` intocado. Sem taxa no ambiente, o save desses campos ainda grava. `insert_trigger_change` continua sendo chamado.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-6-no-secret
        target: src/v4_web_dashboard.py
        check: 'rg -n "API_KEY\\s*=\\s*[''\\\"]" src/v4_web_dashboard.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/v4_web_dashboard.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_panel_triggers

**Aceite:** testes de gatilho verdes. LIVE false.

### Task N102.8 — Levar recusa, estrutura e câmbio para o pacote da página

**Entrega:** O pacote de dados da página traz as recusas, o aviso de estrutura vazia, a moeda do limite e o estado do câmbio.
**Como conferir:** O teste com arquivos temporários mostra uma contagem, a lista de campos de estrutura vazios, `limits_currency` não confirmado e um câmbio velho sem usar esse número.
**Por quê:** A página só mostra o que este pacote entregar.

**Detalhe técnico**

depends_on: [N102.1, N102.3, N102.5]
files:
  - src/panel_ops_data.py
  - tests/test_panel_n102_data.py
  - tests/test_panel_n101_data.py
  - tests/test_panel_paper_readiness.py

**executor_prompt**:
Estenda `load_native_board` para copiar `rejections` como o JSON gravou, sem descartar chaves extras (a N103 pode pôr fatores na amostra).
No bundle: `structure_params_unset` e `structure_params_missing` a partir de `load_settings`. Não grave `operation_settings.json`.
`risk_limits_view` passa a incluir `limits_currency`. Sem confirmação, os dólares ficam nulos. Não divida o real.
`fx_quote`: `rate`, `as_of_utc`, `status` (`ok`, `stale`, `missing`, `out_of_range`), `source` (`explicit` ou `yahoo`). Falha da cotação não derruba a página: `status` `missing`. Teste injeta a função; sem rede.
Se `tests/test_panel_n101_data.py` ou `tests/test_panel_paper_readiness.py` esperarem dólar vindo de centavos de real divididos pela taxa, atualize a expectativa. Não edite `panel_ops_html.py`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-8-no-secret
        target: src/panel_ops_data.py
        check: 'rg -n "ALPACA_SECRET|API_KEY\\s*=\\s*[''\\\"]" src/panel_ops_data.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/panel_ops_data.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_panel_n102_data tests.test_panel_n101_data tests.test_panel_paper_readiness

**Aceite:** testes citados verdes. Arquivo de configuração de operação não é criado pelo teste.

### Task N102.9 — Mostrar recusa, estrutura, moeda e câmbio na página

**Entrega:** A página lista os motivos da leitura nativa, avisa a estrutura vazia, separa dólar e real, e mostra o câmbio com a hora.
**Como conferir:** O HTML do teste contém a contagem, um símbolo da amostra, a frase de estrutura vazia, o limite em dólar, a linha do valor antigo em reais e a cotação com a hora. Um câmbio velho aparece como aviso e não como número usado.
**Por quê:** O dado da tarefa anterior precisa aparecer onde você já olha.

**Detalhe técnico**

depends_on: [N102.6, N102.8]
files:
  - src/panel_ops_html.py
  - tests/test_panel_n102_html.py
  - tests/test_panel_n101_html.py
  - tests/test_panel_html_baseline.py

**executor_prompt**:
Em `_n101_native_board_html`, quando não houver oportunidade, mostre `rejections`: estratégia, motivo, contagem e símbolos da amostra. Mantenha erros de coleta.
Na prontidão, se `structure_params_unset`, um parágrafo: a reversão média e os tickets com stop e alvo estruturais esperam o detector, as barras do pivô, o M do zigzag e o K do ATR.
Limites: campos americanos em dólar, gravando as chaves `*_usd` que N102.6 já aceita. Linha separada com os centavos de real, texto de que aquele valor é o antigo em reais e não é usado na conta americana. Não calcule sugestão dividindo pela taxa.
Câmbio: valor e hora se `status` é `ok`; aviso se `stale`, `missing` ou `out_of_range`.
Não invente limiar. Não leia `.env`. Se o HTML da N101 quebrar por causa do bloco novo, atualize `tests/test_panel_n101_html.py` e `tests/test_panel_html_baseline.py` sem apagar a cobertura que já existe.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n102-9-no-secret
        target: src/panel_ops_html.py
        check: 'rg -n "ALPACA_SECRET|BEGIN PRIVATE" src/panel_ops_html.py && exit 1 || exit 0'
        pass_condition: exit 0
reuse_targets:
  - component: src/panel_ops_html.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_panel_n102_html tests.test_panel_n101_html tests.test_panel_html_baseline

**Aceite:** a frase de senha de protótipo continua ausente. LIVE false.

### Task N102.10 — Escrever o roteiro do que só o operador faz

**Entrega:** Um roteiro curto com o que esta sprint não faz por você.
**Como conferir:** Abrir o roteiro e achar estrutura, volume compartilhado do TradingView, banco, chave da Collective2, venda na corretora e a digitação dos limites em dólar.
**Por quê:** Parte do vazio e do limite depende de configuração sua, não de patch.

**Detalhe técnico**

depends_on: [N102.0]
files:
  - docs/NATIVE-FX-OPERATOR.md

**executor_prompt**:
Escreva `docs/NATIVE-FX-OPERATOR.md` em português, com esta lista e nada de segredo:
- Gravar no painel o detector de estrutura, as barras do pivô, o M do zigzag e o K do ATR. Vazios desde a N98.3, de propósito. Sem isso a reversão média e o stop estrutural não saem.
- Volume compartilhado do TradingView com o serviço `trading-lab` e `LEDGER_DATABASE_URL` no ambiente do serviço. Sem valor de exemplo.
- Chave da Collective2 com permissão em `GetStrategyActiveOrders` para os ids já citados na N101 (114146885 e 148311109). Sem colar a chave.
- Venda a descoberto na conta paper da Alpaca. O código só relê.
- Depois do deploy, digitar os limites americanos em dólar. O sistema não converte os centavos de real.
- `SEC_USER_AGENT` e a definição nova de Tá Barato ficam na N103. Uma linha apontando o brief N103 basta.
Não leia `.env`. Não inclua senha, URL chutada nem taxa de exemplo.

**Aceite:** o arquivo não contém chave, senha nem connection string.

### Task N102.12 — Um leitor de câmbio só, com a cotação ao vivo primeiro

**Entrega:** Todo módulo que precisa de dólar/real pergunta a um leitor só. Ele usa a cotação ao vivo; a taxa fixa `USD_BRL_REFERENCE` vira reserva quando a cotação falha, e o painel diz qual das duas está em uso.
**Como conferir:** Com cotação falsa `ok`, os módulos usam a cotação mesmo com a variável preenchida. Com cotação falhando e variável preenchida, usam a variável e marcam a fonte como reserva. Com as duas ausentes, devolvem `FX_MISSING` sem quebrar. Nenhum `os.environ['USD_BRL_REFERENCE']` sobra em `src/`.
**Por quê:** Decisão do operador em 2026-12-17: "o câmbio precisa ser atualizado em tempo real". A N102.5 só ligou a cotação na auditoria paper; oito leitores continuavam na taxa fixa e `signal_copy` quebrava sem a variável.

**Detalhe técnico**

depends_on: [N102.1, N102.5, N102.6, N102.8]
files:
  - src/paper_audit.py
  - src/native_strategy_scan.py
  - src/panel_ops_data.py
  - src/signal_copy.py
  - src/timesfm_scan.py
  - src/v4_decision_cycle.py
  - src/v4_run_once.py
  - src/v4_signal_intelligence.py
  - src/v4_web_dashboard.py
  - tests/test_fx_resolver.py
  - tests/test_paper_audit.py

**executor_prompt**:
Em `src/paper_audit.py`, crie `resolve_usd_brl(env=None, *, now_seconds=None, fetch=None) -> dict` com `{'status','rate','source','as_of_utc'}`. Ordem: (1) `fetch_usd_brl_quote` com status `ok` -> `source='live_quote'`; (2) senão, `USD_BRL_REFERENCE` válida na faixa de `v4_equity_feed` -> `source='env_fallback'`, guardando o código da falha da cotação; (3) senão, o código da falha (`FX_MISSING`, `FX_STALE`, `FX_OUT_OF_RANGE`, `UNSUPPORTED_INSTRUMENT`). Cache em memória do processo com validade `FX_QUOTE_TTL_SEC`, lida do ambiente, sem padrão inventado: ausente ou inválida = sem cache. `validate_env` passa a usar `resolve_usd_brl` e devolve só a taxa. Troque as leituras diretas de `USD_BRL_REFERENCE` nos outros oito arquivos pelo leitor, mantendo os códigos de erro que cada um já devolve. Não mude limites nem regras de estratégia. Testes sem rede, com `fetch` falso. `LIVE_TRADING_ENABLED` diferente de false continua bloqueando a busca.

**Aceite:** testes novos verdes; `rg -n "environ\[.USD_BRL_REFERENCE.\]" src/` vazio; suíte das áreas tocadas verde.

### Task N102.11 — Rodar a suíte sem rede

**Entrega:** A suíte local fecha sem rede e sem ordem enviada.
**Como conferir:** O comando da suíte que o repositório já usa termina verde. O relatório cita o total e que LIVE segue false.
**Por quê:** As tarefas anteriores mexem em recusa, limite e página. A suíte pega o que um teste isolado deixa passar.

**Detalhe técnico**

depends_on: [N102.9]
files: []

**executor_prompt**:
Rode a suíte de unittest do repositório sem rede (`python3 -m unittest discover -s tests`). Não suba Docker. Não chame Yahoo, Alpaca, SEC nem Collective2. Se um teste fora dos arquivos das tarefas falhar só porque o limite americano deixou de ser real dividido pela taxa, ou porque o snapshot ganhou `rejections`, atualize esse teste e registre o arquivo. Não edite `src/` nesta tarefa. Se a falha for de comportamento, pare e deixe a tarefa dona corrigir. `orders_sent` não vira evidência de fill.

**Aceite:** suíte verde, LIVE false, vendor não modificado.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `docs/ROADMAP.md` | ## Sprint N101 — Destravar a conta demo |
| `docs/FINDINGS.md` | F-055 |
| `docs/PROJECT-BRIEF.md` | ## Plano de Montagem |
| `docs/.briefs/N101-paper-unblock.plan.md` | ## Contrato da vista em dólar |
| `ENGINEERING_RULES.md` | # Engineering rule 1 — REUSE FIRST |
| `.cursor/rules/10-general.mdc` | `LIVE_TRADING_ENABLED` stays false |
| `src/strategy_catalog.py` | UPSTREAM_VENDOR_PIN |
| `src/native_strategy_scan.py` | def _ta_barato_opportunities |
| `src/market_opportunities.py` | DROP_RADAR |
| `src/mean_reversion.py` | NO_SIGNAL |
| `src/operation_params.py` | USD_BRL_REFERENCE |
| `src/risk_control_flags.py` | def us_paper_limits |
| `src/gate_b_risk.py` | def config_for_fx |
| `src/signal_paper_runner.py` | def _parallel_usd_limits |
| `src/v4_web_dashboard.py` | def _usd_to_brl_cents |
| `src/paper_audit.py` | explicit BRL per USD, not fetched or guessed |
| `src/v4_equity_feed.py` | UNSUPPORTED_INSTRUMENT |
| `src/panel_ops_data.py` | def load_native_board |
| `src/panel_ops_html.py` | def _n101_native_board_html |
| `src/ledger_migrate.py` | VERSION_PROVIDER_APPROVALS |
| `migrations/001_ledger_up.sql` | CREATE TABLE control_flags |
| `migrations/002_triggers_up.sql` | max_daily_loss_cents |
| `src/original.py` | SCRIPTS = { |

### Contratos afetados

- `intelligence/native_strategy_opportunities.json` e `intelligence/native_strategy_scan.json` ganham `rejections`. As chaves antigas permanecem.
- `control_flags` ganha seis colunas `us_*_cents` nulas. Colunas em reais permanecem.
- `POST /api/triggers`: as chaves `*_usd` passam a gravar centavos de dólar, sem taxa. Chaves antigas em centavos de real, se o corpo ainda as enviar, continuam na B3.
- `paper-audit` aceita cotação buscada quando `USD_BRL_REFERENCE` está vazio. A faixa 2 a 12 permanece. `LIVE_TRADING_ENABLED` permanece false.
- `parse_chart` de ação não muda.
- Nenhum serviço EasyPanel novo.

### Assumido

- O diagnóstico de 80 símbolos às 14:00 UTC de 2026-12-17 (Tá Barato 128 `REVERSAL_UNCONFIRMED` e 32 `DROP_BELOW_RADAR_THRESHOLD`, maior queda 1,16%; reversão média 149 `NO_SIGNAL` e 11 `STRUCTURE_PARAMS_UNSET`) veio da leitura desta rodada. Este plano não repetiu a coleta na Yahoo.
- A linha de produção de `control_flags` não foi lida. A migration não converte o que estiver lá.
- O símbolo público `USDBRL=X` com `instrumentType` `CURRENCY` é o formato esperado do gráfico que o coletor já usa. Se o payload real for outro, a função devolve `UNSUPPORTED_INSTRUMENT` e não chuta preço. O teste de unidade usa resposta falsa.
- A faixa de 2 a 12 e a validade de 3600 segundos são as regras desta sprint para aceitar a cotação. Não são limiar de entrada de ação. A amostra de cinco símbolos é teto de página.

### O que só você faz

1. Gravar no painel o detector de estrutura, as barras do pivô, o M do zigzag e o K do ATR. Sem isso a reversão média e o stop estrutural não saem.
2. Conferir o volume compartilhado do TradingView com o serviço `trading-lab` e a variável `LEDGER_DATABASE_URL` nesse serviço.
3. Conferir se a chave da Collective2 pode chamar `GetStrategyActiveOrders` para os ids já aprovados (114146885 e 148311109).
4. Conferir na conta paper da Alpaca se a venda a descoberto está permitida.
5. Depois do deploy, digitar os limites da conta americana em dólar. O valor antigo em reais não será convertido.
6. Na sprint N103, gravar `SEC_USER_AGENT` e responder como funciona a venda do Tá Barato e a comparação com pares. Sem isso o Tá Barato novo não emite ticket.
