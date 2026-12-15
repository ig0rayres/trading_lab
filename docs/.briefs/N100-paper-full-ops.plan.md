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
sprint_id: N100
category: N
planner: planejador-melhorias
status: approved
plan_only: false
titulo_humano: Três famílias operam na demo pelo painel
review: senior+qa
sprint_atual_unchanged: true
open_decision: []
operator_locked:
  - Data 2026-12-15
  - LIVE_TRADING_ENABLED permanece false; sem host live, sem chave live, sem caminho de ordem real
  - Autorização de conta demo Alpaca PAPER apenas
  - D-MOM = promover a regra já existente em src/lab.py, compra e venda com os mesmos números
  - D-TB = promover a regra já existente em src/market_opportunities.py, compra e venda com os mesmos números; stop e alvo pelo caminho estrutural N97
  - D-MR = entrada pelo scanner upstream, tag oversold_bounce, via src/original.py; venda é o espelho com o rsi upstream; sai de NEVER_PAPER_KEYS
  - Fase no painel é o liga/desliga de cada família; sem flag de ambiente nova
  - Instalação nova: momentum, ta_barato e mean_reversion nascem paper_limited; linha já existente não muda
  - Venda na corretora só em US_EQUITY; B3 e cripto continuam só compra, como o corredor já impõe
  - KNOWN_SYMMETRY_GAPS permanece vazio
  - Um branch, um pedido de revisão, um deploy do serviço trading-lab
  - Este rascunho não define sprint_atual
git_first:
  worktree_head: a05520f48b941186c3c046d11fd8d35bdd771eaf
  branch: front/paper-full-ops
  origin_main: a05520f48b941186c3c046d11fd8d35bdd771eaf
  vendor_checkout_sha: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  github_head_ls_remote: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
  github_head_matches_pin: true
  vendor_momentum_or_ta_barato_hits: 0
  vendor_oversold_bounce: trader-scanner/scan.py find_setups
  verified_this_turn: true
---

# Sprint N100 — Três famílias na conta demo, fase no painel

> Rascunho `/pmo plan` reescrito em 2026-12-15 com decisões travadas · worktree `paper-full-ops` · branch `front/paper-full-ops` · base `a05520f` · `plan_only: true`
> **Não** define `sprint_atual`. Um pedido de revisão. Um merge. Um deploy do `trading-lab`.
> `LIVE_TRADING_ENABLED` permanece false. O vendor não é editado.

## Classificação

Categoria **N**. Subtipo **feature-sem-domínio**: controle na página que já existe, três produtores que reusam fórmula já escrita, mesma fila e o mesmo Gate B. Sem tabela nova e sem serviço EasyPanel novo.

```yaml
category: N
subtype: feature-sem-dominio
confidence: alta
plan_only: true
sprint_atual_unchanged: true
sprint_size: large
one_pr: true
one_merge_to_main: true
one_deploy: trading-lab
live_trading: false
paper_demo_authorized: true
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
decisions_locked_on: 2026-12-15
```

> Status: planejada
> titulo_humano: Três famílias operam na demo pelo painel
> plan_only: true (não define sprint_atual)

### Em uma frase

Momentum, Tá Barato e reversão média passam a montar compra e venda na conta demo com a regra que o código já tem, você liga ou desliga cada uma pela fase na página Estratégias, e essa página mostra o que ainda segura a ordem — a conta real continua desligada.

### O que muda para você

- Na página Estratégias, cada família ganha um seletor de fase. Paper limitado ou validado liga; pesquisa ou sombra desliga. A mudança fica registrada como hoje.
- As três famílias ganham ticket de compra e de venda. Venda só segue para a corretora em ação americana, e só se a conta demo permitir venda. B3 e cripto continuam só compra.
- A mesma página lista cada interruptor que já existe e o limite de venda de cada mercado, sem comando e sem mostrar chave.
- Instalação nova já nasce com essas três em paper limitado. O que já está no banco fica como está até você mudar no painel.
- A fila estrutural que já existe na Análise Google continua valendo: com ela desligada, o ticket não entra na fila. Não há interruptor novo de ambiente.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Fase ligável na página Estratégias | Abrir Estratégias, mudar uma fase e ver a tabela atualizar, com o registro da mudança |
| 2 | Compra e venda das três famílias | Pedir o teste de simetria: os dois lados fecham o bracket, a lista de lacunas continua vazia, e venda fora de ação americana não entra na fila |
| 3 | Leitura de prontidão | Na mesma página, ler ligado ou desligado, o limite de venda por mercado, e se a auditoria paper já gravou a permissão de venda da conta |
| 4 | Um pacote no ar | Um pedido de revisão; depois do deploy, a fase antiga só muda quando você mexe no seletor |

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Depende de | Arquivos |
|--------|---------|--------|------------|----------|
| [ ] | P | N100.0 Registrar a base e o reuso | — | `docs/.briefs/N100-GIT-FIRST-REUSE.md` |
| [ ] | M | N100.1 Colocar o seletor de fase na página de estratégias | N100.0 | `src/panel_ops_html.py`, `src/panel_ops_data.py`, `src/v4_web_dashboard.py`, `tests/test_panel_strategy_phase.py` |
| [ ] | M | N100.3 Montar o ticket de momentum nos dois lados | N100.0 | `src/lab.py`, `tests/test_lab.py`, `tests/test_momentum_ticket.py` |
| [ ] | M | N100.4 Montar o ticket de Tá Barato nos dois lados | N100.0 | `src/market_opportunities.py`, `tests/test_ta_barato_ticket.py` |
| [ ] | M | N100.5 Montar o sinal diário da reversão média com o scanner upstream | N100.0 | `src/original.py`, `src/mean_reversion.py`, `tests/test_mean_reversion_signal.py` |
| [ ] | M | N100.6 Abrir as três famílias no catálogo | N100.3, N100.4, N100.5 | `src/strategy_catalog.py`, `tests/test_strategy_catalog.py`, `tests/test_gate_b_risk.py`, `tests/test_panel_triggers.py`, `tests/test_n98_6_level_contract.py`, `tests/test_n17_ta_barato.py`, `tests/test_strategy_homolog_traceability.py`, `tests/test_v4_web_dashboard.py` |
| [ ] | M | N100.7 Enfileirar as três famílias no laço que já existe | N100.6 | `src/native_strategy_scan.py`, `src/day_radar.py`, `scripts/run.sh`, `scripts/v4_ops_main.sh`, `tests/test_native_strategy_scan.py` |
| [ ] | M | N100.8 Provar compra e venda sem lacuna | N100.7 | `tests/test_n99_long_short_symmetry.py` |
| [ ] | M | N100.2 Mostrar a prontidão da conta demo | N100.1, N100.6, N100.7 | `src/panel_ops_html.py`, `src/panel_ops_data.py`, `src/paper_audit.py`, `tests/test_panel_paper_readiness.py` |
| [ ] | P | N100.9 Escrever o dossiê e alinhar os textos | N100.6, N100.7 | `docs/MEAN-REVERSION-PAPER-DECISION.md`, `docs/STRATEGY-LEVELS.md`, `docs/NATIVE-ORDERS-BLOCKERS.md`, `docs/REQUIREMENTS.md`, `.cursor/rules/20-backend-python.mdc` |
| [ ] | P | N100.10 Rodar a suíte sem rede | N100.2, N100.8, N100.9 | nenhum arquivo de produto |
| [ ] | P | N100.11 Preparar o único pedido de revisão | N100.10 | nenhum arquivo de produto |

**Ondas (arquivos disjuntos dentro da mesma onda; um PR):**

1. `N100.0`
2. `N100.1` ao mesmo tempo que `N100.3`, `N100.4` e `N100.5` (painel ≠ laboratório ≠ tela de sombra ≠ scanner)
3. `N100.6`
4. `N100.7`
5. `N100.8` ao mesmo tempo que `N100.9` (só o teste de simetria ≠ só documentos)
6. `N100.2` (volta a editar o painel, por isso espera a onda 2)
7. `N100.10` → `N100.11`

N100.2 espera N100.7 porque a prontidão aponta os produtores que o laço acaba de criar. N100.1 e N100.2 compartilham `src/panel_ops_html.py` e `src/panel_ops_data.py`, em ondas diferentes.

## Tamanho e o que cabe neste deploy

Sprint **grande**, um PR só, como pedido. Cabe num deploy porque nenhuma fórmula é inventada: momentum e Tá Barato já estão no repositório, a reversão média já está no scanner upstream, o stop/alvo geral já é `compose_structural_levels`, e a fila já existe. O trecho pesado é o laço (N100.7), não a matemática.

Ordem de valor dentro desse único PR, se o implementador precisar escolher o que deixar verde primeiro: seletor de fase, as três funções puras, o catálogo, o laço, a simetria, a prontidão, o dossiê. Não abrir um segundo pedido de revisão com a metade. Suíte vermelha segura o PR.

O que este pacote não faz sozinho: não muda a fase que já está no Postgres; não liga `structure_queue_enabled` (o formulário da Análise Google já faz isso); não consulta a corretora a cada abertura da página.

## Git First

Pin local e `HEAD` remoto de `Jakeschincariol/day-trader-skill`: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Busca no checkout por momentum e Tá Barato: zero. `oversold_bounce` está em `trader-scanner/scan.py` (`find_setups`, RSI de ontem abaixo de 30 e fechamento de hoje para cima). `src/original.py` hoje exige do scanner só `orb_hit`. A frente não contém `vendor/`; a leitura usou o checkout do pin.

### Quality Brief (Sprint N100)

## Technical Brief — Sprint N100

sprint: N100
modulos: [src/lab.py, src/market_opportunities.py, src/original.py, src/mean_reversion.py, src/native_strategy_scan.py, src/strategy_catalog.py, src/structural_levels.py, src/timesfm_scan.py, src/panel_ops_html.py, src/day_radar.py]
gerado_em: 2026-12-15
origem: planejador, a partir do código lido; auditor-senior separado não foi disparado

### Quality Constraints
- Maintain: fase só muda por `validate_strategy_patch` / `apply_strategy_patch` / `insert_trigger_change`; seed segue `ON CONFLICT DO NOTHING`.
- Maintain: `LIVE_TRADING_ENABLED` false; o painel não grava ambiente; o vendor não é editado.
- Maintain: stop/alvo de Tá Barato e reversão média só por `timesfm_scan.compose_structural_levels`; momentum só por `structure_levels_zigzag` + `atr_of`.
- Avoid: reimplementar RSI, ATR ou o scanner; evitar segundo cliente HTTP de cotação.
- Avoid: afirmar fill; `orders_sent` nos testes novos permanece 0; não ler `.env`.

### Technical Advisory
- [ABORDAGEM] Função pura recebe barras e `now` injetado; o laço é o único lugar que busca dado, pelo fetcher que já existe.
- [RISCO] `ticket_strategy_key` devolve `signal_copy` para tudo que não é `orb_upstream`; o ticket novo tem de gravar `strategy_key` explícito.
- [RISCO] `signal_source_on` é o interruptor do TimesFM, não destas três famílias. A fase é o liga/desliga delas. A fila estrutural continua sendo o portão já existente.

---
> EXPIRES at end of Sprint N100. Not reusable in future sprints without a new preventive audit.

Cada task M cola este bloco no início do `executor_prompt`.

### Task N100.0 — Registrar a base e o reuso

**Entrega:** Inventário com o commit da frente, o commit do vendor e onde estão o RSI, o momentum e a tela de Tá Barato.
**Como conferir:** Abrir o inventário e ver o pin igual ao HEAD remoto, a linha do `oversold_bounce` e a frase de que momentum e Tá Barato não estão no upstream.
**Por quê:** A regra do repositório manda cravar o commit antes de ligar estratégia. Este planejamento já leu; o implementador confirma de novo.

**Detalhe técnico**

depends_on: []
files:
  - docs/.briefs/N100-GIT-FIRST-REUSE.md

**executor_prompt**:
Regrave o Git First antes de editar `src/`. Confirme o SHA do checkout em `UPSTREAM_DIR` e `git ls-remote https://github.com/Jakeschincariol/day-trader-skill HEAD`. Se divergir de `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, pare.
Registre: `scan.py` `rsi` e `find_setups` / `oversold_bounce`; `src/original.py` `SCRIPTS['scanner']` hoje só exige `orb_hit`; `lab.py` sinal e `momentum_structural_stop`; `market_opportunities.py` `DROP_RADAR` e `inspect`; `timesfm_scan.compose_structural_levels`. Não edite o vendor. Não leia `.env`.
reuse_targets:
  - component: src/original.py
    reuse_as: call
    convergence_check: rg "orb_hit" src/original.py
  - component: src/strategy_catalog.py
    reuse_as: call
    convergence_check: rg "UPSTREAM_VENDOR_PIN" src/strategy_catalog.py

**Aceite:** o arquivo cita os SHA e o ponto do `oversold_bounce`. Remoto inacessível vira a frase `Git First remoto não verificado` e a implementação para.

### Task N100.1 — Colocar o seletor de fase na página de estratégias

**Entrega:** Em Estratégias, cada família ganha o controle da fase. A gravação usa o caminho que já existe. Família ainda proibida para paper não oferece fase de paper.
**Como conferir:** Na página, trocar a fase de uma família permitida e ver a tabela bater com o que foi salvo. A frase de promoção fora do menu sai dessa página.
**Por quê:** A fase é o liga e desliga que você pediu. Hoje a página só mostra.

**Detalhe técnico**

depends_on: [N100.0]
files:
  - src/panel_ops_html.py
  - src/panel_ops_data.py
  - src/v4_web_dashboard.py
  - tests/test_panel_strategy_phase.py

Estado atual: `render_strategies_page` lista chave, fase e “paper permitido”, com o texto de promoção fora do menu. O command panel antigo repete “fora do painel”. O PATCH já existe: `validate_strategy_patch`, `apply_strategy_patch`, `dispatch_patch` em `/api/strategies/`, auditoria em `trigger_changes`. Sessão de operador no `do_PATCH`.

Estado desejado: seletor por linha, `fetch` PATCH no mesmo estilo de `patchTriggers`, corpo `{"phase": "..."}`. Opções de paper somem para quem estiver em `NEVER_PAPER_KEYS` **lido do catálogo na hora**, sem cravar `mean_reversion` no HTML. Quando N100.6 esvaziar o cadeado, a página passa a oferecer paper sem segundo patch de markup. Notas de “somente leitura” e “fora do menu” passam a apontar este seletor. Sem rota nova. Sem escrever ambiente. Sem mudar `DEFAULT_PHASE_BY_KEY` nesta task.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco acima desta task.
Melhoria: seletor de fase em `/estrategias`.
Reuse targets:
  reuse_targets:
    - component: src/v4_web_dashboard.py
      reuse_as: call
      convergence_check: rg "validate_strategy_patch|/api/strategies/" src/v4_web_dashboard.py
    - component: src/panel_ops_html.py
      reuse_as: extend
      convergence_check: rg "api/strategies/" src/panel_ops_html.py
    - component: src/strategy_catalog.py
      reuse_as: call
      convergence_check: rg "NEVER_PAPER_KEYS" src/panel_ops_data.py
Testes:
  - tests.test_panel_strategy_phase.StrategyPhaseControlTests.test_each_row_posts_phase_patch
  - tests.test_panel_strategy_phase.StrategyPhaseControlTests.test_never_paper_key_hides_paper_phases
  - tests.test_panel_strategy_phase.StrategyPhaseControlTests.test_patch_audits_and_sends_no_order
  - tests.test_panel_triggers.PanelTriggerHttpTests.test_orb_to_paper_limited_passes_patch_validation
Não altere `tests/test_panel_triggers.py` nesta task (N100.6 muda o 422 da reversão média). Servidor no processo. Sem rede.

**Aceite:** a página grava fase pelo PATCH já existente; a proibição de paper acompanha o conjunto do catálogo; o seed não muda.

### Task N100.3 — Montar o ticket de momentum nos dois lados

**Entrega:** Uma função pura que, com barras já fechadas, devolve compra ou venda com entrada, stop e alvo, ou um motivo de recusa. Os números são os que já estão no laboratório, espelhados na venda.
**Como conferir:** Teste com barras fictícias: compra quando o fechamento supera os cinco anteriores e o volume passa de 1,5 vez a média; venda no espelho; sem estrutura, os dois lados recusam; nenhum pedido sai.
**Por quê:** Você travou promover essa regra, nos dois lados, com os mesmos números.

**Detalhe técnico**

depends_on: [N100.0]
files:
  - src/lab.py
  - tests/test_lab.py
  - tests/test_momentum_ticket.py

Compra, já em `lab.signal` quando `strategy=='momentum'`: índice `>= 5`, fechamento maior que o máximo dos cinco fechamentos anteriores, volume maior que 1,5 vez a média do volume dessas cinco barras. Não altere esse predicado. `timesfm_criteria._momentum_status` continua chamando `lab.signal('momentum', ...)` e continua “não se aplica” na venda do voto. O voto não vira ticket.

Venda, espelho travado em 2026-12-15: fechamento menor que o mínimo dos cinco fechamentos anteriores e a mesma condição de volume. Implementar em função nova ao lado, sem copiar a matemática para outro arquivo.

Entrada do ticket: a abertura da primeira barra **depois** da barra do sinal, sem o slippage de `simulate`. A função só devolve ticket quando essa barra existe. Stop com barras até a barra do sinal, inclusive, como na N99.13. Compra: `momentum_structural_stop` (ZigZag M=2, K=1, `structure_levels_zigzag(side='buy')`, ATR por `atr_of` via `original.py`). Venda: o mesmo helper com `side='sell'` (a função de níveis já tem ramo de venda). Alvo: entrada + 1,5 vez o risco na compra; entrada − 1,5 vez o risco na venda. Sem estrutura ou stop do lado errado: recusa com o motivo que o helper já devolve. Não usar `stop_pct` de 0,75%. Não usar `target_r` das configurações de operação neste ticket (o 1,5 está travado aqui).

`levels_source` estável: `lab_momentum`. `strategy_key`: `momentum`. Esta task não enfileira e não abre rede. `simulate` de orb/vwap permanece com o percentual.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: src/lab.py
      reuse_as: extend
      convergence_check: rg "momentum_structural_stop|1.5" src/lab.py
    - component: src/structural_levels.py
      reuse_as: call
      convergence_check: rg "structure_levels_zigzag" src/lab.py
    - component: src/original.py
      reuse_as: call
      convergence_check: rg "atr_of" src/lab.py
Testes:
  - tests.test_lab.N9913MomentumStructuralStopTests
  - tests.test_momentum_ticket.MomentumTicketTests.test_long_uses_existing_rule_and_next_open
  - tests.test_momentum_ticket.MomentumTicketTests.test_short_mirrors_close_volume_and_swing_high
  - tests.test_momentum_ticket.MomentumTicketTests.test_missing_structure_refuses_both_sides
  - tests.test_timesfm_criteria.TimesFmCriteriaStrengthOrbMomentumTests.test_momentum_sell_side_stays_na_without_lab
Não quebre esse contrato do voto. Sem rede. Sem `datetime.now` no teste.

**Aceite:** compra intacta; venda é o espelho; `orders_sent` não aparece como fill; orb/vwap do laboratório intactos.

### Task N100.4 — Montar o ticket de Tá Barato nos dois lados

**Entrega:** Compra com a queda e o repique que a tela de sombra já calcula; venda com a alta e a rejeição espelhadas; stop e alvo pelo caminho estrutural geral. A tela de sombra continua sem ordem.
**Como conferir:** Teste com barras fictícias nos dois lados, com e sem repique, e com parâmetros estruturais ausentes. A resposta de sombra antiga continua com ordem zero.
**Por quê:** Você travou usar essa regra, nos dois lados, e herdar o stop da plataforma em vez de criar outro.

**Detalhe técnico**

depends_on: [N100.0]
files:
  - src/market_opportunities.py
  - tests/test_ta_barato_ticket.py

`inspect` permanece `mode: SHADOW_ONLY`, `paper_approved: false`, `orders_sent: 0`. Não transforme essa função em envio.

Compra: chamar `inspect`. Disparo = queda contra o pico das cinco barras anteriores `>= DROP_RADAR[market]` (5 EUA e B3, 8 cripto) e repique `last > fechamento anterior` e `last > média da máxima e mínima da barra anterior`.

Venda, função nova no mesmo arquivo, mesmos dicionários `DROP_RADAR` e `DROP_EXTREME`: alta contra o vale das cinco barras anteriores `>= DROP_RADAR[market]`; rejeição = último fechamento menor que o anterior e menor que a média da máxima e mínima da barra anterior. `DROP_EXTREME` continua só informativo (`extreme_drop`), não é portão de ticket.

Entrada do ticket: o último fechamento que a tela já usa (`prices[-1]`). Stop e alvo: `timesfm_scan.compose_structural_levels` com detector, M, K, `target_r` e `min_reward_risk` lidos de `operation_params` (o mesmo objeto que o scan TimesFM já passa). Parâmetro ausente devolve o motivo que `compose_structural_levels` já devolve (`STRUCTURE_PARAMS_UNSET`, `STRUCTURE_ZIGZAG_M_UNSET`, `STRUCTURE_ATR_K_UNSET`, `NO_STRUCTURE`, `REWARD_RISK_BELOW_MIN`). Não preencher M nem K com o 2 e o 1 do momentum.

`levels_source`: `structure_1h`. `strategy_key`: `ta_barato`. Barras de teste em memória. Esta task não busca Yahoo.

Flags de `issues` — ver D-TB-FLAGS. A spec desta task é a recomendação: bloqueiam ticket `QUALITY_UNVERIFIED`, `VOLATILITY_UNAVAILABLE`, `REVERSAL_UNCONFIRMED` e `DROP_BELOW_RADAR_THRESHOLD`. `CATALYST_NOT_REVIEWED` fica no registro da sombra e não bloqueia o ticket. `REVERSAL_UNCONFIRMED` na venda significa rejeição ausente.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: src/market_opportunities.py
      reuse_as: extend
      convergence_check: rg "DROP_RADAR" src/market_opportunities.py
    - component: src/timesfm_scan.py
      reuse_as: call
      convergence_check: rg "compose_structural_levels" src/market_opportunities.py
Testes:
  - tests.test_ta_barato_ticket.TaBaratoTicketTests.test_long_drop_and_rebound_calls_structural_levels
  - tests.test_ta_barato_ticket.TaBaratoTicketTests.test_short_rise_and_rejection_mirrors_thresholds
  - tests.test_ta_barato_ticket.TaBaratoTicketTests.test_unset_structure_params_refuse
  - tests.test_ta_barato_ticket.TaBaratoTicketTests.test_catalyst_flag_does_not_block_under_recommendation
  - tests.test_ta_barato_ticket.TaBaratoTicketTests.test_inspect_stays_shadow_orders_sent_zero
  - tests.test_n17_ta_barato.N17UpstreamFormulaTests.test_command_panel_ta_barato_shadow_not_run
Sem rede.

**Aceite:** sombra intacta; os dois lados usam `DROP_RADAR`; stop/alvo não são calculados de novo fora de `compose_structural_levels`.

### Task N100.5 — Montar o sinal diário da reversão média com o scanner upstream

**Entrega:** Compra quando o scanner upstream marca `oversold_bounce`. Venda quando o RSI upstream da véspera passa de 70 e o dia fecha para baixo. Stop e alvo pelo mesmo caminho estrutural da task anterior.
**Como conferir:** Teste com fechamentos fictícios chama o `rsi` carregado por `original.py`. O arquivo do vendor permanece intocado. Sem estrutura, recusa.
**Por quê:** Você travou essa entrada e o espelho, e proibiu reescrever o RSI.

**Detalhe técnico**

depends_on: [N100.0]
files:
  - src/original.py
  - src/mean_reversion.py
  - tests/test_mean_reversion_signal.py

Em `SCRIPTS['scanner']`, a tupla exigida passa a incluir `rsi` e `find_setups`, além de `orb_hit`. Não copie o corpo de `rsi`.

`src/mean_reversion.py` (módulo novo em `src/`, não um pacote paralelo):

- Compra: `find_setups(closes)` contém `oversold_bounce` (RSI 14 da véspera `< 30` e último fechamento `>` penúltimo). Isso já está no upstream; só leia a tag.
- Venda: `rsi(closes[:-1]) > 70` e último fechamento `<` penúltimo. 70 é o espelho travado de 30 (`100 - 30`), calculado com a função upstream. Não acrescente tag dentro do vendor. Não há tag `overbought` no pin.
- Fecha o dia com `daily_closes` do mesmo módulo upstream quando a série for americana. `now` entra como argumento. Teste usa instante fixo.
- Entrada: último fechamento diário completo.
- Stop e alvo: `compose_structural_levels`, igual à N100.4. `levels_source`: `structure_1h`. `strategy_key`: `mean_reversion`.
- Mercado desta função pura: `US_EQUITY`. O relógio que descarta o dia incompleto é o de `daily_closes` (sessão Eastern do scanner). Não criar horário de B3. B3 e cripto não entram nesta varredura; a prontidão diz isso. Os dois lados existem na ação americana.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: src/original.py
      reuse_as: extend
      convergence_check: rg "find_setups" src/original.py
    - component: src/mean_reversion.py
      reuse_as: call
      convergence_check: rg "find_setups|\\.rsi\\(" src/mean_reversion.py
    - component: src/timesfm_scan.py
      reuse_as: call
      convergence_check: rg "compose_structural_levels" src/mean_reversion.py
Proibido: função `rsi` local; edição em `vendor/`.
Testes:
  - tests.test_mean_reversion_signal.MeanReversionSignalTests.test_long_is_upstream_oversold_bounce
  - tests.test_mean_reversion_signal.MeanReversionSignalTests.test_short_uses_upstream_rsi_above_70
  - tests.test_mean_reversion_signal.MeanReversionSignalTests.test_loader_requires_rsi_and_find_setups
  - tests.test_mean_reversion_signal.MeanReversionSignalTests.test_unset_structure_refuses
Pule o módulo se `UPSTREAM_DIR` não tiver `trader-scanner/scan.py`, no mesmo estilo de `_upstream_ready` da simetria. Sem rede. `now` injetado.

**Aceite:** o diff do vendor é vazio; o teste falha se `mean_reversion.py` definir outro RSI.

### Task N100.6 — Abrir as três famílias no catálogo

**Entrega:** Instalação nova nasce com as três em paper limitado. O cadeado da reversão média sai. O carimbo de fórmula upstream ausente sai de momentum e Tá Barato. A linha que já existe no banco não é reescrita.
**Como conferir:** Teste de catálogo: fase semente paper limitado; Gate B aceita as três quando a fase é paper e recusa quando é sombra; o PATCH da reversão média para paper deixa de responder proibido.
**Por quê:** Sem isso, o ticket novo morre no Gate B mesmo com a fórmula pronta. Você travou esse desenho no precedente do rompimento da abertura.

**Detalhe técnico**

depends_on: [N100.3, N100.4, N100.5]
files:
  - src/strategy_catalog.py
  - tests/test_strategy_catalog.py
  - tests/test_gate_b_risk.py
  - tests/test_panel_triggers.py
  - tests/test_n98_6_level_contract.py
  - tests/test_n17_ta_barato.py
  - tests/test_strategy_homolog_traceability.py
  - tests/test_v4_web_dashboard.py

`DEFAULT_PHASE_BY_KEY`: `momentum`, `ta_barato` e `mean_reversion` passam a `paper_limited`. `ensure_strategy_defaults` continua `ON CONFLICT DO NOTHING`. Comentário no catálogo com a data 2026-12-15 e as três decisões.

`NEVER_PAPER_KEYS` fica vazio. `UPSTREAM_FORMULA_BLOCKED_KEYS` fica vazio. As funções permanecem, para a prontidão ler “nenhuma chave neste conjunto”.

`tests/test_n98_6_level_contract.py`: as três chaves passam a `ticket: True`, com produtor e `levels_source` (`lab_momentum` ou `structure_1h`). Acrescentar `lab_momentum` a `LEVELS_SOURCES_ALLOWED`. Recusa some do contrato dessas chaves.

`test_mean_reversion_to_paper_limited_is_422` passa a esperar aceitação, no mesmo espírito de `test_orb_to_paper_limited_passes_patch_validation`. `test_mean_reversion_never_paper_even_if_phase_paper` e `GateBRiskTest.test_mean_reversion_not_paper` passam a esperar passagem com fase paper e `STRATEGY_PHASE_BLOCKED` com sombra. Testes que exigem as duas chaves dentro de `UPSTREAM_FORMULA_BLOCKED_KEYS` passam a exigir conjunto vazio. O painel de comando que marcava `upstream_formula: BLOCKED` em Tá Barato acompanha o conjunto vazio.

Não edite `src/panel_ops_html.py` aqui.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: src/strategy_catalog.py
      reuse_as: extend
      convergence_check: rg "ON CONFLICT \\(strategy_key\\) DO NOTHING" src/strategy_catalog.py
    - component: tests/test_n98_6_level_contract.py
      reuse_as: extend
      convergence_check: rg "lab_momentum" tests/test_n98_6_level_contract.py
Testes:
  - tests.test_strategy_catalog.StrategyCatalogTest.test_orb_paper_limited_allowed
  - tests.test_strategy_catalog.StrategyCatalogTest (casos novos das três sementes paper_limited e do cadeado vazio)
  - tests.test_gate_b_risk.GateBRiskTest.test_mean_reversion_not_paper
  - tests.test_panel_triggers.PanelTriggerHttpTests.test_mean_reversion_to_paper_limited_is_422
  - tests.test_n98_6_level_contract.N986CatalogCoverageTests.test_every_catalog_key_is_declared_and_no_extra
  - tests.test_n17_ta_barato.N17UpstreamFormulaTests.test_g_form_blocked_keys
Sem `UPDATE` de `strategy_states`. Sem rede.

**Aceite:** semente nova paper limitado; conflito não altera linha; Gate B da sombra continua recusando; suíte dos testes listados verde.

### Task N100.7 — Enfileirar as três famílias no laço que já existe

**Entrega:** Um comando no `run.sh` varre as três famílias e, quando a fase e a fila estrutural deixam, grava o ticket na mesma fila que o worker já consome. Fora do horário que o código já tem, não enfileira. Venda fora de ação americana não enfileira.
**Como conferir:** Teste com barras e relógio injetados: fase sombra não grava arquivo na fila; fase paper e fila ligada grava ticket assinado com a chave certa; `orders_sent` do resultado é 0; venda em B3 ou cripto não gera arquivo.
**Por quê:** A fase sozinha não cria ordem. O worker só vê o que estiver na fila, e você pediu para respeitar os portões que já existem.

**Detalhe técnico**

depends_on: [N100.6]
files:
  - src/native_strategy_scan.py
  - src/day_radar.py
  - scripts/run.sh
  - scripts/v4_ops_main.sh
  - tests/test_native_strategy_scan.py

Onde corre, sem flag nova:

- Cálculo no supervisor do radar do dia (`scripts/v4_ops_main.sh`, `_day_radar_supervisor`, intervalo já existente, default 900s), logo depois do `day-radar`. Se `DAY_RADAR_AUTOSTART` estiver false, este cálculo também não sobe. A prontidão mostra isso.
- Enfileirar no supervisor do worker (`_tv_worker_supervisor`), ao lado de `timesfm-enqueue`, no intervalo que já existe (default 30s). O `tv-worker --once` que já roda em seguida aplica Gate A, Gate B e o corredor.

Dado, sem segundo cliente:

- Momentum: `day_radar.run` já busca Yahoo 5m por `fetch_live` / `bars_from_yahoo` e descarta barra incompleta e fora do pregão (`_quotes_due`: dia de semana, Nova York, 9:50–16:00). Guardar no candidato as barras fechadas que essa busca já obteve (hoje `assess` só guarda a contagem). O scan de momentum lê essas barras. Se `quotes_due` for falso, barras vazias e o scan registra `DATA_UNAVAILABLE`, `orders_sent: 0`.
- Tá Barato: barras de `timesfm_series.bars_for` (já cobre EUA, B3 e cripto). Teste injeta a função.
- Reversão média: série diária pelo `yahoo_get` / `chart_path` / `daily_closes` do scanner carregado em `original.py`. Teste injeta a série. Só `US_EQUITY`.

Portões, nesta ordem, antes de `enqueue_pending` (reusar `c2_demo_ingest.enqueue_pending` e a assinatura de `signal_copy.sign`, como `_build_ticket_body`):

1. `gate_b_strategy_reject`. Fase pesquisa ou sombra → não grava fila, motivo `STRATEGY_PHASE_BLOCKED`. As funções rodam mesmo assim (varredura contínua).
2. `structure_queue_enabled` false → não grava fila, motivo `STRUCTURE_QUEUE_DISABLED`. Vale para as três, inclusive momentum, cujo stop não lê M/K da operação. Não consultar `signal_source_on` (isso é o TimesFM).
3. Segredo de cópia curto → `SIGNAL_COPY_SECRET_MISSING`, sem gravar.
4. Venda com mercado diferente de `US_EQUITY` → não grava. O corredor já devolve `INVALID_TICKET` nesse bracket (`signal_paper_runner.risk_check` no ramo que exige stop abaixo da entrada; `demo_market_risk_check` igual para B3). Reusar essa consequência, sem código novo de motivo.
5. Quantidade: `size_with_upstream` na compra e `short_size.size_short_trade` na venda. Sem quantidade, não grava.
6. Horário de sessão na hora de enfileirar: `gate_b_session.within_signal_session`. Fora dela, não grava. Não criar outro relógio. Cripto continua 24h nessa função; a venda de cripto já morreu no passo 4.

`strategy_key` explícito no corpo. Não passar por `ticket_strategy_key` (ele devolveria `signal_copy`). Dedupe no estilo `persist_dedupe_ids`, uma id por símbolo, sessão, lado e barra. Comando novo em `scripts/run.sh`, por exemplo `native-strategies`, apontando para `src/native_strategy_scan.py`. Supervisor chama esse comando. `|| true` como os vizinhos, para um erro não derrubar o processo. `LIVE_TRADING_ENABLED` true continua recusando a subida em `scripts/run.sh`.

Resultado do comando: `orders_sent: 0` sempre neste módulo. Quem envia é o worker, atrás das chaves PAPER já existentes.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: src/day_radar.py
      reuse_as: extend
      convergence_check: rg "bars_from_yahoo" src/native_strategy_scan.py src/day_radar.py
    - component: src/c2_demo_ingest.py
      reuse_as: call
      convergence_check: rg "enqueue_pending" src/native_strategy_scan.py
    - component: src/strategy_catalog.py
      reuse_as: call
      convergence_check: rg "gate_b_strategy_reject" src/native_strategy_scan.py
    - component: scripts/v4_ops_main.sh
      reuse_as: extend
      convergence_check: rg "native-strategies" scripts/v4_ops_main.sh scripts/run.sh
Testes:
  - tests.test_native_strategy_scan.NativeStrategyScanTests.test_shadow_phase_does_not_write_queue
  - tests.test_native_strategy_scan.NativeStrategyScanTests.test_paper_phase_enqueues_signed_ticket_orders_sent_zero
  - tests.test_native_strategy_scan.NativeStrategyScanTests.test_structure_queue_off_skips
  - tests.test_native_strategy_scan.NativeStrategyScanTests.test_short_b3_and_crypto_not_enqueued
  - tests.test_native_strategy_scan.NativeStrategyScanTests.test_outside_existing_session_skips
  - tests.test_native_strategy_scan.NativeStrategyScanTests.test_fetch_is_injected
Sem rede: o teste não chama `fetch_live` nem `yahoo_get` real. Sem relógio de parede: `now` fixo.

**Aceite:** a fila recebe ticket com a chave da família; fase e fila estrutural seguram; venda B3/cripto não entra; `orders_sent` do scan é 0.

### Task N100.8 — Provar compra e venda sem lacuna

**Entrega:** O teste de simetria cobre os três produtores nos dois lados, e a lista de lacunas continua vazia. O limite de mercado fica afirmado, não escondido.
**Como conferir:** A bateria de simetria passa, incluindo os casos novos, e o dicionário de lacunas no arquivo continua vazio.
**Por quê:** Você exigiu compra e venda em toda estratégia que este pacote liga, dentro do limite que a corretora já impõe.

**Detalhe técnico**

depends_on: [N100.7]
files:
  - tests/test_n99_long_short_symmetry.py

Acrescentar em `ALL_SIGNAL_PATHS`: `momentum_lab`, `ta_barato_screen`, `mean_reversion_daily`. `KNOWN_SYMMETRY_GAPS` permanece `{}`. Cada caminho novo tem teste de compra e de venda com `_assert_bracket`. Estender `KNOWN_MARKET_LIMITS` (não o dicionário de lacunas) com a frase de que venda desses produtores só enfileira em `US_EQUITY`. Assertir `INVALID_TICKET` no `risk_check` ou `demo_market_risk_check` para venda B3 e cripto. Não afirmar fill. `orders_sent` 0.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: tests/test_n99_long_short_symmetry.py
      reuse_as: extend
      convergence_check: rg "KNOWN_SYMMETRY_GAPS: dict\\[str, str\\] = \\{\\}" tests/test_n99_long_short_symmetry.py
    - component: src/lab.py
      reuse_as: call
      convergence_check: rg "momentum_lab" tests/test_n99_long_short_symmetry.py
Testes:
  - tests.test_n99_long_short_symmetry.N994SymmetryPathTests.test_gap_registry_matches_declared_paths
  - tests.test_n99_long_short_symmetry.N994SymmetryPathTests.test_momentum_lab_buy_and_sell
  - tests.test_n99_long_short_symmetry.N994SymmetryPathTests.test_ta_barato_screen_buy_and_sell
  - tests.test_n99_long_short_symmetry.N994SymmetryPathTests.test_mean_reversion_daily_buy_and_sell
  - tests.test_n99_long_short_symmetry.N994SymmetryPathTests.test_short_outside_us_equity_is_invalid_ticket
Nomes finais podem ganhar o prefixo da classe existente; os três caminhos têm de aparecer em `ALL_SIGNAL_PATHS` e ter corpo de teste que não dá `skipTest`. Sem rede.

**Aceite:** `KNOWN_SYMMETRY_GAPS` vazio; os três caminhos exercitados; venda fora de `US_EQUITY` recusada pelo corredor já existente.

### Task N100.2 — Mostrar a prontidão da conta demo

**Entrega:** Na página Estratégias, uma seção só de leitura lista cada interruptor, o limite de venda por mercado e, se a auditoria paper já tiver sido gravada, se a conta permite venda. Segredo não aparece.
**Como conferir:** Abrir Estratégias e ler o estado. Confirmar que uma chave plantada no teste não sai no HTML. Confirmar a frase de venda só em ação americana e de B3/cripto só compra.
**Por quê:** Você quer ver a plataforma inteira sem comando, inclusive o que a conta demo deixa vender.

**Detalhe técnico**

depends_on: [N100.1, N100.6, N100.7]
files:
  - src/panel_ops_html.py
  - src/panel_ops_data.py
  - src/paper_audit.py
  - tests/test_panel_paper_readiness.py

Função pura `paper_readiness(env, catalog, settings, audit)` em `panel_ops_data.py`. Não chamar `v4_readiness.readiness` (ela fixa bloqueios e `autonomous_multimarket_ready: False`). Não chamar a Alpaca ao renderizar a página.

`paper_audit.audit` já recebe o dict da conta. Acrescentar `account_shorting_enabled` com `account.get('shorting_enabled') is True`. Sem HTTP novo. A página lê o JSON que `paper_audit.main` já grava (`--output`, default `paper-audit.json`) se o arquivo existir. Ausente: texto “auditoria paper ainda não gravada; a venda americana continua sujeita à permissão da conta na hora do envio”. Não colocar `paper-audit` num supervisor novo.

Limite de mercado, sempre visível, lido do código e não de uma frase solta:

- `US_EQUITY`: venda passa no corredor só com `shorting_enabled` (`paper_gateway.account_gate`, `signal_paper_runner.risk_check`).
- `B3_EQUITY` e `CRYPTO`: só compra. Venda cai em `INVALID_TICKET` no bracket que exige stop abaixo da entrada.
- Reversão média: varredura diária só em `US_EQUITY`, porque o descarte do dia aberto é `daily_closes`.

Interruptores (ligado, desligado, presente ou ausente; nunca o valor de chave, segredo, URL ou caminho de conta):

| Interruptor | Onde |
|-------------|------|
| `LIVE_TRADING_ENABLED` tem de estar false | `scripts/run.sh:4`, `src/paper_audit.py:24` |
| `PAPER_EXECUTION_ENABLED` | `src/signal_paper_runner.py:281`, `src/paper_gateway.py:217`, `src/paper_gateway_queue.py:18` |
| `PAPER_SIGNAL_AUTO_ENABLED` | `src/signal_paper_runner.py:279`, `src/paper_gateway_queue.py:17` |
| `PAPER_SIGNAL_ACCOUNT_ACK` | `src/paper_gateway_queue.py:19` — mostrar sim/não, sem repetir a frase |
| `PAPER_DAILY_RISK_CONFIRMED` | `src/signal_paper_runner.py:157` |
| `PAPER_RECONCILE_LEDGER_APPLY` | `src/v4_alpaca_reconcile.py:61` |
| `PAPER_SHORT_ENABLED` | `src/paper_audit.py:111` |
| Host paper e `ALPACA_PAPER_TRADE` | `src/paper_audit.py:26-28` — “host paper” ou “host diferente” |
| Credencial presente | `src/paper_audit.py:30` — só presente/ausente |
| `TV_WORKER_AUTOSTART` | `scripts/v4_ops_main.sh:122` |
| `DAY_RADAR_AUTOSTART` | `scripts/v4_ops_main.sh:118` — também liga a varredura nova |
| `TIMESFM_ENABLED` | `scripts/v4_ops_main.sh:107` |
| `structure_queue_enabled` | `src/operation_params.py:30` |
| `signal_source_on` | `src/timesfm_scan.py:24` — rotular como fonte TimesFM, não como liga/desliga das três famílias |
| `demo_operation_on`, `kill_switch_on` | `src/risk_control_flags.py:16-17` |
| Fase de cada `strategy_key` | catálogo |
| Tetos | `src/risk_control_flags.py:8-18` |

Sem controle que escreva ambiente.

**executor_prompt**:
### Quality Brief (Sprint N100)
O bloco da sprint.
Reuse targets:
  reuse_targets:
    - component: src/paper_audit.py
      reuse_as: extend
      convergence_check: rg "account_shorting_enabled" src/paper_audit.py src/panel_ops_data.py
    - component: src/paper_gateway_queue.py
      reuse_as: call
      convergence_check: rg "broker_auto_allowed" src/panel_ops_data.py
    - component: src/strategy_catalog.py
      reuse_as: call
      convergence_check: rg "NEVER_PAPER_KEYS|upstream_formula_blocked" src/panel_ops_data.py
Testes:
  - tests.test_panel_paper_readiness.PaperReadinessTests.test_secret_absent_from_html
  - tests.test_panel_paper_readiness.PaperReadinessTests.test_market_short_limit_visible
  - tests.test_panel_paper_readiness.PaperReadinessTests.test_shorting_from_audit_file_or_explicit_absence
  - tests.test_panel_paper_readiness.PaperReadinessTests.test_live_flag_off_is_shown
  - tests.test_panel_paper_readiness.PaperReadinessTests.test_no_env_write_control
Sem rede. Sem abrir `.env`.

**Aceite:** a página mostra os interruptores e o limite de venda; segredo não vaza; a página não consulta a corretora.

### Task N100.9 — Escrever o dossiê e alinhar os textos

**Entrega:** O texto da reversão média, no formato da promoção do rompimento da abertura, mais os parágrafos de momentum e Tá Barato. Os requisitos e a regra do backend deixam de dizer que a reversão média nunca vai a paper.
**Como conferir:** Abrir o dossiê e achar a data 2026-12-15, a frase de que não há replay dessa família, o passo de mudar a fase no painel, e o rollback.
**Por quê:** Paper aqui é observação na conta demo, não prova de edge. O histórico negativo escrito no requisito é do rompimento da abertura, e o dossiê precisa separar isso.

**Detalhe técnico**

depends_on: [N100.6, N100.7]
files:
  - docs/MEAN-REVERSION-PAPER-DECISION.md
  - docs/STRATEGY-LEVELS.md
  - docs/NATIVE-ORDERS-BLOCKERS.md
  - docs/REQUIREMENTS.md
  - .cursor/rules/20-backend-python.mdc

Espelhar as seções de `docs/ORB-PAPER-DECISION.md`. Conteúdo obrigatório: autorização 2026-12-15; tag `oversold_bounce` e espelho RSI 70 via upstream; sem média R e sem profit factor desta chave (o número negativo do requisito é ORB 1R e 2R); semente `paper_limited` só em banco novo; produção muda pelo seletor; SQL só como rollback de emergência; `LIVE_TRADING_ENABLED` false; paper não é fill. Atualizar a matriz em `docs/STRATEGY-LEVELS.md` e a tabela de `docs/NATIVE-ORDERS-BLOCKERS.md`. Feature 1 e Feature 4 em `docs/REQUIREMENTS.md` e a frase de `NEVER_PAPER` em `.cursor/rules/20-backend-python.mdc` acompanham o catálogo novo.

reuse_targets:
  - component: docs/ORB-PAPER-DECISION.md
    reuse_as: copy_pattern
    convergence_check: rg "2026-12-15|paper limitado|não verificado" docs/MEAN-REVERSION-PAPER-DECISION.md

**Aceite:** o dossiê não inventa desempenho; o passo do operador é o painel; a regra do backend não chama mais a reversão média de nunca-paper.

### Task N100.10 — Rodar a suíte sem rede

**Entrega:** A bateria inteira passa na frente, com o vendor do pin.
**Como conferir:** O relatório cita o comando e o resultado. A base conhecida antes deste pacote é 1128 ok e 22 skipped; o total sobe com os testes novos, e skipped não vira falha.
**Por quê:** Um deploy só sobe com a suíte verde.

**Detalhe técnico**

depends_on: [N100.2, N100.8, N100.9]
files: []

Na raiz da frente:

`UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest discover -s tests`

Sem rede. Sem `.env`. Teste que só passa com valor da máquina do operador é `HARNESS_BUG`.

**Aceite:** exit 0.

### Task N100.11 — Preparar o único pedido de revisão

**Entrega:** Um pedido de revisão da frente para a `main`, com as três famílias, o seletor, a prontidão e a conta real desligada.
**Como conferir:** O pedido é um só, cita N100, e menciona D-TB-FLAGS na recomendação se você não tiver mudado essa escolha.
**Por quê:** Você pediu um deploy.

**Detalhe técnico**

depends_on: [N100.10]
files: []

Quem abre é o condutor, depois da suíte. Este rascunho não faz commit. Título em Conventional Commits, em inglês. Sem `.env`. Sem push na `main`. Sem definir `sprint_atual` aqui.

**Aceite:** um PR, um merge, um deploy `trading-lab`.

## Corte

**Entra:** seletor; três produtores; catálogo; laço na supervisão já existente; simetria; prontidão; dossiê; suíte; um PR.

**Não entra:** flag de ambiente nova; escrita de ambiente pelo painel; `UPDATE` do seed; edição do vendor; RSI reimplementado; horário novo; segundo serviço; conta real; afirmar fill; ligar `signal_source_on` por código; preencher M/K do momentum com o formulário de operação, ou o contrário.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `AGENTS.md` | GIT FIRST — mandatory pre-development gate |
| `docs/REQUIREMENTS.md` | Feature 1 (`mean_reversion`, `orb`); Feature 4 Momentum, Tá Barato, ORB e mean reversion |
| `docs/STRATEGY-LEVELS.md` | Linhas de `momentum`, `ta_barato`, `mean_reversion`, `orb` |
| `docs/ORB-PAPER-DECISION.md` | Título e “O que mudou no código (N99.14)” |
| `docs/NATIVE-ORDERS-BLOCKERS.md` | “Paper blockers” |
| `docs/FINDINGS.md` | F-035 |
| `.cursor/rules/20-backend-python.mdc` | “Mean reversion stays in research or shadow” |
| `src/strategy_catalog.py` | `DEFAULT_PHASE_BY_KEY`, `NEVER_PAPER_KEYS`, `UPSTREAM_FORMULA_BLOCKED_KEYS`, `ensure_strategy_defaults` |
| `src/lab.py` | `signal` ramo `momentum`, `momentum_structural_stop` |
| `src/market_opportunities.py` | `DROP_RADAR`, `inspect` |
| `src/structural_levels.py` | `structure_levels_zigzag` ramo buy e sell |
| `src/timesfm_scan.py` | `compose_structural_levels`, `ticket_strategy_key`, `enqueue_once` |
| `src/original.py` | `SCRIPTS` |
| `src/day_radar.py` | `bars_from_yahoo`, `_quotes_due`, `run` |
| `src/timesfm_series.py` | `bars_for` |
| `src/gate_b_session.py` | `within_regular_session`, `within_b3_session`, `within_market_session` |
| `src/signal_paper_runner.py` | `risk_check` venda `US_EQUITY`, ramo `INVALID_TICKET`, `demo_market_risk_check` |
| `src/paper_gateway.py` | `account_gate` venda, `PAPER_EXECUTION_ENABLED` |
| `src/paper_gateway_queue.py` | `broker_auto_allowed` |
| `src/paper_audit.py` | `validate_env`, `audit`, `main` |
| `src/operation_params.py` | `structure_queue_enabled`, `target_r` |
| `src/risk_control_flags.py` | `TIGHT_DEFAULTS` |
| `src/panel_ops_html.py` | `render_strategies_page`, `patchTriggers` |
| `src/v4_web_dashboard.py` | `validate_strategy_patch`, `dispatch_patch` |
| `scripts/run.sh` | Recusa de `LIVE_TRADING_ENABLED`; comando `day-radar` |
| `scripts/v4_ops_main.sh` | `_day_radar_supervisor`, `_tv_worker_supervisor` |
| `tests/test_n98_6_level_contract.py` | `CONTRACT`, `LEVELS_SOURCES_ALLOWED` |
| `tests/test_n99_long_short_symmetry.py` | `KNOWN_SYMMETRY_GAPS`, `KNOWN_MARKET_LIMITS`, `ALL_SIGNAL_PATHS` |

O scanner upstream não está nesta frente. O trecho lido no pin é `trader-scanner/scan.py`: `rsi`, `daily_closes`, `find_setups` (`oversold_bounce`). Não há path relativo dentro do repo para citar esse arquivo.

### Contratos afetados

- `PATCH /api/strategies/<strategy_key>` — a página passa a chamá-lo. Depois da N100.6, `mean_reversion` em fase paper deixa de responder `STRATEGY_PAPER_FORBIDDEN`.
- `strategy_states` — sem coluna nova. Seed insert-if-missing. Semente nova das três chaves: `paper_limited`.
- `trigger_changes` — reuso na troca de fase.
- `levels_source` — entra `lab_momentum`. Tá Barato e reversão média usam `structure_1h`, já permitido.
- Ticket na fila do worker — mesmo formato de corpo e assinatura, com `strategy_key` `momentum`, `ta_barato` ou `mean_reversion`.
- `UPSTREAM_FORMULA_BLOCKED_KEYS` e `NEVER_PAPER_KEYS` — conjuntos vazios, funções mantidas.
- `SCRIPTS['scanner']` — passa a exigir `rsi` e `find_setups`.
- Ambiente `PAPER_*` e `LIVE_TRADING_ENABLED` — sem chave nova e sem escrita pelo painel.
- Serviços `trading-lab` e `trading-lab-webhook` — sem serviço novo.

### Assumido

- Você afirmou que `PAPER_EXECUTION_ENABLED` já está true no EasyPanel. Este planejamento não leu o painel nem arquivo de ambiente. A prontidão mostra o valor depois do deploy.
- A fase no Postgres de produção não foi lida. O seed não dá `UPDATE`. Linha antiga permanece até o seletor.
- A auditoria paper pode não existir em disco. A página diz isso em vez de consultar a corretora.
- D-TB-FLAGS está especificado na N100.4 pela recomendação abaixo. Não é um “se” espalhado no código: a task tem um conjunto só.
- Um implementador por vez quando a onda mexe no mesmo arquivo. Ondas com arquivos disjuntos podem seguir juntas.

### Decisões do operador

Travadas em 2026-12-15.

| ID | Decisão travada |
|----|-----------------|
| D-MOM | Promover. Compra: fechamento acima do máximo dos cinco anteriores e volume acima de 1,5 vez a média. Stop: fundo ZigZag abaixo da entrada menos K×ATR, M=2, K=1. Alvo: entrada + 1,5×risco. Venda: espelho com os mesmos números, topo ZigZag, alvo entrada − 1,5×risco. Sai de `UPSTREAM_FORMULA_BLOCKED_KEYS`. |
| D-TB | Promover a regra da tela. Compra: queda ≥ `DROP_RADAR` e repique já codificado. Venda: alta ≥ `DROP_RADAR` a partir do vale e rejeição espelhada. Stop e alvo: `compose_structural_levels`. Sai de `UPSTREAM_FORMULA_BLOCKED_KEYS`. |
| D-MR | Entrada `oversold_bounce` pelo scanner upstream, carregado em `original.py`. Venda: RSI upstream da véspera > 70 e fechamento para baixo. Sai de `NEVER_PAPER_KEYS`. Sem replay; paper é observação. |
| Liga/desliga | A fase no painel. Produtores varrem sempre; o Gate B e a fila estrutural decidem se o ticket entra. Sem flag nova. |
| Semente | `paper_limited` nas três, só em instalação nova. |
| D-TB-FLAGS | Recomendação aceita em 2026-12-15: bloqueiam `QUALITY_UNVERIFIED`, `VOLATILITY_UNAVAILABLE`, `REVERSAL_UNCONFIRMED` e `DROP_BELOW_RADAR_THRESHOLD`; `CATALYST_NOT_REVIEWED` não bloqueia. |
| Mercado | Venda só `US_EQUITY`, sujeita a `shorting_enabled`. B3 e cripto só compra. |

#### D-TB-FLAGS — única decisão ainda aberta

O disparo em si não é decisão: `DROP_BELOW_RADAR_THRESHOLD` e `REVERSAL_UNCONFIRMED` bloqueiam o ticket, porque a regra travada exige a queda/alta e o repique/rejeição.

O que o código marca além disso, e a regra travada não cita:

| Flag | Recomendação |
|------|----------------|
| `QUALITY_UNVERIFIED` | Bloqueia o ticket. Barra sem qualidade verificada não vira ordem. |
| `VOLATILITY_UNAVAILABLE` | Bloqueia o ticket. Volatilidade zero já é defeito na tela. |
| `CATALYST_NOT_REVIEWED` | Não bloqueia o ticket. Não há revisão de catalisador no laço, e a regra travada não pede catalisador. A flag continua no registro de sombra. |

A N100.4 implementa essa recomendação. Se você disser o contrário antes do EXECUTE, o conjunto de flags muda só nessa task.

### Não verificado

- Valores reais no EasyPanel, inclusive `PAPER_EXECUTION_ENABLED`.
- Linhas de `strategy_states` em produção.
- Se a auditoria paper já existe em disco e se `shorting_enabled` da conta demo é true.
- Se o comando de fase do `orb` da N99 já foi aplicado.
- Suíte unittest nesta sessão (base citada 1128 ok e 22 skipped; não reexecutada aqui).
- Painel no ar.
- A pasta `vendor/` desta frente não existe. O SHA veio do checkout do pin e do `git ls-remote`, que coincidiram. A leitura do scanner conferiu `rsi`, `daily_closes` e `find_setups`; o resto dos 11 módulos não foi relido linha a linha.
- `timesfm_series.bars_for` foi localizado como fetcher horário multi-mercado; o teste de Tá Barato injeta barras e não prova o HTTP.
- Quality Brief redigido pelo planejador. `auditor_subagent_id` permanece `plan-only`.
- `docs/ROADMAP.md` e `.cursorsession` não foram editados. O bloco legível está neste brief para o pai copiar depois da revisão.
