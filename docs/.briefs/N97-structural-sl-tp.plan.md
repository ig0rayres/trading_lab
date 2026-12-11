---
planner_subagent_id: plan-only
auditor_subagent_id: plan-verifier
audited_at: 2026-12-09
findings_status: resolved
findings_count: 0
severity_summary:
  CRITICAL: 0
  HIGH: 0
  MEDIUM: 0
  LOW: 0
audit_evidence_path: null
sprint_id: N97
planner: planejador-melhorias
status: ready
plan_only: true
titulo_humano: O stop da previsão passa a ser um preço no gráfico
review: senior+qa
bom_ref: BOM-1, BOM-2, BOM-3, BOM-4
sprint_atual_unchanged: true
open_decision:
  - período da busca de 1h continua 1mo; alongar a janela só depois da cobertura do replay
  - teto de ttl do sinal externo continua 60 segundos; subir só depois da medida de idade contra a busca de 10 segundos
operator_locked:
  - structure_pivot_bars = 24 quando a chave está salva; vazio não vira 24 no código
  - folga = K vezes o ATR de 14 barras do upstream; K vazio não gera ticket
  - abertura = or-mid; venda espelhada em short_size
  - campo Stop (%) some da tela; a chave permanece e a previsão não a lê
  - sinal externo sem stop usa a estrutura de 1h; com stop conserva o preço dele
  - stop dentro da faixa q10/q90 é recusado
  - fila estrutural só com o interruptor structure_queue_enabled, padrão desligado
---

# Sprint N97 — Stop e alvo no preço do gráfico, não em percentual

> Rascunho `/pmo plan` 2026-12-09 · frente `front/sinais-raw-path` · `plan_only: true`
> Não altera `docs/ROADMAP.md`, `.cursorsession`, código, nem hooks. EXECUTE espera o pai após revisão.
> ID: **N97**. Tamanho: **média**. Um pull request. Um deploy só do serviço `trading-lab`.
> `LIVE_TRADING_ENABLED` permanece false. Não nasce serviço EasyPanel. Não há pacote paralelo.
> Main citada pelo operador: **`5e46098`** (depois do PR #121). Este turno **não rodou git** nem GitHub.
> O pai incorpora `origin/main` na frente antes do primeiro commit de código, se a frente estiver atrás.
> Pino do vendor em `docs/VENDOR-PIN.md`: **`3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`**. Não subir.
> O checkout lido deste pino está em `/home/igor/cursor/trading-lab/vendor/day-trader-skill` (fora desta frente; a frente não traz `vendor/`).
> `auditor_subagent_id: plan-only` — o pai dispara a revisão; este rascunho não fabrica PASS.
> Suíte: `.cursorsession` desta frente não declara `suite_anchor`. Sem aviso de contrato cross-repo.
> WARN BOM: as tarefas citam BOM-1 a BOM-4 no `executor_prompt`.

## Classificação

Categoria **N**. Subtipo **feature-sem-dominio**: função nova de preço estrutural em cima da série que já existe, sem tabela, sem tela nova e sem serviço novo. O painel já tem as colunas de stop e alvo. Passo 2 (fases de domínio) pulado. ISSUES não gravado — o pedido foi este arquivo.

```yaml
category: N
subtype: feature-sem-dominio
confidence: alta
plan_only: true
sprint_atual_unchanged: true
sprint_size: medium
github_main_prefix_from_operator: 5e46098
git_verified_this_turn: false
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
vendor_checkout_read: /home/igor/cursor/trading-lab/vendor/day-trader-skill
must_merge_origin_main_before_code: true
live_trading: false
one_pr: true
one_deploy: trading-lab only
```

> Status: planejada
> titulo_humano: O stop da previsão passa a ser um preço no gráfico

### Em uma frase

O stop e o alvo da previsão passam a ser preços de um fundo ou de um topo da série de 1 hora, e a linha sem ordem passa a dizer o motivo.

### O que muda para você

- A previsão deixa de calcular o stop como um percentual da entrada. O campo some da tela. Sem fundo, sem topo ou sem a folga que você ainda vai salvar, não sai ordem e a linha explica o porquê.
- Com 24 barras de cada lado já salvas na operação, a tabela mostra o stop além do último fundo ou topo, afastado pela folga em ATR. O alvo fica no próximo extremo ou no Alvo (R) que você já salvou.
- A abertura do dia usa o meio da faixa. A venda usa o espelho que a ponta vendida já tem.
- Sinal de fora que já traz stop conserva esse preço. Sinal sem stop passa pelo mesmo fundo de 1 hora. Sem estrutura válida, o sinal é recusado.
- A tabela pode mostrar stop e alvo. O botão e a fila ficam desligados até você ligar o interruptor, que nasce desligado.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Série de máxima e mínima guardada junto da previsão | Uma previsão de teste, com barras fixas, traz máxima e mínima; a busca de verdade não é chamada no teste |
| 2 | Stop percentual fora da previsão e fora da tela | O formulário da operação não mostra mais Stop (%). A linha da previsão não usa esse percentual |
| 3 | Motivo em toda linha sem ordem | Linha sem parâmetros, sem folga, sem fundo, dentro da faixa do modelo, com relação baixa, com risco largo ou com a fila desligada mostra a frase e o botão desligado |
| 4 | Preço estrutural entregue ao cálculo que já existe | No teste, o stop afastado do fundo pela folga em ATR produz o mesmo plano do código de origem para esse preço, inclusive a recusa de stop curto demais |
| 5 | Abertura no meio da faixa | Um ativo com rompimento no relatório do dia mostra o stop no meio da faixa de abertura. A fila continua desligada |
| 6 | Sinal externo filtrado pela nossa estrutura | Sinal sem stop entra na fila já assinado e sem busca de cotação. O worker confere essa assinatura e a idade original antes de completar o preço, ou recusa com o motivo da estrutura |
| 7 | Cobertura do replay | O relatório de teste diz a parcela das sugestões que ficaram com stop e alvo válidos usando 24 barras de cada lado, e não envia ordem |

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Skill/Command | Depende de |
|--------|---------|--------|---------------|------------|
| [ ] | P | N97.0 Confirmar a main e registrar o reuso | `/git` | — |
| [ ] | M | N97.1 Guardar máxima e mínima e calcular o swing com parâmetros explícitos | `/dev` | N97.0 |
| [ ] | M | N97.2 Tirar o percentual da previsão e mostrar o motivo | `/dev` | N97.1 |
| [ ] | M | N97.3 Entregar o preço estrutural ao cálculo existente | `/dev` | N97.2 |
| [ ] | M | N97.4 Ligar a abertura ao meio da faixa | `/dev` | N97.3 |
| [ ] | M | N97.5 Filtrar o sinal externo pela estrutura de 1 hora | `/dev` | N97.3 |
| [ ] | M | N97.6 Medir a cobertura em barras fixas sem ordem | `/qa testes` | N97.1 |

**Ondas:** `N97.0`, depois `N97.1` (única tarefa que edita `src/structural_levels.py`). Depois `N97.2` e `N97.6` juntas (painel e testes de cobertura; arquivos disjuntos). Depois `N97.3`. Depois `N97.4` e `N97.5` juntas: a abertura fica na fila da previsão; o webhook, o worker, o C2 e a liberação adiada ficam nos outros arquivos. Um único pull request no fim.

---

## Decisões do operador

Travadas em 2026-12-09. O código não inventa pivô, K nem período. O teste pode gravar 24 ou um K na fixture. Isso não é default de produção.

As chaves novas ficam em `operation_settings.json`, lidas por `operation_params.py`. Esse arquivo já guarda stop, alvo, relação e risco de todas as fontes. `timesfm_settings.json` continua só com os critérios da varredura. Não criar um terceiro arquivo.

### 1. Barras de cada lado — FECHADA: 24

Chave `structure_pivot_bars`. O valor que você travou é **24** barras de 1 hora de cada lado. `DEFAULT_SETTINGS` dessa chave é `None`. O cálculo faz `None` → motivo **`parâmetros de estrutura não definidos`**. Proibido `or 24` e proibido `value="24"` no HTML. O 24 entra no JSON quando você salva. O teste que prova o pivô grava 24 na fixture.

Com `period` `1mo` a série tem cerca de 147 barras de 1 hora. Um pivô de 24 de cada lado só confirma com 49 barras, e o mais recente fica pelo menos 24 barras atrás — cerca de **3,7 sessões**. Poucos pivôs cabem nessa janela. A N97.6 informa a **cobertura**: percentual das sugestões da fixture que receberam stop e alvo estruturais válidos. O feed já aceita `3mo` em `RANGES`. Trocar `1mo` por `3mo` continua decisão sua depois da cobertura. Esta sprint não troca o período.

### 2. Folga — FECHADA: K vezes o ATR de 14 barras

Chave `structure_atr_k`. Nasce vazia (`None`). Vazio → não há ticket, motivo **`folga ATR (K) não definida`**. Você grava o K depois de ler a cobertura. O código não escolhe K.

O stop **não** é `atr:K` do upstream. Esse modo afasta o stop da **entrada**. Aqui a folga afasta o stop do **fundo ou do topo**: compra `fundo − K × ATR`, venda `topo + K × ATR`. O preço pronto segue para `compute` como `price:X`.

`atr_of` existe em `trader-exit/exit.py` (`ATR_BARS = 14`, barras com chaves `h`, `l`, `c`). `src/original.py` carrega o módulo inteiro, mas o contrato só exige `compute`, `parse_stop` e `parse_target`. Lacuna: `atr_of` não está no contrato. Adaptação justificada: incluir `atr_of` nessa tupla, mapear `high`/`low`/`close` para `h`/`l`/`c` e chamar `orig.exit.atr_of`. Não reescrever a amplitude. Não chamar `yahoo_get` nem `load_chart` desse módulo. O 14 é `ATR_BARS` lido do módulo, não um literal novo em `src/`.

### 3. Abertura — FECHADA: or-mid

Stop `or-mid`, que já é o default do upstream e de `history.py`. Alvo = Alvo (R) já salvo. **Entrada do ticket = `confirmation_close` do relatório do dia**, não o último fechamento de 1 hora: o meio da faixa foi medido nesse rompimento. Venda: o mesmo preço do meio passa por `short_size` (stop acima da entrada). Não implementar `or-low`.

Validade: só o que o relatório já traz. Sessão diferente de hoje, ou bloqueio `OUTSIDE_ORB_WINDOW` / `NOT_A_WEEKDAY`, e a linha não usa a abertura. Não nasce um limite novo em minutos. Se no futuro couber uma idade em minutos, isso é decisão sua; esta sprint não escolhe o número.

### 4. Campo Stop (%) — FECHADA: some da tela

O input sai do formulário da operação. A chave `stop_pct` permanece em `operation_settings.json`. Um salvar que não envia a chave **não apaga** o valor já gravado. A previsão, o botão e a fila não leem essa chave. O texto «preencha Stop (%)» deixa de ser motivo da linha.

### 5. Sinal externo — FECHADA

Com stop no sinal: conservar stop e, se veio alvo, conservar o alvo. Continuam a relação mínima, o teto de risco e o Gate B. Marca `levels_source` `signal`.

Sem stop: a estrutura de 1 hora calcula stop e alvo. Sem estrutura, sem pivô ou sem K: **recusar**, com o motivo da estrutura, não com `INVALID_PRICE_OR_QTY`. Marca `structure_1h`.

O webhook **não busca cotação**. Ele valida, marca `needs_levels` quando falta stop ou alvo, assina esse corpo incompleto com o segredo da plataforma (todos os campos menos `provider_signature`) e só então enfileira. O worker **primeiro** confere essa assinatura: ausente ou inválida vira `AUTH_FAILED`, e arquivo sem assinatura não ganha uma. Só depois ele mede a idade pelo `sent_at_utc` original, completa os níveis e assina de novo, **sem** renovar o carimbo e **sem** trocar `signal_id`. O hash do `signal_id` que o webhook já faz antes da fila permanece, para o digest e o nome do arquivo não mudarem. O C2 já traz stop e não traz alvo: o laço completa o alvo e marca `structure_target`. Falha fechada. Sem percentual.

Se o snapshot da previsão tiver faixa q10/q90 para o símbolo, o stop estrutural desse sinal também é recusado quando cai dentro da faixa. Sem faixa no snapshot, não inventar faixa.

### 6. Stop dentro da faixa do modelo — FECHADA: recusar

Stop estrutural dentro do intervalo de `stop_ref` (mínimo do q10) até `q90_max`, inclusive, é recusado. Motivo próprio: **`stop dentro da faixa do modelo`**. Não se aplica ao sinal externo que conservou o stop dele.

### 7. Fila — FECHADA: interruptor desligado

Chave `structure_queue_enabled`, booleano, default **false** (ausente também é false). É interruptor, não limiar de estratégia. Checkbox no formulário da operação, desmarcado.

Com o interruptor desligado, a tabela **mostra** stop e alvo quando existirem. O botão e a fila automática não gravam ticket `structure_1h` nem `orb_upstream`. Motivo **`fila estrutural ainda não liberada`**. Com o interruptor ligado, a fila paper que já existe pode gravar. Continua sem dinheiro real. O replay não liga o interruptor e não escreve K.

### O que continua fechado desde o rascunho

- Sem estrutura válida não há ordem e não há volta ao percentual na previsão. Extremo do lado errado da entrada é ausência de estrutura.
- Entrada da previsão = último fechamento. Alvo = swing mais perto além da entrada; se não houver, o Alvo (R) já salvo, via upstream.
- Risco = teto que já existe. Piso de stop curto = `MIN_RISK_PCT` lido do exit, sem literal `0.05` em `src/`. Compra via `compute`. Venda via centavos de `short_size`.
- `levels_source`: `structure_1h` (stop e alvo nossos), `structure_target` (stop do sinal, alvo nosso), `orb_upstream`, `signal`. Não usar `operation_defaults` nesse preenchimento. Sem `flat_by` no ticket assinado. Sem gráfico novo. Paper apenas.
- Na liberação adiada, ticket estrutural ou de abertura **guarda** stop e alvo. `market_defer.py` não refaz o preço com percentual nem descarta por `STOP_NOT_SET`. A checagem que já existe (`entry_still_valid`) decide se o preço fresco ainda combina. Sem limite novo em minutos.

### Aberta — período da série

A busca permanece `1h` / `1mo` (cerca de 147 barras). `RANGES` em `v4_equity_feed.py` já lista `3mo`. Usar `3mo` no lugar de `1mo` só depois da cobertura, se você mandar. Esta sprint não troca o argumento `period`.

### Aberta — teto de 60 segundos do sinal externo

O webhook só aceita `ttl_seconds` de 1 a 60. `signal_copy.validate` recusa idade maior que esse `ttl` e também recusa `ttl` acima de 60 (`EXPIRED_OR_FUTURE_SIGNAL`). O worker mede essa idade no `sent_at_utc` **original**, antes de buscar barras, e a reassinatura não renova o carimbo. Espera na fila mais a busca de 10 segundos pode não caber nesses 60. Esta sprint **não** sobe o teto. A N97.5 mede, com relógio fixo, a idade na entrada do worker e o tempo que resta contra o timeout de 10 segundos, e recusa antes da busca quando já venceu. Subir o teto só se você decidir depois dessa medida.

---

## Objetivo

Um pacote, um pull request, um deploy do `trading-lab`:

1. A série de 1 hora guarda máxima e mínima, não só o fechamento. O período continua `1mo`.
2. O pivô lê `structure_pivot_bars`. Salvo 24, calcula. Vazio, motivo de parâmetros ausentes. Sem `or 24`.
3. A folga é `K × atr_of` do upstream, além do swing. K vazio, motivo de folga não definida. O preço segue como `price:X`.
4. A previsão deixa de usar percentual. O campo some da tela e a chave antiga permanece. Toda linha sem ticket mostra o motivo, inclusive stop dentro da faixa do modelo.
5. A abertura usa `or-mid` e a faixa do relatório do dia. A venda passa por `short_size`.
6. O webhook não busca cotação. Ele assina o corpo incompleto (`needs_levels`) antes da fila. O worker confere essa assinatura e a idade original, completa os níveis com a função única da N97.3 e assina de novo sem mudar `signal_id` nem `sent_at_utc`. O laço do C2 completa só o alvo. A liberação adiada não volta ao percentual.
7. O replay em fixture informa a cobertura com 24 de cada lado. Não envia ordem e não grava K. Não edita o módulo da estrutura.

Fora de escopo: dinheiro real, host de corretora, gráfico, `or-low`, stop `atr:K` medido desde a entrada, literal 24 ou K como default em `src/`, trocar `period` de `1mo`, subir o pino, reimplementar `atr_of` ou `compute`, mínima de 20 dias, serviço novo, módulo fora de `src/`.

---

## Causas lidas no código

### Previsão e percentual

- `src/timesfm_series.py`: `closes_for` pede `interval='1h'` e `period='1mo'` e devolve só fechamentos. Não mudar esse retorno. O feed de ação traz `high`/`low`/`close`. O de cripto traz `high_brl`/`low_brl`/`close_brl`.
- `src/v4_equity_feed.py`: `RANGES` já é `5d`, `1mo`, `3mo`. Timeout 10 segundos.
- `src/tradingview_webhook.py`: `_levels_reject_reason` e `_sign_queued` chamam `fill_missing_prices` no fio HTTP. A linha 49 já faz o hash de `signal_id` antes da fila. A linha 78 monta o digest `provider|signal_id` original, que vira o nome do arquivo. O TradingView espera resposta em cerca de 3 segundos.
- `src/signal_copy.py`: `validate` exige HMAC de todos os campos menos `provider_signature`. Idade contra `sent_at_utc` e `ttl_seconds`, com teto 60. `DEFAULT_MAX_AGE` é 30. Chave fora de `ALLOWED` é `INVALID_SCHEMA`. `needs_levels` fica só no arquivo da fila e sai antes da assinatura final.
- `tests/test_n93_qa_findings_f027_f031.py` linha 163 espera `INVALID_PRICE_OR_QTY` vindo do webhook quando falta preço. A linha 88 espera `operation_defaults`.
- `src/tradingview_worker.py` `process_one` chama `validate` antes de qualquer complemento de preço. Sem stop, o motivo vira `INVALID_PRICE_OR_QTY`.
- `src/c2_demo_ingest.py` `map_c2_active_order_to_ticket`: exige `StopPrice` e não lê alvo. O ingest é um laço, não o fio do webhook.
- `src/market_defer.py` linhas 116–119 gravam `stop_pct` no adiado da família TimesFM. Linhas 436–454, na liberação, refazem stop e alvo com esse percentual ou descartam `STOP_NOT_SET`. A reemissão (`_reissue_body` + `sign`) já troca a assinatura depois de mudar o corpo.
- `src/operation_params.py`: `save_settings` só aceita as chaves de `DEFAULT_SETTINGS`. `sign_platform_ticket` grava `levels_source` `operation_defaults` quando preenche o alvo. O teste `tests/test_n93_qa_findings_f027_f031.py` linha 88 espera esse valor.
- `src/panel_ops_html.py`: o script `saveOperationSettings` lê `form.stop_pct.value` (por volta da linha 1343). `_timesfm_stop_empty_hint` (linhas 1263–1274) escreve «preencha Stop (%)».
- `src/timesfm_scan.py` por volta da linha 1076 grava `levels_source` `timesfm_manual`. `tests/test_n95_manual_execute.py` linha 117 espera esse valor.
- `src/original.py` linha 14: a tupla do exit é `compute`, `parse_stop`, `parse_target`. `atr_of` fica de fora.
- `src/timesfm_context.py`: `TIMESFM_HORIZON` default `8`. Não é parâmetro de stop. Não mudar.
- `src/timesfm_scan.py` `_forecast_row`: entrada = último fechamento; `stop_ref` = mínimo do q10; também grava `q90_max`, `point_end`, `band_pct`. Isso não é stop de ordem.
- `ticket_levels_for_side(fresh, stop_pct, side)` chama `parse_stop('pct:X')`. `market_defer._timesfm_levels_at_entry` (linhas 276–288) importa essa assinatura. A N97.3 **conserva** a assinatura. A N97.5 muda o chamador: ticket estrutural não passa por ela; registro legado só com `stop_pct` é descartado com o motivo de estrutura, sem percentual.
- `scan` chama `closes_for` uma vez por símbolo. A N97.3 troca esse caminho por **uma** chamada de `bars_for` e deriva os fechamentos de `c`. A N97.1 não edita `timesfm_scan.py`.
- Quem usa esse percentual: `candidates` / `_attach_ticket_geometry`, `_row_ticket_levels`, `enqueue_manual_ticket`, o painel (`_suggestion_ticket_fields`) e `score_timesfm_suggestion`.
- Sem percentual, o motivo hoje é `STOP_NOT_SET` («preencha Stop (%)»). Com sizing falho, `_suggestion_ticket_priced` devolve vazio e ignora o erro: o botão desliga sem frase.

### Upstream

- `src/original.py` carrega `parse_stop`, `parse_target`, `compute`. O módulo de exit também tem `atr_of` e `ATR_BARS = 14`, fora dessa tupla.
- No pino `3d0f4ef`, `trader-exit/exit.py`: stops `or-mid`, `or-low`, `price:X`, `pct:X`, `atr:K` (este último afasta da entrada, não do fundo); alvos `nR` ou `price:X`; recusa stop do lado errado, alvo do lado errado e risco abaixo de `MIN_RISK_PCT` (0,05% do preço). Só compra. Não há pivô. `atr_of` espera barras `h`/`l`/`c`.
- `src/history.py` já faz `parse_stop` + `compute` com `or_high` / `or_low` para replay de abertura. Default do argumento `--stop`: `or-mid`.
- `src/short_size.py` é o espelho da venda. Não chamar `compute` para venda.

### Abertura, sinal externo, relação

- `src/day_radar.py` `assess` grava `opening_range_high`, `opening_range_low` e `confirmation_close` em `research_setups` LONG e SHORT. Universo com teto 25. Não é ordem.
- `src/operation_params.py` `fill_missing_prices` preenche stop ausente com percentual. `sign_platform_ticket` marca `operation_defaults` quando preenche o alvo. Webhook e C2 passam por essa função. `fetch_public_candles` já usa timeout de 10 segundos.
- `src/signal_copy.py`: `levels_source` já é campo permitido. Chave extra quebra o schema.
- `src/timesfm_criteria.py` `_reward_risk_status` compara stop e alvo do sinal com `min_reward_risk` (default já escrito 2). Em `score_timesfm_suggestion`, se há `stop_pct`, os preços nascem do percentual e de um alvo 2R: a relação fica quase sempre no mínimo. Esse é o critério que o alvo estrutural torna real.
- `src/paper_gateway.py` já recusa relação abaixo do mínimo na ordem paper. Não duplicar a conta.
- `src/swing_radar.py` `technical`: suporte = mínima de 20 dias; risco hipotético = 2 ATR. Outro tempo gráfico e outros números. Não reusar como stop da previsão.
- O corpo automático `_build_ticket_body` hoje não grava `levels_source`. O manual grava `timesfm_manual`.

---

## Inventário de reuso

| Capacidade | Onde | Decisão |
|------------|------|---------|
| Barras OHLC de 1h | `closes_for` permanece lista de fechamentos. Função irmã no mesmo arquivo, `bars_for`, devolve `h`/`l`/`c` em float | Ação usa `high`/`low`/`close`. Cripto usa `high_brl`/`low_brl`/`close_brl`. Não mudar o retorno de `closes_for`. Testes de injeção que já existem continuam. |
| Módulo da estrutura | `src/structural_levels.py`, escrito só pela N97.1 | Swing, folga a partir de um ATR recebido, alvo e cobertura. Sem rede. As outras tarefas só chamam. |
| Plano de saída na compra | `orig.exit.parse_stop` / `parse_target` / `compute` | Reusar com `price:X` e, no fallback de alvo, `nR`. Não reimplementar. |
| Plano de saída na venda | `short_size` | Adaptar para receber preços prontos. Não copiar `compute`. |
| Piso 0,05% | `exit.MIN_RISK_PCT` no pino | Ler a constante. Não escrever `0.05` em `src/`. |
| ATR de 14 barras | `exit.atr_of` / `ATR_BARS` | Chamar a função. Incluir `atr_of` no contrato de `original.py`. Não reescrever a amplitude. Não usar o stop `atr:K`, que mede da entrada. |
| Abertura | `day_radar.assess` + o chamado que `history.py` já faz | `or-mid` e a faixa. Venda em `short_size`. Não reimplementar o rompimento. |
| Relação e teto | `reward_risk_ratio_cents`, `paper_gateway`, `trade_caps` | Reusar. A previsão ganha trava dura no botão; a ordem paper continua com a trava que já tem. |
| Série diária / 2 ATR | `swing_radar.technical` | Não reusar. |
| Percentual da operação | `effective_stop_pct`, `fill_missing_prices` | Previsão não lê. Webhook não chama o preenchimento. Worker e laço do C2 resolvem fora do fio HTTP. Liberação adiada não usa percentual. |
| Busca de 1h | `bars_for` / timeout 10 s já no feed | A varredura (`scan`, N97.3) chama `bars_for` uma vez por símbolo e tira os fechamentos de `c`. Worker e laço do C2 usam a mesma busca injetável. Não no webhook. Não criar outro timeout. |
| Composição do preço | `compose_structural_levels` em `src/timesfm_scan.py`, escrita pela N97.3 | Uma função: barras, pivô, K × `atr_of`, faixa, `compute` ou `short_size`. `MIN_RISK_PCT` e `min_rr` são parâmetros. Worker, C2 e liberação importam essa função. Não duplicar a conta. |
| `trader-entry/budget/risk/scanner` | `src/original.py` | Não subir o pino. A única edição de `original.py` é acrescentar `atr_of` na tupla do exit. |

---

### Task N97.0 — Confirmar a main e registrar o reuso

**Entrega:** A frente está em cima da main que você citou, o pino do vendor está registrado, e o inventário acima foi conferido no código antes do primeiro commit.
**Como conferir:** O relatório da tarefa mostra o SHA completo da main, o SHA do vendor local e a frase de que o GitHub foi ou não alcançado. Se o GitHub falhar, a tarefa para e não diz que a main atual foi conferida.
**Por quê:** A regra do repositório exige essa conferência antes de mudar o produto. Este rascunho não rodou git.

**Detalhe técnico**

**Estado atual**: operador informou main `5e46098` após o PR #121. A frente pode precisar de `git merge origin/main` antes do código; o pai faz o merge. Pino documentado `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Checkout lido fora da frente. Este turno não executou git.
**Estado desejado**: `git rev-parse HEAD`, `git merge-base` com `origin/main`, SHA do checkout `UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill`. Não dar pull que avance o pino. Não editar `src/original.py` nesta tarefa. A N97.3 só acrescenta `atr_of` na tupla do exit.
**Aceite**: inventário de reuso no relatório da tarefa, com reusar/adaptar/não mexer da tabela acima. GitHub indisponível → declarar a limitação e não afirmar main atual.
**Fonte(s):** `ENGINEERING_RULES.md` regras 1 e 3; `AGENTS.md` seção GIT FIRST; `docs/VENDOR-PIN.md`.
**Módulo(s):** nenhum arquivo de produto.
**Risco:** LOW.
**Task size:** P.
**depends_on:** []

**executor_prompt**:
Record SHAs. Do not upgrade the vendor pin. Do not edit product code. If GitHub is unreachable, stop the "checked against current main" claim. Parent owns the merge from origin/main and the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-0-no-vendor-bump
        target: docs/VENDOR-PIN.md
        check: echo pin-unchanged
        pass_condition: vendor pin stays 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd unless the operator explicitly orders a bump
reuse_targets:
  - src/original.py
  - src/timesfm_scan.py
  - src/timesfm_series.py
  - src/history.py
bom_ref: BOM-2

---

### Task N97.1 — Guardar máxima e mínima e calcular o swing com parâmetros explícitos

**Entrega:** A previsão passa a guardar a máxima e a mínima de cada barra de 1 hora, e um cálculo puro devolve o último fundo ou topo quando o teste informa os parâmetros.
**Como conferir:** O teste usa barras escritas no próprio teste. Com o inteiro de pivô informado ali, o fundo e o topo caem na barra combinada. Sem o inteiro, o resultado é ausência de parâmetros, não um preço inventado. Nenhuma busca de cotação roda.
**Por quê:** Hoje a série joga fora máxima e mínima, e não existe pivô no código de origem para reusar.

**Detalhe técnico**

**Estado atual**: `_closes_from_bars` descarta o resto da barra. O cache de `closes_for` é `list[float]`. `_forecast_row` só vê fechamentos. `swing_radar.technical` não serve (diário, mínima de 20, 2 ATR).
**Estado desejado**:
- Estender a mesma busca para conservar `high` e `low` (e o fechamento que já existe). Barra sem máxima ou mínima invalida a série do símbolo, no mesmo espírito de `_closes_from_bars` quando o fechamento falta. Não abrir segunda URL.
- Gravar no snapshot da previsão, por símbolo, as listas de máxima, mínima e fechamento das barras já pedidas. Não gravar um segundo arquivo de mercado.
- Função pura em `src/structural_levels.py`. Esta tarefa é a **única** que edita esse arquivo. Entram o swing, a folga quando o chamador já passou o ATR, a escolha do alvo e a função de cobertura. Sem default numérico. Sem rede. Sem `atr_of` aqui: o ATR chega pronto. N97.3, N97.4, N97.5 e N97.6 só importam.
- Função irmã `bars_for` em `src/timesfm_series.py`, ao lado de `closes_for`. Devolve lista de `h`/`l`/`c` em float. Ação: `high`/`low`/`close`. Cripto: `high_brl`/`low_brl`/`close_brl`. O retorno de `closes_for` não muda. Os testes de injeção que já passam um fetch falso continuam válidos.
- Regra do swing: estritamente menor (fundo) ou maior (topo) que as `pivot_bars` barras de cada lado; a barra só conta se essas barras à direita existem; o escolhido é o de índice mais alto. Empate não confirma.
- Compra: stop no último fundo, do lado de baixo da entrada, mais a folga que o chamador passou. Venda: espelho no último topo. Alvo: swing mais perto além da entrada; se não houver, o retorno diz `target_fallback` e não inventa o R.
- Sem swing válido ou com o extremo do lado errado da entrada: motivo `NO_STRUCTURE`, sem preço. `pivot_bars` ausente ou folga ausente: `STRUCTURE_PARAMS_UNSET`, sem preço. A função não lê configuração e não chama upstream.
- Teste: fixture pequena com um fundo óbvio para o inteiro que o teste passar (o inteiro mora no teste). Segundo caso sem swing. Terceiro com parâmetro ausente. Sem `urlopen`, sem `datetime.now` na asserção.

**Aceite**: `tests/test_structural_levels.py` verde nos três casos. `src/structural_levels.py` não contém default numérico de pivô, folga ou ATR. A suíte existente segue verde; este turno não mediu a contagem.
**Fonte(s):** `src/timesfm_series.py`; `src/v4_equity_feed.py` barras OHLC; `.cursor/rules/10-general.mdc` seção Evidence; `.cursor/rules/20-backend-python.mdc` seção Strategy phase.
**Módulo(s):** `src/structural_levels.py`, `src/timesfm_series.py`, `tests/test_structural_levels.py`. Não editar `src/timesfm_scan.py` nesta tarefa (a N97.3 é a primeira a ligar o ticket).
**Risco:** LOW — ainda não monta ticket.
**Task size:** M.
**depends_on:** [N97.0]

**executor_prompt**:
Own src/structural_levels.py for the whole sprint: swing, target choice, coverage helper, and buffer only when the caller passes an ATR value. Add bars_for beside closes_for with equity and crypto key mapping. Do not change closes_for's return type. Do not fetch, do not edit timesfm_scan.py, and do not put a numeric default in the module. Later tasks must not edit structural_levels.py. Parent owns the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-1-no-numeric-default
        target: src/structural_levels.py
        check: module has no default pivot, buffer, or ATR multiplier
        pass_condition: missing parameters return STRUCTURE_PARAMS_UNSET and no price
      - id: n97-1-no-network
        target: tests/test_structural_levels.py
        check: tests build bars in memory
        pass_condition: no urlopen and no live feed
      - id: n97-1-sole-writer
        target: src/structural_levels.py
        check: later tasks do not list this file under Módulo as an edit
        pass_condition: only N97.1 changes the helper; others import it
      - id: n97-1-closes-unchanged
        target: src/timesfm_series.py
        check: closes_for still returns list of floats
        pass_condition: bars_for is the OHLC sibling; crypto maps high_brl/low_brl/close_brl
reuse_targets:
  - src/timesfm_series.py
  - src/v4_equity_feed.py
  - src/v4_crypto_feed.py
bom_ref: BOM-1

---

### Task N97.2 — Tirar o percentual da previsão e mostrar o motivo

**Entrega:** A previsão, o botão e a fila automática deixam de usar o stop percentual, o campo some da tela, e toda linha sem ordem mostra o motivo em português.
**Como conferir:** O formulário da operação não mostra Stop (%), o texto «preencha Stop (%)» some, e o script deixa de ler esse campo. Uma linha sem parâmetros fica com stop e alvo em travessão, o botão desligado e a frase «parâmetros de estrutura não definidos». Uma linha em que o tamanho falha mostra o motivo do tamanho.
**Por quê:** O percentual não é a estratégia, e hoje o botão desliga sem dizer por quê quando a quantidade não fecha.

**Detalhe técnico**

**Estado atual**: `candidates`, `_row_ticket_levels`, `enqueue_manual_ticket` e `_suggestion_ticket_fields` chamam `ticket_levels_for_side` com `effective_stop_pct`. Sem o percentual, motivo `STOP_NOT_SET` e a frase «preencha Stop (%)». `_suggestion_ticket_priced` descarta o erro de `size_with_upstream`. Direção `flat` desliga o botão sem motivo próprio.
**Estado desejado**:
- Esses quatro caminhos da previsão não leem `stop_pct`. Não chamar `parse_stop('pct:…')` para montar ticket da previsão.
- Sem `structure_pivot_bars` salvo: frase **`parâmetros de estrutura não definidos`**. Sem swing: frase de fundo ou topo ausente. Não cair em percentual. O código não substitui vazio por 24.
- Botão desligado em toda linha sem ticket. A coluna Motivo (e o `title` do botão) usa estas frases, no mapa `_CRITERIA_REASON_PT`: `parâmetros de estrutura não definidos`, `folga ATR (K) não definida`, `stop dentro da faixa do modelo`, `fila estrutural ainda não liberada`, sem fundo ou topo, relação abaixo do mínimo, risco não cabe no teto, stop curto demais, câmbio ausente, série de 1 hora indisponível. Código desconhecido continua o código. `STOP_NOT_SET` deixa de ser o motivo da previsão.
- Se o tamanho falhar, mostrar o erro que `size_with_upstream` já devolve. Não engolir o erro.
- Direção que não é alta nem baixa: botão desligado, motivo «direção indefinida».
- Tirar o input Stop (%) de `_operation_settings_form`. Apagar `_timesfm_stop_empty_hint` (linhas 1263–1274) e a chamada que mostra «preencha Stop (%)».
- No script `saveOperationSettings`, não ler `form.stop_pct`. O POST desta tarefa ainda não envia as chaves novas; quem grava pivô, K e o interruptor é a N97.3, no mesmo script, depois.
- Não editar `operation_params.py` aqui. A conservação da chave e a lista branca do salvar ficam na N97.3.
- A fila automática, se a linha não está elegível, registra o motivo em `skipped` e não chama `enqueue_pending`. Não editar `src/structural_levels.py`.

**Aceite**: teste de painel e de `candidates` com `stop_pct` preenchido prova que o percentual não entra no stop da previsão. O HTML não contém `name="stop_pct"` nem `form.stop_pct`. O hint some. Teste do botão desligado inclui sizing que falha, direção lateral e pivô ausente, com a frase visível. Sem rede.
**Fonte(s):** `src/timesfm_scan.py` `ticket_levels_for_side`; `src/panel_ops_html.py` `_suggestion_ticket_fields` e `_CRITERIA_REASON_PT`.
**Módulo(s):** `src/timesfm_scan.py`, `src/panel_ops_html.py`, `src/timesfm_criteria.py`, testes desses módulos.
**Risco:** MEDIUM — a previsão deixa de armar ticket pelo percentual que existia.
**Task size:** M.
**depends_on:** [N97.1]

**executor_prompt**:
Remove percent stops from the TimesFM panel, manual button, and automatic queue. Hide the Stop (%) input, delete the stop hint, and stop the settings script from reading form.stop_pct. Do not edit operation_params.py or structural_levels.py. Do not default pivot to 24. Parent owns the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-2-no-percent-on-timesfm
        target: src/timesfm_scan.py
        check: TimesFM ticket paths do not call parse_stop with pct
        pass_condition: candidates, manual enqueue, and the suggestion table do not read stop_pct
      - id: n97-2-stop-field-hidden
        target: src/panel_ops_html.py
        check: operation form HTML has no stop_pct input
        pass_condition: the HTML has no stop_pct input and the script does not read form.stop_pct; the hint is gone
reuse_targets:
  - src/timesfm_scan.py
  - src/panel_ops_html.py
bom_ref: BOM-1

---

### Task N97.3 — Entregar o preço estrutural ao cálculo existente

**Entrega:** Com o pivô e o K salvos na operação, o stop e o alvo da previsão são o fundo ou o topo afastados pela folga em ATR, conferidos pelo cálculo de saída que a compra já usa.
**Como conferir:** Um teste com barras fixas, pivô 24 e um K escritos só na fixture mostra o stop além do fundo. O mesmo preço, passado ao cálculo de origem, devolve o mesmo plano. Sem K, a frase é «folga ATR (K) não definida». Stop dentro da faixa do modelo é recusado com a frase própria. Com o interruptor desligado a tabela mostra os preços e a fila não grava.
**Por quê:** A folga que você escolheu é um múltiplo do ATR que o código de origem já calcula, aplicada no fundo, e o preço final continua passando pela recusa de stop curto.

**Detalhe técnico**

**Estado atual**: `_long_ticket_levels` só sabe percentual. `short_exit_levels` só sabe percentual. `score_timesfm_suggestion` fabrica stop e alvo com `stop_pct` antes de medir a relação. `_build_ticket_body` não grava `levels_source`. `_enqueue_eligible` grava pending quando a linha está `eligible`.
**Estado desejado**:
- Chaves em `operation_params.DEFAULT_SETTINGS` e na lista branca de `save_settings` (hoje linhas 117–129): `structure_pivot_bars` `None`, `structure_atr_k` `None`, `structure_queue_enabled` `False`. Validar inteiro positivo, K positivo e booleano. POST sem `stop_pct` conserva o valor já gravado. Formulário e o script `saveOperationSettings`: dois campos vazios e um checkbox desmarcado. Sem `value="24"` e sem K sugerido.
- Não editar `src/structural_levels.py`. A N97.1 não mexe em `timesfm_scan.py`; esta tarefa é a primeira.
- `scan`: no caminho padrão, **uma** chamada de `bars_for` por símbolo. Os fechamentos da previsão são o campo `c` dessas barras. Não chamar `closes_for` junto. Se o teste injeta `closes_fn`, não acrescentar busca de barras. A previsão e o preço estrutural nascem dessa mesma lista.
- Função pública única `compose_structural_levels` neste arquivo. Entrada: barras, lado, entrada, pivô, K, faixa q10/q90 se houver, `min_risk_pct` e `min_rr` como parâmetros, Alvo (R) já salvo. Saída: stop, alvo e motivo, ou só o motivo. Por dentro: pivô do helper, folga K × `atr_of`, recusa da faixa, compra via `compute` com `price:X`, venda via `short_size`. Sem default de pivô ou de K. A N97.5 só importa essa função.
- `ticket_levels_for_side(fresh, stop_pct, side)` conserva a assinatura, porque `market_defer._timesfm_levels_at_entry` (linhas 276–288) importa isso hoje. A previsão nova não chama essa função. Quem tira o uso na liberação é a N97.5.
- O ATR sai de `orig.exit.atr_of` com `ATR_BARS`. Acrescentar `atr_of` na tupla da linha 14 de `src/original.py`.
- `levels_source` do ticket manual deixa de ser `timesfm_manual` e passa a `structure_1h`. Atualizar `tests/test_n95_manual_execute.py` linha 117.
- Pivô ausente → frase `parâmetros de estrutura não definidos`. K ausente → frase `folga ATR (K) não definida`. Não usar `or 24`.
- ATR: mapear as barras já guardadas para `h`/`l`/`c` e chamar `orig.exit.atr_of` com `orig.exit.ATR_BARS`. Acrescentar `atr_of` na tupla de exit em `src/original.py`. Não reescrever a amplitude. Não usar `parse_stop('atr:K')`. Folga = K × esse ATR. Compra: fundo − folga. Venda: topo + folga.
- Compra: `parse_stop('price:X')` e `parse_target` (`price:Y` se houver swing de alvo, senão o Alvo (R) já salvo). Depois `compute`.
- Venda: preços absolutos em `short_size`, com o arredondamento de centavo que o arquivo já tem. Não chamar `compute`. `MIN_RISK_PCT` lido do exit → `STOP_TOO_TIGHT`. Sem literal `0.05`.
- Stop estrutural dentro de `stop_ref` … `q90_max`, inclusive → frase `stop dentro da faixa do modelo`. Sem essa faixa no snapshot, não inventar recusa.
- Relação: `reward_risk_ratio_cents` contra `min_reward_risk`. Abaixo → botão desligado e fila não grava, mesmo se a contagem X/Y passasse. `score_timesfm_suggestion` usa esses preços; sem preços, o critério fica `na`.
- `structure_queue_enabled` false ou ausente: a tabela mostra SL/TP e nem o botão nem `_enqueue_eligible` gravam ticket `structure_1h`. Frase `fila estrutural ainda não liberada`. True: a fila paper existente pode gravar. `orders_sent` continua 0. Corpo com `levels_source` `structure_1h`.

**Aceite**: paridade de `compute` para o preço já afastado pela folga. Fixture com pivô ausente não vira 24. Fixture sem K não gera ticket. Fixture com stop dentro da faixa q10/q90 recusa com a frase própria. Interruptor ausente não enfileira; interruptor true grava na fila local de teste e `orders_sent` fica 0. POST sem `stop_pct` não apaga a chave. POST com `structure_pivot_bars` 24 grava 24 e não leva `UNKNOWN_FIELD`. O teste do botão manual espera `structure_1h`. Um teste de `scan` com fetch falso prova uma única chamada de `bars_for` por símbolo e fechamentos iguais ao campo `c`. `ticket_levels_for_side` continua aceitando `(fresh, stop_pct, side)`. Sem rede no teste. Sem literal `0.05` nem `ATR_BARS = 14` em `src/`. `src/structural_levels.py` não muda nesta tarefa.
**Fonte(s):** `src/timesfm_scan.py` `scan`, `_long_ticket_levels`, `ticket_levels_for_side` e o corpo manual por volta da linha 1076; `src/operation_params.py` `save_settings`; `src/original.py` linha 14; `src/short_size.py`; `src/market_defer.py` linhas 276–288; `tests/test_n95_manual_execute.py` linha 117.
**Módulo(s):** `src/timesfm_scan.py`, `src/short_size.py`, `src/timesfm_criteria.py`, `src/panel_ops_html.py`, `src/operation_params.py`, `src/original.py`, `tests/test_n95_manual_execute.py`. Não editar `src/structural_levels.py`.
**Risco:** MEDIUM — muda o preço que a tabela mostra quando a configuração tiver parâmetros. A fila estrutural permanece desligada.
**Task size:** M.
**depends_on:** [N97.2]

**executor_prompt**:
Export one compose_structural_levels in timesfm_scan.py: bars, pivots via the N97.1 helper, K times atr_of, q10/q90 check, then compute or short_size. MIN_RISK_PCT and min_rr are parameters. In scan, call bars_for once per symbol and derive closes from c; do not also call closes_for. Keep ticket_levels_for_side(fresh, stop_pct, side) so market_defer still imports it. Do not edit structural_levels.py. Add atr_of to the exit tuple at original.py line 14. Whitelist the three structure keys and keep omitted stop_pct. Set manual levels_source to structure_1h and update the N95 test. Queue only when the switch is true. Do not default pivot to 24 or invent K. Parent owns the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-3-no-reimplement-exit
        target: src/timesfm_scan.py
        check: long tickets call orig.exit.compute and ATR comes from orig.exit.atr_of
        pass_condition: no copied ATR or rounding for longs; price:X not atr:K
      - id: n97-3-queue-switch-default-off
        target: src/operation_params.py
        check: structure_queue_enabled defaults false
        pass_condition: missing switch does not enqueue; the panel still shows prices
      - id: n97-3-atr-contract
        target: src/original.py
        check: exit required tuple includes atr_of
        pass_condition: line 14 gains atr_of and callers use orig.exit.atr_of, not a local ATR
      - id: n97-3-whitelist
        target: src/operation_params.py
        check: save_settings accepts the three structure keys and preserves omitted stop_pct
        pass_condition: unknown other keys still fail; empty pivot is not replaced with 24
      - id: n97-3-one-bars-fetch
        target: src/timesfm_scan.py
        check: default scan calls bars_for once per symbol and derives closes from c
        pass_condition: closes_for is not called on that path; an injected closes_fn does not add a second fetch
      - id: n97-3-one-composer
        target: src/timesfm_scan.py
        check: compose_structural_levels is the only public structural pipeline
        pass_condition: pivot, ATR buffer, band check, and compute or short_size live in that function; MIN_RISK_PCT and min_rr are arguments
      - id: n97-3-keep-levels-signature
        target: src/timesfm_scan.py
        check: ticket_levels_for_side(fresh, stop_pct, side) still exists
        pass_condition: market_defer._timesfm_levels_at_entry still imports that signature
      - id: n97-3-no-literal-min-risk
        target: src/short_size.py
        check: rg "0.05" src/short_size.py src/structural_levels.py src/timesfm_scan.py
        pass_condition: the 0.05 floor is only the upstream constant
reuse_targets:
  - src/original.py
  - src/timesfm_scan.py
  - src/short_size.py
  - src/timesfm_criteria.py
  - src/structural_levels.py
  - src/operation_params.py
bom_ref: BOM-2

---

### Task N97.4 — Ligar a abertura ao meio da faixa

**Entrega:** O ativo com rompimento no relatório do dia usa o stop no meio da faixa de abertura, e a venda usa o espelho que a ponta vendida já tem.
**Como conferir:** Um teste com faixa fixa mostra o mesmo stop que o cálculo de origem devolve para o meio dessa faixa. A fila permanece desligada enquanto o interruptor estiver desmarcado. Não aparece stop no fundo da faixa.
**Por quê:** O meio da faixa já é o stop de abertura do código de origem. Falta apontar a faixa que o radar grava.

**Detalhe técnico**

**Estado atual**: o critério de abertura só marca pass/fail/na. O ticket da previsão ignora `opening_range_high` / `opening_range_low`. `history.py` já chama `parse_stop('or-mid')` + `compute` com a faixa.
**Estado desejado**:
- Só `or-mid`. Não implementar `or-low`. Compra: `compute` com `or_high` e `or_low` do setup do lado. **Entrada = `confirmation_close`**, não `last_close` da previsão. Alvo = Alvo (R) já salvo. Venda: o preço do meio passa por `short_size`. Se o meio não ficar acima da entrada na venda, recusar a geometria. Não reimplementar o rompimento de `assess`.
- Validade só com dados que o relatório já tem: sessão diferente de hoje, ou bloqueio `OUTSIDE_ORB_WINDOW` / `NOT_A_WEEKDAY`, e a linha segue a estrutura da N97.3. Não criar um máximo de minutos. Não editar `src/structural_levels.py`.
- `levels_source` `orb_upstream`. Não gravar `flat_by` no ticket assinado.
- O mesmo interruptor da N97.3. Desligado: mostrar o preço e não enfileirar, frase `fila estrutural ainda não liberada`. `broker_orders_sent` do radar continua 0.

**Aceite**: paridade contra `compute` com `or-mid` e a faixa da fixture. O diff não contém `or-low` como regra nova. Relógio fixo, sem rede. Interruptor ausente não chama `enqueue_pending`.
**Fonte(s):** `src/day_radar.py` `assess`; `src/history.py` chamada de `compute`; `src/timesfm_criteria.py` `_orb_setup_for_side`.
**Módulo(s):** `src/timesfm_scan.py`, `src/panel_ops_html.py`, teste de ticket. Não editar `src/day_radar.py` salvo se o teste mostrar um campo que `assess` já deveria gravar e não grava — nesse caso parar e reportar.
**Risco:** MEDIUM — a tabela passa a mostrar stop de abertura. A fila só grava com o interruptor.
**Task size:** M.
**depends_on:** [N97.3]

**executor_prompt**:
Use or-mid only. Ticket entry is the day report confirmation_close, not the 1h last close. Stale means an existing session mismatch or OUTSIDE_ORB_WINDOW / NOT_A_WEEKDAY only — do not invent a minute limit. Mirror sells in short_size. Do not implement or-low, do not add flat_by, do not edit structural_levels.py. Respect structure_queue_enabled default false. Parent owns the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-4-or-mid-only
        target: src/timesfm_scan.py
        check: orb ticket stop is or-mid
        pass_condition: no or-low rule is added
      - id: n97-4-queue-switch
        target: src/timesfm_scan.py
        check: orb enqueue follows structure_queue_enabled
        pass_condition: default off does not call enqueue_pending
reuse_targets:
  - src/history.py
  - src/day_radar.py
  - src/original.py
  - src/short_size.py
  - src/timesfm_criteria.py
bom_ref: BOM-2

---

### Task N97.5 — Filtrar o sinal externo pela estrutura de 1 hora

**Entrega:** O webhook assina o sinal incompleto e enfileira. O worker confere essa assinatura e a idade original, completa stop e alvo e assina de novo sem mudar o identificador. O C2 completa só o alvo. A ordem adiada estrutural não volta a ser percentual.
**Como conferir:** Um sinal de teste sem stop entra na fila já assinado, sem busca de cotação, e o mesmo identificador não cria um segundo arquivo. No worker, assinatura ausente é recusada antes de qualquer busca. Com barras injetadas e idade ainda válida, o ticket sai com o mesmo identificador e o mesmo horário de envio. Sem estrutura, o motivo não é «preço inválido».
**Por quê:** Arquivo pendente sem assinatura não tem procedência. Renovar o horário de envio furaria o prazo que o sinal já declarou. A busca no fio do webhook estoura o tempo do TradingView.

**Detalhe técnico**

**Estado atual**: `_levels_reject_reason` e `_sign_queued` chamam `fill_missing_prices` no HTTP. A linha 49 já faz o hash de `signal_id`. O digest da linha 78 usa o `signal_id` original e vira o nome do arquivo. `process_one` valida antes de completar preços. O teste N93 linha 163 espera `INVALID_PRICE_OR_QTY` no webhook. O C2 exige `StopPrice` e não manda alvo. `_reissue_body` troca `signal_id` e renova `sent_at_utc`. `_timesfm_levels_at_entry` chama `ticket_levels_for_side(fresh, stop_pct, side)`.
**Estado desejado**:
- Webhook: sem `fill_missing_prices` e sem rede. Stop e alvo presentes: assinar como hoje, `levels_source` `signal`, sem `needs_levels`. Falta stop ou alvo: o webhook grava `needs_levels` true (o cliente não envia essa chave), mantém o hash da linha 49, assina com o segredo da plataforma todos os campos menos `provider_signature` e só então grava o arquivo. Resposta `QUEUED`. Não rejeitar com `INVALID_PRICE_OR_QTY`. `needs_levels` não entra em `ALLOWED`: o worker tira a chave antes da assinatura final.
- Digest e nome do arquivo continuam `sha256(provider|signal_id original)`. Dois POST iguais devolvem `DUPLICATE_IGNORED` e o mesmo stem. Testar isso.
- Worker, nesta ordem: (1) sem `provider_signature` ou com HMAC inválido → `AUTH_FAILED` e parar, sem busca e sem assinar arquivo que chegou sem assinatura; (2) idade pelo `sent_at_utc` original, regra de `signal_copy` (`ttl` de 1 a 60; idade maior que o `ttl` → `EXPIRED_OR_FUTURE_SIGNAL`) antes de resolver; (3) se `needs_levels`, chamar `compose_structural_levels` da N97.3 com `bars_for` injetável — falta stop preenche stop e alvo (`structure_1h`); stop presente e alvo ausente conserva o stop e preenche o alvo (`structure_target`); (4) tirar `needs_levels`, conservar `signal_id` e `sent_at_utc`, assinar de novo e só então `validate`. Não seguir `_reissue_body`. Falha de estrutura, K, pivô, faixa ou busca: `BLOCKED` com esse motivo, não `INVALID_PRICE_OR_QTY`.
- Teto de 60 s permanece. Teste com relógio fixo mede a idade na entrada e o resto contra o timeout de 10 s, e recusa antes da busca quando já venceu. Não aumentar `ttl`.
- C2, no laço: a mesma `compose_structural_levels`. Stop do sinal permanece. Alvo nosso, `structure_target`. Busca injetável, timeout de 10 s, falha fechada. Linha 88 do teste N93 passa de `operation_defaults` para `structure_target`. Linha 163 passa de `INVALID_PRICE_OR_QTY` para `QUEUED` com HMAC.
- `market_defer.py`: importa `compose_structural_levels` e não monta outra conta. `levels_source` `structure_1h`, `orb_upstream` ou `structure_target` guarda stop e alvo e não chama `_timesfm_levels_at_entry`. Registro legado só com `stop_pct` é descartado com o motivo de estrutura, sem percentual. `entry_still_valid` continua. Não criar janela em minutos. Não editar `src/structural_levels.py` nem a assinatura de `ticket_levels_for_side`.
- Teste que chega ao worker: `patch` de `strategy_catalog.resolve_strategy_phase` e `patch.dict(os.environ, env, clear=True)`. Busca injetada. Sem `urlopen`.

**Aceite**: webhook sem stop devolve `QUEUED`, arquivo com HMAC válido e `needs_levels`, e o segundo POST igual é duplicata com o mesmo stem. O passo 1 do worker confere o HMAC com `signal_copy.sign` e `hmac.compare_digest`, sem chamar `validate` (essa função devolveria `INVALID_SCHEMA` por causa de `needs_levels`). Sem assinatura: `AUTH_FAILED` e sem busca. Idade acima do `ttl` original não busca e não renova `sent_at_utc`. `signal_id` conservado. O worker não altera a quantidade: stop estrutural mais largo que estoura o teto sai como `RISK_OR_NOTIONAL_LIMIT` em `validate`, e um teste cobre essa recusa. C2 busca as barras antes de gravar `sent_at_utc` (hoje linha 122; `ttl` 30 na linha 126) e espera `structure_target`. A linha 163 deixa de esperar `INVALID_PRICE_OR_QTY`. A liberação classifica pelo `levels_source` primeiro, não grava `stop_pct` em registro estrutural (linhas 116–119) e não importa `compose_structural_levels`, porque o preço já gravado é o que vale. `orders_sent` 0. O teto 60 não muda.
**Fonte(s):** `src/tradingview_webhook.py` linhas 36–50, 75 e 83; `src/tradingview_worker.py` `process_one`; `src/c2_demo_ingest.py` linhas 90–93 e a chamada de `sign_platform_ticket`; `src/market_defer.py` linhas 116–119 e 436–454; `src/operation_params.py` linhas 159–160.
**Módulo(s):** `src/tradingview_webhook.py`, `src/tradingview_worker.py`, `src/c2_demo_ingest.py`, `src/operation_params.py`, `src/market_defer.py`, `tests/test_n93_qa_findings_f027_f031.py` e o teste do worker. Não editar `src/structural_levels.py`.
**Risco:** MEDIUM — o sinal sem nível deixa de ser recusado na hora e passa a ser resolvido no worker.
**Task size:** M.
**depends_on:** [N97.3]

**executor_prompt**:
HMAC the incomplete body with the platform secret, including needs_levels, before enqueue. Keep the signal_id hash at tradingview_webhook.py:49 so the dedupe digest and path stem stay stable, and test the duplicate. The worker step-1 HMAC check calls signal_copy.sign and hmac.compare_digest directly, not validate, because validate returns INVALID_SCHEMA on needs_levels first. AUTH_FAILED if the signature is missing or invalid; never sign an unsigned pending file. Then check age against the original sent_at_utc using the signal_copy TTL rule, before any fetch. Do not resize quantity: a wider structural stop that fails the existing cap is RISK_OR_NOTIONAL_LIMIT from validate, and add a test for that fail-closed path. In the C2 loop, fetch bars before stamping sent_at_utc (c2_demo_ingest.py:122, ttl 30 at line 126). In market_defer, classify by levels_source first, stop writing stop_pct for structural records (lines 116-119), and do not import compose_structural_levels there: stored prices are kept, so the import would be unused. Keep that sent_at_utc and the signal_id in the re-signed body; do not refresh them like _reissue_body. Do not raise the 60 second cap; measure remaining time against the 10 second fetch with a fixed clock and leave a higher cap as an operator decision. Fill levels only by importing compose_structural_levels. Update N93 lines 88 and 163. On deferred release, keep structural prices, discard legacy stop_pct-only records without percent, and do not change ticket_levels_for_side's signature. Patch resolve_strategy_phase and use patch.dict(os.environ, env, clear=True). Do not edit structural_levels.py. Parent owns the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-5-hmac-before-queue
        target: src/tradingview_webhook.py
        check: incomplete body is signed with needs_levels before the file is written
        pass_condition: missing stop or target is QUEUED with a valid HMAC, not INVALID_PRICE_OR_QTY, and an unsigned file is never written
      - id: n97-5-verify-then-fill
        target: src/tradingview_worker.py
        check: HMAC is verified before any fetch or second signature
        pass_condition: absent or invalid signature is AUTH_FAILED and the worker does not sign that file
      - id: n97-5-original-ttl
        target: src/tradingview_worker.py
        check: age uses the original sent_at_utc and that field is kept on re-sign
        pass_condition: expired signals are rejected before fetch; signal_id is unchanged; ttl cap stays 60
      - id: n97-5-stable-dedupe
        target: src/tradingview_webhook.py
        check: signal_id is hashed before enqueue and the digest uses the original id
        pass_condition: a second post is DUPLICATE_IGNORED with the same path stem
      - id: n97-5-one-composer
        target: src/tradingview_worker.py
        check: worker, C2, and market_defer call compose_structural_levels
        pass_condition: no second pivot or ATR composition exists in those files
      - id: n97-5-defer-no-percent
        target: src/market_defer.py
        check: structural levels_source skips _timesfm_levels_at_entry
        pass_condition: release keeps those prices and does not percent-reprice legacy stop_pct records
reuse_targets:
  - src/tradingview_webhook.py
  - src/tradingview_worker.py
  - src/c2_demo_ingest.py
  - src/market_defer.py
  - src/operation_params.py
  - src/structural_levels.py
bom_ref: BOM-3

---

### Task N97.6 — Medir a cobertura em barras fixas sem ordem

**Entrega:** Um relatório em barras fixas diz qual percentual das sugestões ficou com stop e alvo estruturais válidos, usando 24 barras de cada lado.
**Como conferir:** O teste não acessa a rede, não grava ticket e não coloca 24 como default em `src/`. O relatório traz a cobertura e os motivos (sem estrutura, stop na faixa, stop curto, relação). Isso não liga a fila nem escolhe o K.
**Por quê:** Com cerca de 147 barras de um mês e 24 de cada lado, o fundo confirmado atrasa cerca de 3,7 sessões. A cobertura é o que permite decidir, depois, se vale pedir `3mo`, que o feed já aceita.

**Detalhe técnico**

**Estado atual**: a função de cobertura nasce na N97.1, dentro de `src/structural_levels.py`. Esta tarefa não edita esse arquivo.
**Estado desejado**:
- Só testes. Chamam a cobertura já escrita, com pivô 24 na fixture, e afirmam o percentual de linhas com stop e alvo válidos. Uma fixture curta mostra cobertura baixa ou zero. Outra tem um fundo que confirma.
- Não buscar `1mo` ao vivo. Não trocar `period` em `closes_for`. Não gravar `operation_settings.json`. Sem `enqueue_pending` e sem `urlopen`.
- `3mo` já está em `RANGES`. Usar esse período continua decisão sua depois do número. Esta tarefa não altera a busca.

**Aceite**: o teste afirma a cobertura dos dois conjuntos. `orders_sent` não existe nesse caminho. `src/structural_levels.py` e `src/timesfm_series.py` não mudam. O default de `period` continua `1mo`.
**Fonte(s):** `src/v4_equity_feed.py` `RANGES`; `.cursor/rules/60-testing.mdc` seção Fixtures.
**Módulo(s):** `tests/test_structural_levels.py` apenas.
**Risco:** LOW.
**Task size:** M.
**depends_on:** [N97.1]

**executor_prompt**:
Add coverage assertions in tests only. Do not edit src/structural_levels.py or the 1mo period. Do not fetch, enqueue, write settings, or recommend K. 3mo stays an operator decision after the coverage number. Parent owns the commit.

guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n97-6-tests-only
        target: tests/test_structural_levels.py
        check: replay test has no urlopen and no enqueue
        pass_condition: coverage percent is asserted and no file under src/ changes in this task
reuse_targets:
  - src/structural_levels.py
  - tests/test_structural_levels.py
bom_ref: BOM-4

---

## Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `ENGINEERING_RULES.md` | Regras 1 e 3 (reuso e Git First); regra 2 (evidência antes de promover) |
| `AGENTS.md` | Seção GIT FIRST |
| `.cursor/rules/10-general.mdc` | §5 Evidence — não inventar limiar ausente no código recuperado |
| `.cursor/rules/20-backend-python.mdc` | §4 Strategy phase |
| `.cursor/rules/60-testing.mdc` | §3 Fixtures — sem corretora e sem chave |
| `docs/VENDOR-PIN.md` | Pino `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `docs/PROJECT-BRIEF.md` | § Plano de Montagem, BOM-1 a BOM-4 |
| `src/original.py` | Linha 14: tupla do exit ainda sem `atr_of` |
| `src/timesfm_series.py` | `closes_for` devolve fechamentos; cripto usa `high_brl` / `low_brl` |
| `src/v4_equity_feed.py` | `RANGES` inclui `3mo`; timeout 10 |
| `src/market_defer.py` | Linhas 116–119 e 436–454: reprecificação por `stop_pct` |
| `src/tradingview_webhook.py` | Linhas 36–50, 75 e 83: `fill_missing_prices` no fio HTTP |
| `src/tradingview_worker.py` | `process_one` valida antes de completar níveis |
| `src/c2_demo_ingest.py` | Linhas 90–93: `StopPrice` obrigatório, sem alvo |
| `src/timesfm_context.py` | `env_horizon` e `TIMESFM_HORIZON` default 8 |
| `src/timesfm_scan.py` | `_long_ticket_levels`, `ticket_levels_for_side`, `_forecast_row`, `_enqueue_eligible`, `enqueue_manual_ticket`, `_build_ticket_body` |
| `src/short_size.py` | `short_exit_levels` |
| `src/panel_ops_html.py` | `_suggestion_ticket_fields`, `_suggestion_price_columns`, `_CRITERIA_REASON_PT`, formulário Operação |
| `src/operation_params.py` | `DEFAULT_SETTINGS`, `fill_missing_prices`, `sign_platform_ticket` |
| `src/timesfm_criteria.py` | `_reward_risk_status`, `score_timesfm_suggestion` |
| `src/day_radar.py` | `assess` — `opening_range_high` / `opening_range_low` |
| `src/history.py` | `parse_stop` + `compute` com a faixa de abertura |
| `src/v4_equity_feed.py` | Barras OHLC; `fetch_public_candles` timeout 10 |
| `src/signal_copy.py` | Conjunto `ALLOWED`, inclusive `levels_source` |
| `src/paper_gateway.py` | Recusa da relação mínima já existente |
| `src/swing_radar.py` | `technical` — mínima de 20 e 2 ATR; não reusar |
| `src/ten_day_replay.py` | Replay diário; não estender |

O arquivo `trader-exit/exit.py` do pino foi lido no checkout fora desta frente: `atr_of`, `ATR_BARS = 14`, barras `h`/`l`/`c`, `MIN_RISK_PCT`, `or-mid`, `price:X`, stop `atr:K` medido da entrada, `flat_by` 15:55. Não há cópia desse arquivo no tree da frente. A citação versionada daqui é `docs/VENDOR-PIN.md`, `src/history.py` e `src/original.py`.

## Contratos afetados

- Ticket assinado (`signal_copy.ALLOWED`): `levels_source` `structure_1h`, `structure_target`, `orb_upstream` ou `signal`. `needs_levels` não entra nesse conjunto: só no arquivo da fila, dentro do primeiro HMAC, e sai antes da assinatura final. `flat_by` não entra. O webhook assina o corpo incompleto antes de gravar. O worker confere o HMAC, mede a idade no `sent_at_utc` original e reassina sem mudar `signal_id` nem o carimbo. O teto de `ttl` continua 60.
- `operation_settings.json`: chaves `structure_pivot_bars` (vazia até você salvar 24), `structure_atr_k` (vazia) e `structure_queue_enabled` (false), aceitas por `save_settings`. `stop_pct` permanece, sai da tela, e um POST sem a chave não apaga.
- Snapshot JSON da previsão: máxima e mínima por símbolo, via `bars_for`. Continua arquivo de pesquisa.
- Webhook não busca cotação. Worker, C2 e liberação chamam `compose_structural_levels`. C2 marca `structure_target`. `market_defer.py` guarda o preço estrutural e não reprecifica legado com percentual.
- Contrato de carga em `src/original.py`: a tupla do exit, linha 14, passa a exigir `atr_of`.
- Não há contrato cross-repo.

## Assumido

Só isto segue sem a sua confirmação, e **não autoriza mudar o código nesta sprint**:

- O período `1mo` (cerca de 147 barras) pode ser curto para o pivô 24. A cobertura da N97.6 é a evidência. `3mo` já existe em `RANGES`. Esta sprint não troca o `period`.
- O teto de 60 segundos do sinal externo pode ser curto para espera na fila mais a busca de 10 segundos. A N97.5 mede a idade e o tempo que resta, com relógio fixo, e recusa antes da busca se já venceu. Esta sprint não sobe o teto.

O resto está travado: pivô 24 só quando salvo, K vazio até você gravar, `or-mid`, campo Stop (%) oculto, sinal sem stop usa a estrutura, stop na faixa do modelo é recusado, fila atrás do interruptor que nasce desligado, HMAC antes da fila, `signal_id` e `sent_at_utc` estáveis na reassinatura.

---

```json
[
  {
    "id": "N97.0",
    "title": "Confirmar a main e registrar o reuso",
    "size": "P",
    "status": "pending",
    "depends_on": [],
    "plan": "Registrar SHA da main 5e46098 e do vendor 3d0f4ef, conferir o inventário, não subir o pino. O pai faz o merge de origin/main."
  },
  {
    "id": "N97.1",
    "title": "Guardar máxima e mínima e calcular o swing com parâmetros explícitos",
    "size": "M",
    "status": "pending",
    "depends_on": ["N97.0"],
    "plan": "Única edição de structural_levels.py: swing, alvo, cobertura e folga com ATR recebido. bars_for ao lado de closes_for, com mapeamento de cripto. Sem default 24."
  },
  {
    "id": "N97.2",
    "title": "Tirar o percentual da previsão e mostrar o motivo",
    "size": "M",
    "status": "pending",
    "depends_on": ["N97.1"],
    "plan": "Previsão não lê stop_pct. O input, o hint e o form.stop_pct do script somem. Motivo em toda linha sem ticket."
  },
  {
    "id": "N97.3",
    "title": "Entregar o preço estrutural ao cálculo existente",
    "size": "M",
    "status": "pending",
    "depends_on": ["N97.2"],
    "plan": "compose_structural_levels único. scan chama bars_for uma vez e deriva o fechamento. Assinatura de ticket_levels_for_side permanece. atr_of na tupla. Chaves structure_* na lista branca. levels_source structure_1h. Interruptor nasce false."
  },
  {
    "id": "N97.4",
    "title": "Ligar a abertura ao meio da faixa",
    "size": "M",
    "status": "pending",
    "depends_on": ["N97.3"],
    "plan": "or-mid. Entrada = confirmation_close. Validade só com sessão e bloqueios já gravados, sem minuto novo. Venda em short_size. Fila no interruptor."
  },
  {
    "id": "N97.5",
    "title": "Filtrar o sinal externo pela estrutura de 1 hora",
    "size": "M",
    "status": "pending",
    "depends_on": ["N97.3"],
    "plan": "HMAC do corpo incompleto antes da fila. Worker confere o HMAC e a idade no sent_at_utc original, conserva signal_id, não renova o carimbo e não sobe o teto de 60s. Importa compose_structural_levels. Teste N93 linhas 88 e 163. Liberação não reprecifica com percentual."
  },
  {
    "id": "N97.6",
    "title": "Medir a cobertura em barras fixas sem ordem",
    "size": "M",
    "status": "pending",
    "depends_on": ["N97.1"],
    "plan": "Só testes da cobertura já escrita na N97.1, pivô 24 na fixture. Não edita structural_levels.py nem troca 1mo por 3mo."
  }
]
```
