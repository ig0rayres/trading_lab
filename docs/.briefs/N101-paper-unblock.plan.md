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
sprint_id: N101
category: N
planner: planejador-melhorias
status: draft
plan_only: true
titulo_humano: A demo usa um limite e o painel explica a recusa
review: pendente
sprint_atual: N101
open_decision:
  - Idade para expirar queued_intent antigo (não entra nesta sprint)
  - Valor do mínimo de critérios do TimesFM (operador grava; sem padrão novo)
  - Ligar venda a descoberto na conta paper da Alpaca
  - WEBHOOK_HEALTH_URL no serviço trading-lab
  - Permissão da chave Collective2 em GetStrategyActiveOrders
  - Senha e, se quiser bloqueio por tentativas, os dois números no ambiente
operator_locked:
  - Data 2026-12-15
  - LIVE_TRADING_ENABLED permanece false
  - Uma sprint N101, um PR, serviço trading-lab
  - Fonte única dos limites de risco da conta americana de paper, em dólar
  - Capital da ordem = patrimônio lido na corretora; se a leitura falhar, o capital explícito já gravado
  - Gate B e o tamanho da ordem leem os mesmos números
  - O percentual da operação deixa de substituir o risco por operação
  - Limites editáveis na Central, com a auditoria que já existe
  - Linhas atuais em centavos de real continuam na tabela control_flags; a conversão usa USD_BRL_REFERENCE já configurada
  - Senha conferida com segredo de ambiente, comparação em tempo constante, cookie de sessão como hoje
  - Fila automática do TimesFM continua exigindo o mínimo gravado; sem mínimo inventado
  - Auditoria paper regravada no laço que já existe; a página mostra a hora
  - Painel lista oportunidades nativas, erros de coleta e motivos de pulo já gravados
  - Funil sugestão → decisão → envio → fill → resultado com os campos que já existem
  - trader-risk/check.py não é reimplementado
git_first:
  worktree_head: 151cefd9c7d8a104a10c0429aaa4d7505cb3a94e
  branch: front/paper-unblock
  origin_main: 151cefd9c7d8a104a10c0429aaa4d7505cb3a94e
  local_main_stale: 4bc50057547935dffd7415d9fea110f45d6ca7cf
  vendor_checkout_sha: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  github_head_ls_remote: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  github_head_matches_pin: true
  verified_this_turn: true
---

# Sprint N101 — Destravar a conta demo

> Rascunho `/pmo plan` · worktree `paper-unblock` · branch `front/paper-unblock` · base `origin/main` `151cefd` · `plan_only: true`
> A sessão desta frente aponta `sprint_atual=N101` com fase `planning`. Execução espera a revisão do plano.
> `LIVE_TRADING_ENABLED` permanece false. O vendor não é editado.

## Classificação

Categoria **N** (pedido travado nesta sprint única). Mistura melhoria do limite, correção de login e diagnósticos cujo conserto em código depende da causa. Itens que são só configuração do operador não ganham patch de estratégia.

```yaml
category: N
subtype: feature-sem-dominio
confidence: alta
plan_only: true
sprint_atual: N101
sprint_size: large
one_pr: true
one_deploy: trading-lab
live_trading: false
paper_demo_authorized: true
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
decisions_locked_on: 2026-12-15
```

WARN BOM: o plano cita BOM-2 e BOM-4 no prompt das tarefas de limite; não há linha nova no Plano de Montagem.

> Status: planejada
> titulo_humano: A demo usa um limite e o painel explica a recusa
> plan_only: true

### Em uma frase

A conta demo passa a usar um único limite em dólar, o painel deixa de aceitar qualquer senha, e a página mostra por que a ordem não saiu — a conta real continua desligada.

### O que muda para você

- Os limites da Central, o tamanho da ordem e a recusa passam a ser o mesmo número em dólar. O percentual da operação deixa de substituir o risco por operação.
- Você edita esses limites na Central. A mudança fica registrada como as outras mudanças de gatilho.
- O login só entra com a senha gravada no ambiente do serviço. Sem essa senha, o painel responde indisponível.
- A prontidão avisa quando a fila automática está desligada porque o mínimo está vazio, mostra a hora da auditoria de venda e lista as oportunidades das três famílias com o motivo quando a lista vem vazia.
- O funil da página liga sugestão, decisão, envio, fill e resultado. O que depende da corretora, do TradingView ou da Collective2 fica no roteiro, fora do código.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Um só limite em dólar, igual no tamanho da ordem e na recusa | Pedir o teste no formato dos tickets AMD e PNC e ver o mesmo capital, o mesmo risco por operação e a mesma perda diária nos dois caminhos |
| 2 | Limites editáveis na Central, com histórico | Alterar a perda diária na Central e ver o valor novo e o registro da mudança |
| 3 | Login que exige a senha do ambiente | Tentar entrar com senha errada e ver que a sessão não abre; a frase de protótipo sai da página |
| 4 | Aviso de fila automática desligada quando o mínimo está vazio | Na prontidão, ler que a fila está desligada e que o mínimo continua o que você gravar |
| 5 | Hora da auditoria de venda, regravada no laço que já roda | Na prontidão, ver a data; depois de um ciclo, a data muda se a corretora respondeu |
| 6 | Lista nativa com símbolo, lado, entrada, stop, alvo, erro de coleta e motivo de pulo | Abrir a página e ler a lista ou a lista vazia com o motivo que já estava no arquivo |
| 7 | Funil por estratégia | Seguir uma linha da sugestão até o código da recusa ou até o identificador da ordem na corretora |
| 8 | Saúde do webhook ao lado do último sinal TradingView | Na Central, ler se a checagem foi pulada e a hora do último sinal no livro |
| 9 | Aviso 403 da Collective2 com o caminho da chamada | No status do laço demo, ver o 403 junto do caminho, sem chave |
| 10 | Roteiro do que continua com você | Abrir o roteiro e achar senha, taxa, mínimo, venda na corretora, webhook, Collective2 e a ordem antiga |

## O que é código e o que é você

| Item | Tipo | Diagnóstico antes do patch | Tarefa |
|------|------|----------------------------|--------|
| 1. Limites em três lugares | Código | Causa já lida no código e nos dois tickets de hoje | N101.1, N101.2, N101.3, N101.12, N101.13 |
| 2. Login aceita qualquer senha | Código (gravidade alta) | Causa já lida em `handle_login_post` | N101.4, texto da página em N101.13 |
| 3. Fila TimesFM desligada | Configuração sua + texto na página | A regra do mínimo vazio já é a da N96.7 | N101.5, N101.13, roteiro N101.14 |
| 4. Venda US na auditoria | Diagnóstico + código de atualização | Hora e flag de produção não foram lidas aqui; o laço hoje não chama `paper-audit` | N101.6, depois N101.7 e a hora na página |
| 5. Estratégias nativas com zero oportunidades | Código de leitura + diagnóstico | Os JSON de produção não estão no git | N101.8 e a lista em N101.5 / N101.13 |
| 6. Funil de validação | Código | O buraco de tela já está visto: a recusa com código só aparece na tabela do TimesFM | N101.5, N101.13 |
| 7. TradingView parado desde 2026-11-01 | Diagnóstico + leitura na página | Serviço `trading-lab-webhook` e os alertas são fora deste repo | N101.9, hora do último sinal em N101.5 / N101.13 |
| 8. Collective2 HTTP 403 | Diagnóstico; código só mostra o caminho | A chave estava presente (outro aviso cobre chave vazia). 403 não separa chave recusada de permissão do endpoint | N101.10 |
| 9. AAPL `queued_intent` desde 2026-11-01 | Diagnóstico | O código explica a fila sem envio; o ambiente daquele dia não está no git | N101.11. Sem apagar a linha |

## Git First

Pin local e `HEAD` remoto de `Jakeschincariol/day-trader-skill`, lidos nesta rodada: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Batem com `UPSTREAM_VENDOR_PIN` em `src/strategy_catalog.py`. Frente `front/paper-unblock` em `151cefd9c7d8a104a10c0429aaa4d7505cb3a94e`, igual a `origin/main`. A branch local `main` neste clone aponta `4bc50057` e está atrás; a base desta frente é `origin/main`.

`src/original.py` carrega `trader-risk`. `evaluate_signed_signal` chama `risk.check`. O motivo `cash:` vira o código `CASH`. O motivo `daily loss:` vira `DAILY_LOSS`. O arquivo upstream não é copiado para `src/`.

### Inventário de reuso

| Capacidade | Onde está | Decisão |
|------------|-----------|---------|
| Checagem de caixa, perda por operação e perda diária | `trader-risk/check.py` via `src/original.py` | Reusar a chamada. Mudar só o dicionário de configuração |
| Centavos e leitura da linha | `src/risk_control_flags.py` `TIGHT_DEFAULTS`, `fetch_control_flags` | Estender com a vista em dólar |
| Configuração do portão | `src/gate_b_risk.py` `config_for_fx` | Passar a vista única; o percentual deixa de trocar o teto |
| Tamanho pela equidade | `src/operation_params.py` `resolve_max_loss_usd`, `read_paper_equity_brl` | A equidade em dólar sai da leitura que já existe; o teto de perda sai da Central |
| Segundo teto no corredor | `src/signal_paper_runner.py` `_parallel_usd_limits` | Chamar a mesma vista |
| Gravação auditada | `src/v4_web_dashboard.py` `apply_trigger_patch`, `insert_trigger_change` | Reusar. Traduzir dólar para os centavos já gravados |
| Cookie de sessão | `set_operator_session_cookie`, `DASHBOARD_OPERATOR_SESSION` | Manter. A senha é outra variável |
| Auditoria paper | `src/paper_audit.py` `timestamp_utc`, `account_shorting_enabled` | Reusar o comando `paper-audit`. O laço passa a chamá-lo |
| Lista nativa | `native_strategy_opportunities.json`, `native_strategy_scan.json` | Só ler |
| Funil | `webhooks/journal.jsonl`, `signal_events`, linhas de ordem já montadas no painel | Só juntar |
| Webhook | `src/platform_health.py` `probe_webhook` | Manter. A página mostra o status que já existe e a hora do último `tradingview` no livro |
| Collective2 | `src/c2_signal_feed.py` `ENDPOINT` | Mostrar o caminho já escrito. A URL base não muda |
| Fila sem envio | `src/paper_gateway_queue.py` `broker_auto_allowed` | Documentar. Sem prazo novo de expiração |

Lacuna que justifica código novo: não existe vista única em dólar, não existe conferência de senha, e o laço em `scripts/v4_ops_main.sh` não chama `paper-audit`.

## Contrato da vista em dólar

Uma função nova em `src/risk_control_flags.py`:

`us_paper_limits(flags, fx, equity_usd=None) -> dict`

- `fx` é `Decimal` maior que zero. Sem taxa, a função recusa. O padrão `5` de `operation_params` não entra nesta função.
- `capital_usd` = `equity_usd` quando esse número é maior que zero; senão `capital_cents` convertido pela taxa. A chave `capital_source` diz `broker_equity` ou `explicit_fallback`.
- `max_loss_per_trade_usd`, `max_daily_loss_usd`, `max_weekly_loss_usd`, `max_aggregate_risk_usd` e `prodigy_risk_usd` saem dos centavos já gravados, divididos pela mesma taxa.
- `max_open_positions` continua o inteiro da linha.
- `risk_pct` não é argumento.

A tabela continua `control_flags` (não existe `risk_control_flags`). Os centavos continuam em real. Não há coluna nova e não há migration SQL. A tela e o `POST /api/triggers` aceitam dólar e gravam centavos com a mesma taxa, arredondando ao centavo. Sem taxa, o save desses campos recusa e não usa taxa chute.

`config_for_fx` deixa de ler `risk_pct`. `budget` e `max_order_usd` usam `capital_usd`. `max_loss_per_trade_usd` e `max_daily_loss_usd` saem da vista. `cash_buffer_pct` não é sobrescrito: o padrão do upstream permanece. `min_reward_risk` continua o da operação, como hoje.

O ticket PNC (venda 4, entrada 190.74, stop 202.40, risco 46.64) foi recusado com `DAILY_LOSS` perto de 40 dólares porque o percentual de 3% tinha elevado o teto por operação e a perda diária da Central, em real convertida, ficou perto de 40. Com a vista única e taxa 5, o teto por operação volta a ser os 5.000 centavos (10 dólares) e a perda diária os 20.000 centavos (40 dólares). O teste chama `risk.check` de verdade quando o checkout do pin está no `PYTHONPATH`. O veredito esperado é recusa pela regra upstream com esses tetos. O código `DAILY_LOSS` de hoje não é obrigatório depois que o percentual deixa de elevar o teto.

O ticket AMD (compra 2 a 422.50) foi `CASH` com o orçamento vindo dos 500.000 centavos convertidos, não dos 5.000 dólares de patrimônio. O teste com patrimônio 5000 usa esse patrimônio como `budget`. O alvo e o stop do fixture só existem para cumprir `require_stop` e o `min_reward_risk` já devolvido por `config_for_fx`. Não são limiares novos de estratégia.

## Ondas

Arquivos disjuntos dentro da onda. `depends_on` serializa.

1. `N101.0`, `N101.6`, `N101.8`, `N101.9`, `N101.11`
2. `N101.1`, `N101.4`, `N101.7`, `N101.10`
3. `N101.2`, `N101.3`, `N101.5`, `N101.12`, `N101.14`
4. `N101.13`
5. `N101.15`

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Depende de | Arquivos |
|--------|---------|--------|------------|----------|
| [ ] | P | N101.0 Registrar a base e o reuso | — | `docs/.briefs/N101-GIT-FIRST-REUSE.md` |
| [ ] | M | N101.1 Centralizar a leitura dos limites em dólar | N101.0 | `src/risk_control_flags.py`, `tests/test_risk_control_flags.py` |
| [ ] | M | N101.2 Fazer o portão de risco e o tamanho da ordem lerem o mesmo limite | N101.1 | `src/gate_b_risk.py`, `src/operation_params.py`, `tests/test_gate_b_risk.py`, `tests/test_operation_params.py` |
| [ ] | M | N101.3 Fazer o corredor paper ler o mesmo limite | N101.1 | `src/signal_paper_runner.py`, `tests/test_signal_paper_runner.py` |
| [ ] | M | N101.4 Exigir a senha do painel | N101.0 | `src/dashboard_login.py`, `src/v4_web_dashboard.py`, `tests/test_dashboard_login.py`, `tests/test_v4_web_dashboard.py` |
| [ ] | M | N101.5 Montar no painel os dados que hoje ficam no disco | N101.1 | `src/panel_ops_data.py`, `tests/test_panel_n101_data.py`, `tests/test_panel_paper_readiness.py` |
| [ ] | P | N101.6 Diagnosticar a auditoria de venda americana | — | `docs/.briefs/N101-short-audit.md` |
| [ ] | M | N101.7 Regravar a auditoria paper em cada volta do laço | N101.6 | `scripts/v4_ops_main.sh`, `tests/test_v4_ops_layout.py` |
| [ ] | P | N101.8 Diagnosticar a lista nativa vazia | — | `docs/.briefs/N101-native-zero.md` |
| [ ] | P | N101.9 Diagnosticar o webhook e o TradingView | — | `docs/.briefs/N101-webhook-tv.md` |
| [ ] | M | N101.10 Mostrar qual chamada da Collective2 devolveu 403 | N101.0 | `src/c2_signal_feed.py`, `src/c2_demo_ingest.py`, `tests/test_c2_signal_feed.py`, `tests/test_c2_demo_ingest.py` |
| [ ] | P | N101.11 Diagnosticar a ordem que ficou na fila | — | `docs/.briefs/N101-queued-intent.md` |
| [ ] | M | N101.12 Gravar os limites em dólar pelo caminho que já audita | N101.1, N101.4 | `src/v4_web_dashboard.py`, `tests/test_panel_triggers.py` |
| [ ] | M | N101.13 Mostrar limites, fila, venda e o funil na página | N101.5, N101.12 | `src/panel_ops_html.py`, `tests/test_panel_n101_html.py`, `tests/test_panel_html_baseline.py` |
| [ ] | P | N101.14 Escrever o roteiro do que só o operador faz | N101.6, N101.8, N101.9, N101.11 | `docs/PAPER-UNBLOCK-OPERATOR.md` |
| [ ] | P | N101.15 Rodar a suíte sem rede | N101.2, N101.3, N101.7, N101.10, N101.13 | nenhum arquivo de produto |

### Task N101.0 — Registrar a base e o reuso

**Entrega:** Inventário com o commit da frente, o commit do vendor e a frase de que a checagem de risco continua no upstream.
**Como conferir:** Abrir o inventário e ver o pin igual ao HEAD remoto e a lista do que será reusado.
**Por quê:** A regra do repositório manda cravar o commit antes de mexer no limite.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N101-GIT-FIRST-REUSE.md

**executor_prompt**:
Regrave o Git First antes de editar `src/`. Confirme o SHA em `UPSTREAM_DIR` e `git ls-remote https://github.com/Jakeschincariol/day-trader-skill HEAD`. Se divergir de `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, pare.
Registre: `src/original.py` carrega o risk; `gate_b_risk.evaluate_signed_signal` chama `risk.check`; `config_for_fx` hoje converte centavos e, se `risk_pct` existe, troca `max_loss_per_trade_usd`; `paper_gateway_queue.broker_auto_allowed`; `c2_signal_feed.ENDPOINT`. Não edite o vendor. Não leia `.env`.
reuse_targets:
  - component: src/original.py
    reuse_as: call
    convergence_check: rg "risk" src/original.py
  - component: src/strategy_catalog.py
    reuse_as: call
    convergence_check: rg "UPSTREAM_VENDOR_PIN" src/strategy_catalog.py
**Aceite:** o arquivo cita os dois SHA e que `CASH` / `DAILY_LOSS` nascem do texto do upstream. Remoto inacessível vira a frase `Git First remoto não verificado` e a implementação para.

### Task N101.1 — Centralizar a leitura dos limites em dólar

**Entrega:** Uma função que transforma a linha já gravada em limites em dólar, com o patrimônio da corretora quando ele vem de fora.
**Como conferir:** O teste com os centavos de produção, taxa 5 e patrimônio 5000 devolve capital 5000, risco por operação 10 e perda diária 40. Sem patrimônio, o capital volta a ser os centavos convertidos.
**Por quê:** Hoje a Central, o percentual e o patrimônio contam três histórias. Esta função é a única conta.

**Detalhe técnico**

depends_on: [N101.0]
files:
  - src/risk_control_flags.py
  - tests/test_risk_control_flags.py
bom_ref: BOM-4

**executor_prompt**:
Implemente `us_paper_limits(flags, fx, equity_usd=None)` em `src/risk_control_flags.py` conforme o contrato deste brief (seção Contrato da vista em dólar). Reuse `brl_from_cents`. Não leia ambiente, não chame HTTP, não grave o banco, não crie coluna. `fx` ausente ou não positivo levanta `ValueError`. Não use o padrão 5.
Testes em `tests/test_risk_control_flags.py`: centavos `capital_cents=500000`, `max_risk_per_trade_cents=5000`, `max_daily_loss_cents=20000`, `max_weekly_loss_cents=50000`, `max_aggregate_risk_cents=20000`, `max_open_positions=3`, `fx=5`, `equity_usd=5000` → capital 5000 `broker_equity`, perda por operação 10, perda diária 40. Sem equidade → capital 1000 `explicit_fallback`. `risk_pct` no dicionário é ignorado.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-1-no-secret
        target: src/risk_control_flags.py
        check: rg -n "API_KEY|SECRET|PASSWORD" src/risk_control_flags.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/risk_control_flags.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_risk_control_flags
**Aceite:** os testes novos passam e os testes velhos deste arquivo continuam passando. `LIVE_TRADING_ENABLED` não aparece.

### Task N101.2 — Fazer o portão de risco e o tamanho da ordem lerem o mesmo limite

**Entrega:** A recusa e o tamanho da ordem usam a mesma vista. O percentual gravado na operação deixa de aumentar o teto.
**Como conferir:** Com percentual 3 e patrimônio 5000, o teto por operação continua 10 dólares na taxa 5, igual na configuração do portão e em `resolve_max_loss_usd`. O ticket no formato PNC é recusado pelo `risk.check` upstream. O ticket no formato AMD, com patrimônio 5000 e stop/alvo só para cumprir as regras que o config já exige, não leva motivo `cash`.
**Por quê:** Os dois tickets de hoje morreram porque o orçamento e o teto não eram o patrimônio nem a Central.

**Detalhe técnico**

depends_on: [N101.1]
files:
  - src/gate_b_risk.py
  - src/operation_params.py
  - tests/test_gate_b_risk.py
  - tests/test_operation_params.py
bom_ref: BOM-2

**executor_prompt**:
`config_for_fx` chama `us_paper_limits`. `budget` e `max_order_usd` = `capital_usd`. `max_loss_per_trade_usd` e `max_daily_loss_usd` saem da vista. Remova o ramo que substitui o teto quando `risk_pct` está preenchido. Mantenha `min_reward_risk` vindo de `load_settings`. Não passe `cash_buffer_pct`.
A equidade em dólar reusa a leitura já feita em `operation_params` (`get_json` / `paper_audit.amount` dentro de `_fetch_paper_equity_brl`). Exponha o dólar antes de multiplicar pela taxa, sem segundo cliente HTTP. Se a leitura falhar, `equity_usd` fica ausente e a vista usa o capital explícito. Sem `USD_BRL_REFERENCE` válido, não use o padrão `'5'` neste caminho: falhe com o código que já existir (`PRINCIPAL_FALLBACK` ou `FX_MISSING`), sem código novo se um destes couber.
`resolve_max_loss_usd` retorna `max_loss_per_trade_usd` da mesma vista, mesmo com `risk_pct` preenchido. O arquivo de operação não é apagado.
Testes: acordo dos números (taxa 5, centavos de produção, equidade 5000, `risk_pct` 3) entre `us_paper_limits`, `config_for_fx` e `resolve_max_loss_usd`. Chame `load_original().risk.check` com a config unificada. Fixture PNC: sell qty 4, entry 190.74, stop 202.40, target calculado só para atingir o `min_reward_risk` já presente na config. Veredito diferente de PASS. Fixture AMD: buy qty 2, entry 422.50, patrimônio 5000, stop e target só para cumprir `require_stop` e o mínimo já presente, com perda dentro do teto por operação da vista. O primeiro motivo não é `cash:`. Sem patrimônio e com taxa 5, `budget` é 1000. Se o checkout do pin não estiver importável, o teste falha com mensagem clara; não copie `check.py` para `src/`.
Não edite `src/signal_paper_runner.py` (tarefa N101.3) nem `src/v4_web_dashboard.py`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-2-no-live
        target: src/gate_b_risk.py
        check: rg -n "LIVE_TRADING_ENABLED\\s*=\\s*true" src/gate_b_risk.py src/operation_params.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/original.py
    reuse_as: call
    convergence_check: python3 -m unittest tests.test_gate_b_risk tests.test_operation_params
  - component: src/operation_params.py
    reuse_as: extend
    convergence_check: rg "resolve_max_loss_usd" src/operation_params.py
**Aceite:** `orders_sent` nos testes novos permanece 0. Nenhum limiar de estratégia novo.

### Task N101.3 — Fazer o corredor paper ler o mesmo limite

**Entrega:** O corredor que ainda converte centavos por conta própria passa a usar a mesma vista do portão.
**Como conferir:** O teste do corredor, com a mesma taxa e os mesmos centavos, devolve o mesmo capital e o mesmo teto por operação da vista.
**Por quê:** Uma ordem pode passar num caminho e morrer no outro se os números divergirem.

**Detalhe técnico**

depends_on: [N101.1]
files:
  - src/signal_paper_runner.py
  - tests/test_signal_paper_runner.py
bom_ref: BOM-2

**executor_prompt**:
`_parallel_usd_limits` obtém capital e teto por operação de `us_paper_limits`. Equidade: se o `account` já trouxer `equity` numérico maior que zero, passe esse dólar; senão, fallback explícito. Não crie HTTP novo. `prodigy_risk_cents` continua o teto quando o provedor está em `PRODIGY_PROVIDERS`, via `prodigy_risk_usd` da vista. Não reimplemente `risk.check`. Não altere `shorting_enabled` nem `paper_gateway.py`.
Teste: flags de produção, taxa 5, account equity 5000 → capital 5000 e teto 10 no caminho US. Sem equity → capital 1000. `orders_sent` permanece 0.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-3-no-order-host
        target: src/signal_paper_runner.py
        check: rg -n "api.alpaca.markets" src/signal_paper_runner.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/risk_control_flags.py
    reuse_as: call
    convergence_check: python3 -m unittest tests.test_signal_paper_runner
**Aceite:** testes do arquivo verdes. LIVE false.

### Task N101.4 — Exigir a senha do painel

**Entrega:** O painel só grava o cookie quando a senha confere com o segredo do ambiente. Senha vazia continua recusada. Segredo ausente deixa o login indisponível.
**Como conferir:** Teste com senha certa grava `trading_lab_session` igual ao valor já usado hoje. Senha errada não grava cookie. Sem a variável, a resposta é 503.
**Por quê:** A página pública aceita qualquer senha não vazia. Gravidade alta.

**Detalhe técnico**

depends_on: [N101.0]
files:
  - src/dashboard_login.py
  - src/v4_web_dashboard.py
  - tests/test_dashboard_login.py
  - tests/test_v4_web_dashboard.py

**executor_prompt**:
Crie `src/dashboard_login.py` com função pura. Conferência: `hmac.compare_digest` sobre `hashlib.sha256` da senha informada e de `DASHBOARD_OPERATOR_PASSWORD`, para o tamanho não vazar. Não registre a senha. Não hardcode segredo.
`handle_login_post` usa essa função e `set_operator_session_cookie` só no sucesso. O valor do cookie continua `DASHBOARD_OPERATOR_SESSION`. Sem essa variável de sessão, mantenha o 503 atual. Sem `DASHBOARD_OPERATOR_PASSWORD` ou com ela em branco, 503, sem cookie. Senha do formulário vazia: 400, como hoje. Senha errada: a página de login de novo, sem cookie, sem dizer se o segredo existe.
Bloqueio por tentativas: memória do processo, chave o endereço do cliente passado pelo handler. Só conta se `DASHBOARD_LOGIN_MAX_ATTEMPTS` e `DASHBOARD_LOGIN_LOCKOUT_SEC` existirem e forem inteiros positivos. Se uma faltar, a senha continua obrigatória e o bloqueio fica desligado. Não escolha um número padrão no código. Testes injetam os dois números e provam o bloqueio e o fim do prazo com relógio injetado.
Não edite `src/panel_ops_html.py` (a frase de protótipo sai em N101.13). Não edite o ramo de `/api/triggers`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-4-no-password-literal
        target: src/dashboard_login.py
        check: rg -n "DASHBOARD_OPERATOR_PASSWORD\\s*=" src/dashboard_login.py src/v4_web_dashboard.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/v4_web_dashboard.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_dashboard_login tests.test_v4_web_dashboard
**Aceite:** cookie inalterado no sucesso. Nenhum teste imprime senha.

### Task N101.5 — Montar no painel os dados que hoje ficam no disco

**Entrega:** O pacote de dados da página traz limites em dólar, o aviso de mínimo vazio, a hora da auditoria, a lista nativa, o funil e a hora do último sinal TradingView.
**Como conferir:** Teste com arquivos temporários: lista nativa com um símbolo, erro de coleta e motivo de pulo; journal com recusa; auditoria com `timestamp_utc`; mínimo vazio.
**Por quê:** Hoje esses fatos existem no disco e a página não junta.

**Detalhe técnico**

depends_on: [N101.1]
files:
  - src/panel_ops_data.py
  - tests/test_panel_n101_data.py
  - tests/test_panel_paper_readiness.py

**executor_prompt**:
Estenda o bundle já montado em `panel_ops_data`. Não edite `panel_ops_html.py` nem `v4_web_dashboard.py`. Não invente mínimo, limiar ou oportunidade.
Chaves estáveis:
- `risk_limits_view`: resultado de `us_paper_limits` mais `fx_configured`. Equidade lida do snapshot `paper_audit` (`account_equity_usd`) quando houver; senão ausente. Sem taxa, os campos em dólar ficam nulos e `fx_configured` false.
- `timesfm_auto_queue`: `off_minimum_empty` quando `min_criteria` é null; `minimum_set` quando há número. Não grave um mínimo.
- `paper_audit_timestamp_utc`: `timestamp_utc` do snapshot já lido por `load_paper_audit_snapshot`, ou null.
- `native_board`: leia `intelligence/native_strategy_opportunities.json` e `intelligence/native_strategy_scan.json` se existirem. Cada oportunidade já traz `symbol`, `side` e `ticket.ticket_entry` / `ticket_stop` / `ticket_target`. Exponha `strategy_key`, `symbol`, `side`, `entry`, `stop`, `target`. Inclua `collect_errors` e `skipped` do jeito que o arquivo gravou, mais `as_of_utc` e `recorded_at_utc`. Arquivo ausente → listas vazias e `missing: true`.
- `validation_funnel`: uma linha por sugestão já existente no painel (TimesFM) e por oportunidade nativa. `decided` sai de `webhooks/journal.jsonl` (`result.status`, `result.reject_code` ou `result.reasons`) quando o `file_id` ou o `signal_id` bater. `broker_order_id` e o status de fill saem das linhas de ordem que o painel já carrega. PnL só se a linha já tiver o campo. Campo ausente fica vazio. Não calcule resultado.
- `last_tradingview_received_at`: última `received_at` em `signal_events` com `source` `tradingview`, reusando o `conn_factory` já usado na página. Sem livro → null.
Se um teste de prontidão exigir a frase antiga e a frase nova for a desta sprint, atualize só `tests/test_panel_paper_readiness.py`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-5-no-env-read
        target: src/panel_ops_data.py
        check: rg -n "DASHBOARD_OPERATOR_PASSWORD|C2_API4_KEY" src/panel_ops_data.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/panel_ops_data.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_panel_n101_data tests.test_panel_paper_readiness
**Aceite:** zero oportunidades com `collect_errors` vazio permanece lista vazia, sem oportunidade fabricada.

### Task N101.6 — Diagnosticar a auditoria de venda americana

**Entrega:** Nota com o que o código faz hoje e o que só a conta paper pode responder.
**Como conferir:** A nota diz que o laço não chama `paper-audit`, que o JSON já tem `timestamp_utc` e `account_shorting_enabled`, e que o arquivo de produção não foi aberto.
**Por quê:** A frase "não (auditoria gravada)" pode ser verdade da conta ou leitura velha. Ligar venda na corretora não é patch.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N101-short-audit.md

**executor_prompt**:
Escreva o diagnóstico em português simples. Cite `scripts/v4_ops_main.sh` (não há `paper-audit`), `src/paper_audit.py` (`timestamp_utc`, `account_shorting_enabled`) e `panel_ops_data.load_paper_audit_snapshot`. Não chame a Alpaca. Não proponha ligar `shorting` no código. A conclusão em duas linhas: o laço será atualizado em N101.7; se a conta devolver `shorting_enabled` false, a página continua "não" e a hora mostra quando isso foi lido. Ação sua: conferir a permissão de venda na conta paper.
**Aceite:** o arquivo existe e não altera `src/`.

### Task N101.7 — Regravar a auditoria paper em cada volta do laço

**Entrega:** Cada volta do supervisor de saúde que já existe regrava a auditoria paper com o comando que já existe.
**Como conferir:** O teste de layout mostra `paper-audit` dentro de `_health_supervisor`. A sintaxe do script fecha. O laço infinito não é disparado no teste.
**Por quê:** Sem essa chamada, a hora da venda fica congelada no último comando manual.

**Detalhe técnico**

depends_on: [N101.6]
files:
  - scripts/v4_ops_main.sh
  - tests/test_v4_ops_layout.py

**executor_prompt**:
No `_health_supervisor`, chame `/app/scripts/run.sh paper-audit` uma vez por volta, com `|| true`, no mesmo estilo dos outros comandos. Saída no caminho que `load_paper_audit_snapshot` já lê (`${DASHBOARD_ROOT:-/app/reports}/paper/paper-audit.json` via `--output`). Não crie variável nova de intervalo: o intervalo continua `PLATFORM_HEALTH_INTERVAL_SEC`. Não exporte chave. Não ligue venda. Falha do comando não apaga o JSON anterior (o comando já grava só no sucesso; não acrescente `rm`).
Teste: estenda `tests/test_v4_ops_layout.py` para achar a chamada dentro da função. Rode `sh -n scripts/v4_ops_main.sh`. Não execute o supervisor.
O script é laço infinito; o check de caller-level é a sintaxe mais o teste que procura a linha, não um boot do processo.
guardrail_contract:
  - class: caller-level
    convergence_check: sh -n scripts/v4_ops_main.sh && python3 -m unittest tests.test_v4_ops_layout
  - class: secrets
    guardrails:
      - id: n101-7-no-key
        target: scripts/v4_ops_main.sh
        check: rg -n "APCA|API_KEY|SECRET" scripts/v4_ops_main.sh && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: scripts/run.sh
    reuse_as: call
    convergence_check: rg "paper-audit" scripts/run.sh
**Aceite:** nenhuma flag de venda é forçada para true.

### Task N101.8 — Diagnosticar a lista nativa vazia

**Entrega:** Nota que explica quando zero oportunidades é resultado válido e quando é falha de coleta.
**Como conferir:** A nota lista os motivos que o código já grava e diz que o JSON de produção não foi lido.
**Por quê:** A página vai mostrar o arquivo. Julgar a estratégia antes disso inventaria sinal.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N101-native-zero.md

**executor_prompt**:
Documente, a partir de `src/native_strategy_scan.py`: snapshot `intelligence/native_strategy_opportunities.json` (`opportunities`, `collect_errors`, `as_of_utc`) e status `intelligence/native_strategy_scan.json` (`skipped`, `recorded_at_utc`). Motivos já gravados incluem `BOTH_SIDES_SAME_BAR`, `FX_MISSING`, `NO_SIZE`, `ALREADY_QUEUED`, `DRY_RUN`, `SNAPSHOT_STALE_OR_MISSING` e o retorno de `_gate_enqueue` / `_skip_short_non_us`. Zero itens com `collect_errors` vazio e `skipped` vazio significa que a coleta não achou setup. Lista de erros significa falha de dado. Não proponha limiar novo. Não altere fórmula de momentum, Tá Barato ou reversão média.
**Aceite:** nenhum arquivo em `src/`.

### Task N101.9 — Diagnosticar o webhook e o TradingView

**Entrega:** Nota que separa o que o serviço `trading-lab` já mostra do que está no outro serviço e na conta do TradingView.
**Como conferir:** A nota cita `WEBHOOK_HEALTH_URL unset`, a data 2026-11-01 como relato do operador, e não inventa URL.
**Por quê:** Seis semanas sem sinal pode ser serviço parado ou alerta desligado. Os dois são fora do patch de estratégia.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N101-webhook-tv.md

**executor_prompt**:
Cite `platform_health.probe_webhook`: sem `WEBHOOK_HEALTH_URL` o status é skipped com o detalhe já escrito. O serviço EasyPanel `trading-lab-webhook` não é substituído por esta frente. A hora do último `source=tradingview` em `signal_events` entra na página pela N101.5. Ações do operador: definir `WEBHOOK_HEALTH_URL` no serviço `trading-lab` apontando para a saúde do serviço que já existe; conferir se os alertas do TradingView ainda apontam para esse serviço. Não escreva URL de exemplo. Não leia token.
**Aceite:** nenhum arquivo em `src/`.

### Task N101.10 — Mostrar qual chamada da Collective2 devolveu 403

**Entrega:** O aviso 403 passa a incluir o caminho que o código já chama, e o laço demo repassa esse texto.
**Como conferir:** Teste com HTTP 403 devolve nota que começa com `C2_API_HTTP_403` e contém `/Strategies/GetStrategyActiveOrders`. A chave não aparece.
**Por quê:** O 403 de hoje não diz se a chamada foi a de ordens ativas. A chave vazia já tem outro aviso.

**Detalhe técnico**

depends_on: [N101.0]
files:
  - src/c2_signal_feed.py
  - src/c2_demo_ingest.py
  - tests/test_c2_signal_feed.py
  - tests/test_c2_demo_ingest.py

**executor_prompt**:
No `HTTPError` de `snapshot_paper_copy_ids`, mantenha o prefixo `C2_API_HTTP_{code}` e acrescente o `ENDPOINT` já definido no módulo (não reescreva a URL, não mude `BASE`). Não leia nem grave o corpo da resposta. Não logue `C2_API4_KEY`. `c2_demo_ingest` já copia nota que começa com `C2_API_`; garanta que o caminho sobreviva nessa cópia até `demo_loop_status.note`. Atualize os testes que comparam a nota exata. Não chame a rede. Não troque de endpoint.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-10-no-key-log
        target: src/c2_signal_feed.py
        check: rg -n "print\\(.*C2_API4_KEY|Authorization" src/c2_demo_ingest.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/c2_signal_feed.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_c2_signal_feed tests.test_c2_demo_ingest
**Aceite:** ids 114146885 e 148311109 não são hardcoded como aprovação nova. Eles só aparecem se o teste já os usava.

### Task N101.11 — Diagnosticar a ordem que ficou na fila

**Entrega:** Nota que explica como uma ordem fica `queued_intent` com `broker_order_id` vazio, e que esta sprint não apaga a AAPL de 2026-11-01.
**Como conferir:** A nota cita `broker_auto_allowed` e as três variáveis, e diz que o ambiente daquele dia não foi lido.
**Por quê:** Expirar a fila exige um prazo. Este plano não escolhe prazo.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N101-queued-intent.md

**executor_prompt**:
Leia `paper_gateway_queue.broker_auto_allowed` e a ordem em `process_after_gate_b`: a intenção é gravada e, se as três variáveis não autorizam o envio, a função volta sem chamar a corretora. As variáveis são `PAPER_SIGNAL_AUTO_ENABLED`, `PAPER_EXECUTION_ENABLED` e `PAPER_SIGNAL_ACCOUNT_ACK` igual a `I_AUTHORIZE_ALPACA_PAPER_ONLY`. `DEMO_OPERATION_OFF` é outro retorno (`BLOCKED`), não `queued_intent`. Não afirme que em 2026-11-01 as flags estavam desligadas: isso não está no git. Não proponha TTL, job de limpeza nem `DELETE`. A página (N101.13) mostra a linha no funil. A decisão de expirar fica com o operador, fora desta sprint.
**Aceite:** nenhum arquivo em `src/`.

### Task N101.12 — Gravar os limites em dólar pelo caminho que já audita

**Entrega:** A Central pode gravar os limites em dólar. O banco continua em centavos de real. Cada mudança passa pelo registro que já existe.
**Como conferir:** Teste envia perda diária 40 com taxa 5 e a linha fica em 20000 centavos, com `insert_trigger_change`. Sem taxa, a resposta recusa e a linha não muda.
**Por quê:** Os números hoje aparecem só para leitura. Você pediu para editá-los num lugar só.

**Detalhe técnico**

depends_on: [N101.1, N101.4]
files:
  - src/v4_web_dashboard.py
  - tests/test_panel_triggers.py
bom_ref: BOM-4

**executor_prompt**:
Estenda `POST /api/triggers` sem criar outra rota. Campos opcionais em dólar, números (`int` ou `float`, não bool): `capital_usd_fallback`, `max_risk_per_trade_usd`, `max_daily_loss_usd`, `max_weekly_loss_usd`, `max_aggregate_risk_usd`, `prodigy_risk_usd`. Converta para os campos `*_cents` já aceitos por `apply_trigger_patch`: centavos = dólar vezes `USD_BRL_REFERENCE` vezes 100, quantize half up para inteiro. Chame `apply_trigger_patch` / `insert_trigger_change` como hoje. Sem taxa válida, recuse o corpo que traz campo `_usd` e não grave. Os campos inteiros antigos continuam válidos. `max_open_positions`, `kill_switch_on` e `demo_operation_on` permanecem como estão. Recuse nome com live trading, como `reject_live_field_names` já faz. Não leia `.env` de disco; use `os.environ` só para a taxa, no mesmo espírito do resto do arquivo. Não mexa em `handle_login_post` além do que N101.4 já deixou: se precisar tocar a função, preserve o contrato da senha.
Testes em `tests/test_panel_triggers.py`. Não edite `tests/test_v4_web_dashboard.py` (dono: N101.4).
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-12-no-live-field
        target: src/v4_web_dashboard.py
        check: python3 -m unittest tests.test_panel_triggers
        pass_condition: exit 0
reuse_targets:
  - component: src/v4_web_dashboard.py
    reuse_as: extend
    convergence_check: rg "insert_trigger_change" src/v4_web_dashboard.py
**Aceite:** uma ida e volta com taxa 5: 40 dólares ↔ 20000 centavos. Cookie e senha intactos.

### Task N101.13 — Mostrar limites, fila, venda e o funil na página

**Entrega:** A Central edita os limites em dólar, a prontidão explica o mínimo vazio e a hora da venda, e a página mostra a lista nativa, o funil e o último sinal TradingView. A frase de senha de protótipo sai.
**Como conferir:** O HTML do teste contém o formulário em dólar, o aviso de mínimo vazio, a hora da auditoria, uma linha nativa e uma linha de funil com código de recusa. A frase "qualquer senha não vazia" não aparece.
**Por quê:** O dado montado na tarefa anterior precisa aparecer onde você já olha.

**Detalhe técnico**

depends_on: [N101.5, N101.12]
files:
  - src/panel_ops_html.py
  - tests/test_panel_n101_html.py
  - tests/test_panel_html_baseline.py

**executor_prompt**:
Consuma só as chaves definidas em N101.5. Não leia disco de novo se o bundle já trouxer o campo.
- Formulário dos limites em dólar posta os nomes `*_usd` de N101.12 para `/api/triggers`. Com `fx_configured` false, os campos ficam visíveis e desabilitados, com uma frase de que falta a taxa já configurada. `capital_usd` com `capital_source=broker_equity` aparece como patrimônio em uso, somente leitura; o fallback explícito é o campo editável `capital_usd_fallback`. Mostre `risk_pct` como valor gravado que não define o teto.
- Prontidão: se `timesfm_auto_queue` é `off_minimum_empty`, diga que a fila automática do TimesFM está desligada porque o mínimo está vazio. Não sugira um número.
- Mostre `paper_audit_timestamp_utc` ao lado do texto de venda US que já existe.
- Tabela nativa: estratégia, símbolo, lado, entrada, stop, alvo. Abaixo, `collect_errors` e `skipped`. Lista vazia com `missing` false permanece vazia.
- Funil: colunas sugestão, decisão (código da recusa quando houver), enviado (`broker_order_id` ou vazio), fill, resultado. A linha `queued_intent` sem id de corretora aparece como enfileirada e não enviada.
- Em `_platform_health_block`, mostre o status do webhook que já vem em `platform_health` e `last_tradingview_received_at`.
- Apague a frase "Protótipo: informe qualquer senha não vazia". Erro de senha recusada usa texto genérico, sem ecoar o que foi digitado.
Atualize o baseline de HTML se o teste comparar a página inteira. Não edite `panel_ops_data.py` nem `v4_web_dashboard.py`.
guardrail_contract:
  - class: secrets
    guardrails:
      - id: n101-13-no-prototype
        target: src/panel_ops_html.py
        check: rg -n "qualquer senha" src/panel_ops_html.py && exit 1 || exit 0
        pass_condition: exit 0
reuse_targets:
  - component: src/panel_ops_html.py
    reuse_as: extend
    convergence_check: python3 -m unittest tests.test_panel_n101_html tests.test_panel_html_baseline
**Aceite:** a página não oferece botão de conta real.

### Task N101.14 — Escrever o roteiro do que só o operador faz

**Entrega:** Um roteiro curto, em português, com o que esta sprint não resolve sozinha.
**Como conferir:** O roteiro tem senha, taxa, mínimo do TimesFM, venda na Alpaca, webhook, Collective2 e a ordem AAPL, cada um com a ação e sem valor secreto.
**Por quê:** Parte do que você viu hoje é ambiente e conta, não fórmula.

**Detalhe técnico**

depends_on: [N101.6, N101.8, N101.9, N101.11]
files:
  - docs/PAPER-UNBLOCK-OPERATOR.md

**executor_prompt**:
Escreva `docs/PAPER-UNBLOCK-OPERATOR.md` em português, a partir das notas N101.6, N101.8, N101.9 e N101.11. Inclua:
- `DASHBOARD_OPERATOR_PASSWORD` no serviço EasyPanel `trading-lab` (obrigatória para o login). `DASHBOARD_OPERATOR_SESSION` continua o valor do cookie.
- `DASHBOARD_LOGIN_MAX_ATTEMPTS` e `DASHBOARD_LOGIN_LOCKOUT_SEC` juntas, se quiser o bloqueio. Sem as duas, o bloqueio fica desligado.
- `USD_BRL_REFERENCE` obrigatória para converter a Central. Sem número de exemplo além de dizer que a taxa é a que você já usa.
- Mínimo de critérios do TimesFM: você grava na Análise Google. Vazio = fila automática desligada. Sem sugestão de número.
- Venda US: conferir `shorting` na conta paper. O laço só relê.
- `WEBHOOK_HEALTH_URL` no `trading-lab`, serviço `trading-lab-webhook` à parte, alertas do TradingView na conta deles. Sem URL inventada.
- Collective2: chave presente e mesmo assim HTTP 403 em `/Strategies/GetStrategyActiveOrders`. Conferir permissão da chave para os ids já aprovados. Sem colar a chave.
- AAPL `queued_intent` de 2026-11-01: a sprint não apaga. Expirar exige uma regra de idade que você ainda não deu.
Não leia `.env`. Não inclua segredo.
**Aceite:** o arquivo não contém chave, senha nem URL chutada.

### Task N101.15 — Rodar a suíte sem rede

**Entrega:** A suíte local fecha sem rede e sem ordem enviada.
**Como conferir:** O comando da suíte que o repositório já usa termina verde. O relatório cita o total e que LIVE segue false.
**Por quê:** As tarefas anteriores mexem em recusa, login e página. A suíte pega o que um teste isolado deixa passar.

**Detalhe técnico**

depends_on: [N101.2, N101.3, N101.7, N101.10, N101.13]
files: []

**executor_prompt**:
Rode a suíte de unittest do repositório sem rede, no mesmo jeito das sprints recentes (`python3 -m unittest discover -s tests` ou o atalho já documentado em `scripts/run.sh`, se ele não abrir socket). Não suba Docker. Não chame Alpaca, Collective2 nem TradingView. Se um teste fora dos arquivos das tarefas falhar só porque `risk_pct` deixou de substituir o teto ou porque a nota 403 ganhou o caminho, atualize esse teste e registre o arquivo. Não edite `src/` nesta tarefa. Se a falha for de comportamento, pare e deixe a tarefa dona corrigir. `orders_sent` não vira evidência de fill.
**Aceite:** suíte verde, LIVE false, vendor não modificado.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `docs/ROADMAP.md` | `## Sprint N100 — Todas as estratégias operando na conta demo` |
| `docs/FINDINGS.md` | linhas F-042 a F-045 e o índice |
| `docs/PROJECT-BRIEF.md` | `## Plano de Montagem` BOM-2 e BOM-4 |
| `ENGINEERING_RULES.md` | Engineering rule 1 — REUSE FIRST; Engineering rule 3 — MANDATORY GIT FIRST CHECKLIST |
| `.cursor/rules/10-general.mdc` | Live trading; Evidence |
| `src/strategy_catalog.py` | `UPSTREAM_VENDOR_PIN` |
| `src/risk_control_flags.py` | `TIGHT_DEFAULTS`; `_FETCH_SQL` em `control_flags` |
| `src/gate_b_risk.py` | `config_for_fx`; `evaluate_signed_signal` |
| `src/operation_params.py` | `resolve_max_loss_usd`; `_fetch_paper_equity_brl` |
| `src/signal_paper_runner.py` | `_parallel_usd_limits`; `risk_check` |
| `src/v4_web_dashboard.py` | `handle_login_post`; `apply_trigger_patch`; `TRIGGER_PATCH_FIELDS` |
| `src/panel_ops_html.py` | frase do protótipo de login; venda US; `_platform_health_block` |
| `src/panel_ops_data.py` | `load_paper_audit_snapshot`; `paper_readiness` |
| `src/paper_audit.py` | `timestamp_utc`; `account_shorting_enabled` |
| `src/paper_gateway_queue.py` | `broker_auto_allowed` |
| `src/platform_health.py` | `probe_webhook` |
| `src/native_strategy_scan.py` | `persist_opportunities_snapshot`; `_persist_status` |
| `src/c2_signal_feed.py` | `ENDPOINT`; nota `C2_API_HTTP_` |
| `src/c2_demo_ingest.py` | cópia da nota para o status do laço |
| `scripts/v4_ops_main.sh` | `_health_supervisor`; ausência de `paper-audit` |
| `migrations/001_ledger_up.sql` | `CREATE TABLE control_flags` |
| `migrations/002_triggers_up.sql` | colunas de centavos em `control_flags` |

### Contratos afetados

- `POST /api/triggers` ganha campos opcionais em dólar. Os campos inteiros em centavos continuam válidos. A auditoria continua `insert_trigger_change` em `control_flags`.
- Colunas de `control_flags` não mudam. Não há migration nova.
- Cookie `trading_lab_session` mantém o valor de `DASHBOARD_OPERATOR_SESSION`. A senha passa a ser `DASHBOARD_OPERATOR_PASSWORD`.
- `paper-audit.json` ganha regravação pelo laço. O formato do JSON é o que `paper_audit.audit` já escreve.
- Arquivos `intelligence/native_strategy_*.json` são só leitura para o painel.
- A nota Collective2 `C2_API_HTTP_{code}` passa a incluir o caminho `/Strategies/GetStrategyActiveOrders`. A URL base não muda.
- Nenhum serviço EasyPanel novo. `trading-lab-webhook` permanece o outro serviço.
- `LIVE_TRADING_ENABLED` permanece false.

### Assumido

- O patrimônio de 5 mil dólares é o relato do operador em 2026-12-15. Este plano não consultou a corretora.
- Os tickets AMD e PNC são o relato do painel de produção. O teste usa esses preços contra os centavos já gravados. Ele não afirma que o caixa da corretora era o orçamento do portão.
- A lista nativa vazia às 18:15 UTC pode ser ausência de setup. Sem o JSON de produção, o plano não trata isso como defeito de fórmula.
- A venda americana marcada como não pode ser a conta ou uma auditoria antiga. O arquivo de produção não foi aberto aqui.
- O silêncio do TradingView desde 2026-11-01 pode ser alerta desligado fora da plataforma. TradingView e o serviço de webhook não foram consultados.
- O HTTP 403 da Collective2, com chave presente, pode ser chave recusada ou falta de permissão no endpoint. A API não foi chamada de novo.
- A ordem AAPL pode ter ficado na fila porque o envio automático estava desligado naquele dia. O ambiente de 2026-11-01 não está no repositório. A sprint não apaga essa linha.

### O que só você faz

1. Gravar `DASHBOARD_OPERATOR_PASSWORD` no serviço `trading-lab` no EasyPanel. Se quiser bloqueio por tentativas, gravar também `DASHBOARD_LOGIN_MAX_ATTEMPTS` e `DASHBOARD_LOGIN_LOCKOUT_SEC`.
2. Manter `USD_BRL_REFERENCE` definida. Sem ela o save em dólar recusa.
3. Decidir o mínimo de critérios na Análise Google, se quiser a fila automática do TimesFM. Vazio deixa a fila desligada.
4. Conferir na conta paper da Alpaca se a venda a descoberto está permitida. O código só relê a auditoria.
5. Definir `WEBHOOK_HEALTH_URL` no `trading-lab` e conferir o serviço `trading-lab-webhook` e os alertas do TradingView.
6. Na Collective2, conferir se a chave pode chamar `GetStrategyActiveOrders` para os ids já aprovados (114146885 e 148311109).
7. Decidir, noutra conversa, se a AAPL `queued_intent` de 2026-11-01 deve expirar e com qual idade. Esta sprint não apaga.
