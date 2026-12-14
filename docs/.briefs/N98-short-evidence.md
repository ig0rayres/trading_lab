# N98.7 — Evidência de short no paper path (read-only)

**Branch:** `feat/zigzag-structure`  
**Aceite (ROADMAP N98.7):** contagem de fills de short no ledger + `shorting_enabled` do snapshot da conta paper; se inacessível, declarar.

## Caminhos de ledger que o código grava (defaults)

| Artefato | Caminho default |
|----------|-----------------|
| Runner / fila paper | `/app/reports/paper/signal-orders.jsonl` (`src/signal_paper_runner.py:31`, `src/paper_gateway_queue.py:298`) |
| Gateway news-first | `/app/reports/paper/submissions.jsonl` (`src/paper_gateway.py:23`) |
| Overlay painel | `{DASHBOARD_ROOT}/paper/signal-orders.jsonl` e `{DASHBOARD_ROOT}/reports/paper/signal-orders.jsonl` (`src/panel_ops_data.py:393`) |
| Shadow intents | `/app/reports/paper/v4-local-intents.jsonl` (`src/v4_shadow_broker.py:100`) |
| Shadow outcomes | `/app/reports/shadow/v4-outcomes.jsonl` (`src/v4_shadow_audit.py:128`) |
| Fill journal (CLI) | `--journal` (ex. doc: `/app/reports/fill-observations.json`, `V4_FILL_JOURNAL.md`) |
| Postgres ledger | `LEDGER_DATABASE_URL` → `paper_orders`, etc. (`src/ledger_store.py`, `src/paper_gateway_queue.py`) |
| Fill tracking | `src/paper_fill_cycle.py` → `status == 'filled'` / `TRACKED_FILLED` |

## Existência local (este ambiente)

| Caminho | Existe? |
|---------|---------|
| `/app/reports` | **não** |
| `repo/reports/paper/signal-orders.jsonl` | **não** (só `repo/reports/synthetic_smoke/*`) |
| `repo/**/signal-orders.jsonl` | **não** |
| Postgres `paper_orders` | **não consultado** (sem `LEDGER_DATABASE_URL` local; credencial não lida) |

**Contagem sell/buy fills no ledger:** **não aplicável** — nenhum `signal-orders.jsonl` nem journal de fills presente no disco local.  
Critério de fill em `signal-orders.jsonl`: linhas `SUBMITTED` trazem `broker_status` do POST (ex. `new`/`accepted`), não prova fill; fills operacionais passam por `paper_fill_cycle` / reconcile / `v4_fill_journal`.

## NOT VERIFIED

- Ledger de produção em `/app/reports/paper/signal-orders.jsonl` e demais paths acima no host EasyPanel.
- Snapshot Alpaca paper `/v2/account` → campo `shorting_enabled` (sem chamada a broker neste ambiente; chaves não lidas).
- Banco Postgres de produção (`paper_orders` com `side='short'` e status de fill).

## Habilitação de short no código (requisitos, não estado da conta)

| Etapa | Requisito para `side=sell` US equity |
|-------|--------------------------------------|
| `signal_copy.validate` | `side in (buy, sell)`, geometria short `stop > entry > target` (`src/signal_copy.py:110-116`) |
| `paper_gateway.ticket_gate` / `account_gate` | `asset_class=us_equity`; sell exige `account['shorting_enabled'] is True` senão `SHORTING_DISABLED` (`src/paper_gateway.py:184-187`) |
| `paper_audit.short_sell_asset_block` | GET `/v2/assets/{symbol}`; `shortable` e `easy_to_borrow` (`src/paper_audit.py:57-84`) |
| `paper_gateway_queue` (sell branch) | `short_sell_asset_block` antes de `paper_run` (`src/paper_gateway_queue.py:287-297`) |
| `signal_paper_runner.run` | idem + gates `PAPER_SIGNAL_AUTO_ENABLED`, `PAPER_EXECUTION_ENABLED`, ack paper (`src/signal_paper_runner.py:277-337`); **não** checa `shorting_enabled` em `risk_check` |
| Env auxiliar | `PAPER_SHORT_ENABLED` default `true` só afeta flag de auditoria `SHORT_POSITION_FOUND` (`src/paper_audit.py:109-113`) |

Execução paper permanece off por default (`PAPER_*_ENABLED` false).

## Testes / docs que mencionam short ou fill

| Claim | Ledger? |
|-------|---------|
| ROADMAP Onda N98: «Sem evidência de fill de short» | N/A (meta) |
| `docs/ISSUES.md`: evidência MSFT **buy**, status **new**, filled 0 | Cita jsonl em `/app/reports` — **não verificado aqui** |
| `tests/test_v4_realized_ledger.py` `test_short_open_then_cover` | Fixture sintética, não `signal-orders.jsonl` |
| `tests/test_signal_paper_runner.py` short → BLOCKED ou NOT_SHORTABLE | Temp ledger em tmp; sem fill |
| `docs/.briefs/N91-SP500-LONGSHORT-24H.plan.md` «Sem fill inventado» | Plano, não evidência operacional |

Nenhum teste/doc no repositório afirma fill de short com linha verificável em ledger local.

## Tabela de evidência

| Item | Fonte | Verificado? |
|------|-------|-------------|
| Paths default do ledger paper | `signal_paper_runner.py:31`, `paper_gateway.py:23`, `panel_ops_data.py:393` | sim (código) |
| Ledger local sell fills | arquivo ausente | **não** |
| Ledger local buy fills | arquivo ausente | **não** |
| Short permitido em `signal_copy` US | `signal_copy.py:82-116` | sim |
| Short exige `shorting_enabled` (gateway direto) | `paper_gateway.py:184-187` | sim |
| Short exige ativo shortable+ETB | `paper_audit.py:76-84` | sim |
| Fila paper checa shortable antes do POST | `paper_gateway_queue.py:287-297` | sim |
| `shorting_enabled` conta paper live | `/v2/account` | **não** |
| Fill histórico short em produção | `/app/reports` / Postgres | **não** |