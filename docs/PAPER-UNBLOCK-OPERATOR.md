# Roteiro do operador — desbloqueio paper (Sprint N101)

Este documento lista **somente o que você faz** no EasyPanel, na Alpaca, na Collective2, no TradingView e no painel. O código desta sprint **não** liga conta real, **não** apaga histórico antigo no ledger e **não** define números de critério ou taxa por você. Mantenha **`LIVE_TRADING_ENABLED=false`** em todos os serviços; não habilite ordens com dinheiro real.

Depois de cada passo, confira na **Central** (e nas páginas citadas) se o painel reflete a mudança. Faça login com a senha que você configurou; o cookie de sessão continua sendo o valor de `DASHBOARD_OPERATOR_SESSION` (não é a senha do formulário).

---

## 1. Senha do painel (`trading-lab` no EasyPanel)

1. No serviço **trading-lab**, defina **`DASHBOARD_OPERATOR_PASSWORD`** com a senha que você escolheu para o login do painel. Ela é obrigatória: sem ela (ou vazia), o login fica indisponível.
2. Mantenha **`DASHBOARD_OPERATOR_SESSION`** como já está hoje — é o valor gravado no cookie `trading_lab_session` após login correto. Não troque sem combinar, senão todos precisam entrar de novo.
3. *(Opcional)* Se quiser **bloqueio após tentativas erradas**, defina **as duas** variáveis, com inteiros positivos:
   - `DASHBOARD_LOGIN_MAX_ATTEMPTS`
   - `DASHBOARD_LOGIN_LOCKOUT_SEC`  
   Se faltar uma delas, a senha continua obrigatória, mas o bloqueio fica **desligado**.

**Como confirmar no painel**

- Abra `/login`, use senha **errada**: a página volta ao login **sem** gravar cookie; não deve aparecer a frase antiga de “qualquer senha não vazia”.
- Use senha **certa**: você entra na Central com o selo de paper / live desligado.
- Se removeu `DASHBOARD_OPERATOR_PASSWORD` de propósito (teste): o login responde como indisponível (503), não aceita senha fictícia.

---

## 2. Taxa dólar–real (`USD_BRL_REFERENCE`)

1. No serviço **trading-lab**, mantenha **`USD_BRL_REFERENCE`** definida com a **mesma taxa de referência que você já usa** nas conversões desta instalação (não há número padrão neste roteiro).
2. Sem rede ou sem variável válida, o painel não consegue converter limites em dólar para o que a Central grava.

**Como confirmar no painel**

- Na **Central**, o bloco de limites em **dólar** deve estar **habilitado** para edição e gravação (não a mensagem de que falta taxa).
- Se a taxa estiver ausente ou inválida, os campos em dólar ficam visíveis porém **desabilitados**, com aviso de taxa não configurada; o save em dólar é recusado.
- Na prontidão / limites, `fx_configured` deve refletir taxa ok (patrimônio e tetos em dólar preenchidos quando houver auditoria paper).

**Lista nativa e envio:** se no quadro nativo aparecerem itens em `skipped` com motivo **`FX_MISSING`**, a taxa no ambiente do worker que enfileira ainda está faltando ou inválida — corrija no mesmo serviço onde esse processo roda (em geral **trading-lab**).

---

## 3. Critérios mínimo do TimesFM (página **Análise Google**)

1. Entre no painel e abra **Análise Google** no menu.
2. No formulário de critérios do TimesFM, grave o **mínimo de critérios** **somente se** você quiser ligar a **fila automática** do TimesFM.  
   - Campo **vazio** = fila automática **desligada** (regra já vigente; esta sprint não sugere número).
   - Com número gravado = fila automática pode enfileirar sugestões que atingirem esse mínimo (pesquisa continua **sem** autorizar ordem real).

**Como confirmar no painel**

- Na **Central**, em **prontidão paper**, deve aparecer que a fila automática do TimesFM está **desligada porque o mínimo está vazio** — ou, após você gravar um mínimo, que o mínimo está **definido** (sem a frase de fila desligada por vazio).
- Em **Análise Google**, o valor salvo bate com o que você gravou.
- Sugestões do dia podem continuar visíveis como **não elegíveis** para fila enquanto o mínimo estiver vazio; isso é esperado, não bug de fórmula.

**Nota:** tickets das **estratégias nativas** (momentum, Tá Barato, reversão) **não** passam por esse mínimo; eles seguem fase, Gate B e risco.

---

## 4. Venda americana (short) na conta **paper** Alpaca

1. No site da **Alpaca**, na conta **paper** que esta instalação usa, confira se **shorting** / venda a descoberto está **habilitado** para equities US.
2. O laço do **trading-lab** só **relê** a API na auditoria `paper-audit` (após deploy da sprint, isso roda nas voltas do supervisor de saúde). O código **não** liga short na corretora por você.

**Como confirmar no painel**

- Na **Central**, linha **Venda US**: deve mostrar **sim** ou **não (auditoria gravada)** conforme `account_shorting_enabled` no último snapshot.
- Ao lado, **`paper_audit_timestamp_utc`** deve ser **recente** (não uma data congelada de deploy antigo). Se a hora não avança, o laço ainda não está regravando auditoria no ambiente — verifique deploy e processo ops antes de culpar a conta.
- Se após snapshots **frescos** continuar **não**, o problema é permissão na Alpaca paper, não limiar de estratégia no git.

---

## 5. Webhook, serviço `trading-lab-webhook` e TradingView

### 5.1 Sonda no `trading-lab`

1. No serviço **trading-lab**, defina **`WEBHOOK_HEALTH_URL`** apontando para o **endpoint de saúde** do webhook que **você já opera** (serviço separado abaixo). Use a URL real do seu ambiente; **não** copie URL de exemplo deste documento.
2. A variável é só um **GET de saúde** feito pelo `trading-lab`; não substitui o serviço webhook.

### 5.2 Serviço webhook no EasyPanel

1. Confirme que o serviço **`trading-lab-webhook`** está **rodando**, acessível na rede que o TradingView alcança, e gravando no **mesmo ledger Postgres** que o painel lê (`signal_events`).

### 5.3 Alertas TradingView

1. Na **sua conta TradingView**, revise os alertas que deveriam enviar sinal para esta instalação: alerta **ativo**, URL do webhook correta, alerta **não expirado**.

**Como confirmar no painel**

- Na **Central**, bloco **saúde de plataforma**: o webhook não deve ficar em **skipped** com detalhe **`WEBHOOK_HEALTH_URL unset`**. Com URL configurada, o status deve ser OK, degraded ou down conforme a resposta HTTP (isso indica se a sonda alcançou o endpoint).
- O mesmo bloco (ou prontidão) mostra **`last_tradingview_received_at`**: após um alerta de teste bem-sucedido, a data deve ser **mais nova** que o silêncio antigo (ex.: parado desde 2026-11-01). Se a sonda estiver OK mas a data não muda, o gargalo é **TradingView → webhook → insert no ledger**, não o texto desta sprint.

---

## 6. Collective2 — chave e HTTP 403 em ordens ativas

**Contexto:** com **`C2_API4_KEY`** presente no **trading-lab**, o laço ainda pode registrar nota **`C2_API_HTTP_403`** no caminho **`/Strategies/GetStrategyActiveOrders`**. Chave vazia geraria outro aviso; 403 costuma ser **permissão da chave** ou do endpoint, não “falta de id aprovado no painel”.

1. No painel da **Collective2** (conta da API), abra as permissões da chave associada a **`C2_API4_KEY`** no EasyPanel (não cole a chave neste doc nem no chat).
2. Garanta que a chave pode chamar leitura de **ordens ativas** / endpoint equivalente a **`GetStrategyActiveOrders`** para as estratégias já **aprovadas para cópia paper** nesta instalação:
   - **114146885**
   - **148311109**
3. No **painel Trading Lab**, confira em **Sinais / cópia / Collective2** (conforme seu mapa) que esses ids continuam **aprovados** no livro — a sprint não auto-aprova id novo.

**Como confirmar no painel**

- O status ou nota do laço demo **não** deve permanecer **`C2_API_HTTP_403 /Strategies/GetStrategyActiveOrders`** após permissão correta e algumas voltas do feed (intervalo típico ~2 min, conforme env).
- Se a nota mudar para **`C2_API4_KEY_missing`**, a chave sumiu do ambiente — volte ao EasyPanel, não à Collective2.
- **Cópia paper** continua só para ids aprovados; HTTP 200 na leitura **não** envia ordem sozinha (`LIVE_TRADING_ENABLED` false).

---

## 7. Decisão sobre AAPL em `queued_intent` (2026-11-01)

**Contexto:** há linha **AAPL**, estratégia `signal_copy`, status **`queued_intent`**, **`broker_order_id` vazio**, sinal de **2026-11-01**. Gate B aprovou, o ledger registrou intenção, e o envio automático à Alpaca **não** ocorreu (por política de envio ou processo parado antes da corretora). **Esta sprint não apaga, não expira e não reprocessa** essa linha.

**O que você decide (fora deste patch)**

1. **Manter como histórico** — deixa a linha no funil como evidência de “aprovado, não enviado”.
2. **Política de idade / limpeza** — se quiser expirar `queued_intent` antigo, defina regra de TTL em **outra conversa/sprint**; não há botão nesta entrega.
3. **Ordens futuras (opcional)** — envio automático paper só ocorre se **as três** variáveis no **trading-lab** forem verdadeiras ao mesmo tempo:
   - `PAPER_SIGNAL_AUTO_ENABLED=true`
   - `PAPER_EXECUTION_ENABLED=true`
   - `PAPER_SIGNAL_ACCOUNT_ACK` exatamente `I_AUTHORIZE_ALPACA_PAPER_ONLY`  
   Isso explica filas **novas**; **não** reenvia sozinho a AAPL de 2026-11-01.

**Como confirmar no painel**

- Na **Central**, funil de validação ou bloco de fila: a linha **AAPL** aparece como **enfileirada** / `queued_intent` **sem** id de corretora.
- O aviso **`queued_intent ≠ fill`** permanece; live desligado.
- Após ligar o triplo de flags (se for sua decisão), monitore **novos** sinais — a linha antiga só muda se você reprocessar ou limpar com política explícita ainda não implementada aqui.

---

## 8. Checklist rápido pós-deploy N101

| Item | Onde você age | O que olhar no painel |
|------|----------------|------------------------|
| Senha | EasyPanel `trading-lab` | Login exige senha certa; sem frase de protótipo |
| Taxa | `USD_BRL_REFERENCE` | Limites em USD editáveis; sem `FX_MISSING` nos nativos |
| Mínimo TimesFM | Análise Google | Prontidão: fila auto on/off coerente com vazio ou número |
| Short US | Alpaca paper | Venda US + hora da auditoria recente |
| Webhook | `WEBHOOK_HEALTH_URL` + serviço webhook + TV | Sonda não “unset”; último sinal TV atualiza após alerta |
| C2 | Permissões da chave nos ids 114146885 e 148311109 | Nota 403 some no caminho GetStrategyActiveOrders |
| AAPL fila | Decisão sua (TTL / manter) | Funil mostra queued sem broker id; sprint não apagou |

---

## O que esta sprint **não** pede que você faça

- Habilitar **`LIVE_TRADING_ENABLED`** ou qualquer host/chave de conta **live**.
- Colar chaves, senhas ou URLs reais em issues, commits ou prints públicos.
- Escolher um “mínimo padrão” de critérios TimesFM ou taxa USD/BRL no lugar do que você já usa.
- Esperar que o painel invente oportunidades nativas: lista vazia **sem** erros em `collect_errors` / `skipped` pode ser mercado sem setup, não falha automática de código.