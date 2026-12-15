# N101.11 — Diagnóstico: ordem `queued_intent` sem `broker_order_id`

Explica o caminho em `src/paper_gateway_queue.py` após Gate B aprovar. O ambiente do dia **2026-11-01** **não** está no git; não se afirma por que as flags estavam naquele dia. Esta sprint **não** apaga, expira nem limpa linhas antigas.

## Evidência do operador (2026-12-15)

- Uma linha **AAPL**, estratégia `signal_copy`, status **`queued_intent`**, `broker_order_id` **null**, sinal datado de **2026-11-01**.
- Outras execuções do dia foram recusadas no Gate B (AMD `CASH`, PNC `DAILY_LOSS`) — caminho diferente de “aprovado mas não enviado”.

## Fluxo após Gate B (`process_after_gate_b`)

1. Se `decision != paper_allowed` → retorno `BLOCKED` com código de risco; opcionalmente grava rejeição no ledger.
2. Se aprovado → `queue_intent` monta preview (`QUEUED`, `PAPER_GATEWAY_QUEUE_ONLY`, `orders_sent: 0`).
3. `persist_intent` / `persist_risk_decision` pode inserir em `paper_orders` com `status: queued_intent` e **`broker_order_id: None`**.
4. Só então o código consulta **`broker_auto_allowed(env)`**.

Se **`broker_auto_allowed`** for falso, a função **retorna o dict `queued`** e **não** chama a corretora (`paper_run`). A linha no banco permanece `queued_intent` sem ID de broker.

Se for verdadeiro, segue checagens (`demo_send_allowed`, mercado demo, etc.). Falha em `demo_operation_off` devolve **`BLOCKED`** com motivo `DEMO_OPERATION_OFF` — **não** é o mesmo que `queued_intent`.

## As três variáveis de envio automático (`broker_auto_allowed`)

Todas precisam ser verdadeiras ao mesmo tempo:

| Variável | Exigência |
|----------|-----------|
| `PAPER_SIGNAL_AUTO_ENABLED` | string `true` (case insensitive) |
| `PAPER_EXECUTION_ENABLED` | string `true` |
| `PAPER_SIGNAL_ACCOUNT_ACK` | exatamente `I_AUTHORIZE_ALPACA_PAPER_ONLY` |

Sem esse triplo acordo, a intenção é **gravada** e o envio Alpaca **não** ocorre — cenário compatível com AAPL parada na fila.

## O que a sprint não decide

- **TTL**, job de limpeza, `DELETE` ou expiração de `queued_intent` antigo: item aberto no plano N101; decisão do operador em outra conversa.
- N101.13 mostrará a linha no funil como enfileirada sem envio (`broker_order_id` vazio).

## Conclusão

1. `queued_intent` com `broker_order_id` null é o desenho atual quando Gate B passa, o ledger registra a intenção, e o envio automático **não** está autorizado pelas três variáveis (ou o processo parou antes de `paper_run`).
2. A AAPL de **2026-11-01** permanece no histórico; confirmar hoje se o triplo de flags está ligado só explica ordens **futuras** — para esta linha, ou você reprocessa manualmente com política explícita, ou define regra de idade para expirar fora desta sprint.