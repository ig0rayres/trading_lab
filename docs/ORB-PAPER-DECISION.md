# Promoção do `orb` a paper limitado (N98.12 / N99.8)

Autorização do operador: **2026-12-14**, no pacote N99, com este desenho:

1. `orb` sai de `NEVER_PAPER_KEYS`;
2. a fase padrão de instalação nova passa a ser `paper_limited`;
3. os tickets ORB saem com `strategy_key='orb'`, e não mais `signal_copy`;
4. a fase em produção só muda quando o operador roda o comando abaixo;
5. o envio real continua atrás das chaves PAPER_*, que seguem desligadas.

`mean_reversion` continua NEVER_PAPER. `LIVE_TRADING_ENABLED` continua false. Este documento não é evidência de fill nem de desempenho.

## Histórico que pesa contra

`docs/REQUIREMENTS.md` registra que o ORB 1R e 2R teve média R e profit factor negativos no replay, sem edge intraday validado. A promoção é decisão do operador, tomada sabendo disso. Paper limitado serve para observar o comportamento real com risco de laboratório. Não confirma edge.

## O que mudou no código (N99.14)

| Peça | Antes | Depois |
|------|-------|--------|
| `strategy_catalog.NEVER_PAPER_KEYS` | `orb`, `mean_reversion` | `mean_reversion` |
| `strategy_catalog.DEFAULT_PHASE_BY_KEY['orb']` | `shadow` | `paper_limited` (só em banco novo; `ensure_strategy_defaults` não altera linha existente) |
| Tickets TimesFM com níveis ORB (`levels_source='orb_upstream'`) | `strategy_key='signal_copy'` | `strategy_key='orb'` (`timesfm_scan.ticket_strategy_key`, ticket automático e manual) |
| Critérios ao vivo da linha ORB (`timesfm_criteria`) | avaliados como `signal_copy` | avaliados como `orb` |
| PATCH do painel `/api/strategies/orb` para fase paper | 422 `STRATEGY_PAPER_FORBIDDEN` | aceito, com auditoria em `trigger_changes` |

Efeito em produção logo após o deploy: com a linha `orb` ainda `shadow`, os tickets ORB passam a ser recusados no Gate B com `STRATEGY_PHASE_BLOCKED`. Antes eles seguiam como `signal_copy`. É intencional: a fase do `orb` passa a decidir.

## Passo do operador em produção (depois do deploy)

Conferir a fase atual:

```sql
SELECT strategy_key, phase, updated_at FROM strategy_states WHERE strategy_key = 'orb' AND deleted_at IS NULL;
```

Promover:

```sql
UPDATE strategy_states SET phase = 'paper_limited', updated_at = now() WHERE strategy_key = 'orb' AND deleted_at IS NULL;
```

Alternativa com trilha de auditoria: no painel, `PATCH /api/strategies/orb` com `{"phase": "paper_limited"}` (sessão de operador). O painel grava a mudança em `trigger_changes`, coisa que o SQL direto não faz.

## Rollback

Fase (imediato, sem deploy):

```sql
UPDATE strategy_states SET phase = 'shadow', updated_at = now() WHERE strategy_key = 'orb' AND deleted_at IS NULL;
```

Código (exige novo deploy): devolver `orb` a `NEVER_PAPER_KEYS` e `DEFAULT_PHASE_BY_KEY['orb']` a `shadow` em `src/strategy_catalog.py`. Para os tickets ORB voltarem a sair como `signal_copy`, `timesfm_scan.ticket_strategy_key` passa a devolver sempre `signal_copy`.

## Validação

No repositório, rodado na frente `feat/zigzag-structure`, sem rede:

- `tests/test_strategy_catalog.py`: `test_orb_paper_limited_allowed`, `test_orb_shadow_blocked`, `test_mean_reversion_never_paper_even_if_phase_paper`
- `tests/test_gate_b_risk.py`: `test_orb_paper_limited_passes_strategy_gate`, `test_orb_shadow_blocked`, `test_mean_reversion_not_paper`
- `tests/test_n97_4_orb_or_mid_ticket.py::N9914OrbTicketStrategyKeyTests`: ticket ORB com `strategy_key='orb'`; ticket estrutural continua `signal_copy`
- `tests/test_panel_triggers.py`: PATCH do `orb` passa a validação; `mean_reversion` continua 422
- `tests/test_n99_long_short_symmetry.py::test_orb_compose_and_strategy_key`: compra e venda ORB com bracket válido

Em produção, depois do comando:

1. A consulta acima mostra `phase = 'paper_limited'`.
2. O próximo ticket ORB no ledger aparece com `strategy_key = 'orb'` e sem `STRATEGY_PHASE_BLOCKED`.
3. Com PAPER_* desligados, o resultado esperado é fila ou preview com `orders_sent = 0`. HTTP 200, `QUEUED` ou `PAPER_GATEWAY_QUEUE_ONLY` não são fill.
4. Só um fill confirmado no ledger Alpaca paper conta como execução, e isso depende de você ligar as chaves PAPER_* em decisão separada.

## Não verificado

- Fase atual do `orb` no banco de produção (o agente não tem acesso).
- Se o `shorting_enabled` da conta Alpaca paper está ligado; vendas ORB sem ele são recusadas (`SHORTING_DISABLED`).
