# N101 — Git First e inventário de reuso

Registro lido no worktree `paper-unblock` (branch `front/paper-unblock`) antes de alterações em `src/` nesta sprint.

## Commits verificados localmente

| Referência | SHA |
|------------|-----|
| `git rev-parse HEAD` na frente | `154b86e7f773a178230ab8847469df3cfd067f04` |
| Checkout vendor `UPSTREAM_DIR` (`/home/igor/cursor/trading-lab/vendor/day-trader-skill`) | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| Constante `UPSTREAM_VENDOR_PIN` em `src/strategy_catalog.py` | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |

O pin local bate com o gravado no repositório. **Git First remoto verificado** em 2026-12-15: `git ls-remote https://github.com/Jakeschincariol/day-trader-skill.git refs/heads/main` devolveu `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, igual ao pin.

O vendor é somente leitura nesta frente; `trader-risk/check.py` não é copiado para `src/`.

## Checagem de risco no upstream

- `src/original.py` carrega o módulo upstream `trader-risk/check.py` (apelido `risk`) via `load_original().risk`.
- `src/gate_b_risk.py` — `evaluate_signed_signal` monta a ordem, chama `config_for_fx` e executa `risk.check` do upstream.
- Os códigos `CASH` e `DAILY_LOSS` vistos no painel vêm do texto de motivo do upstream: a primeira razão em `row['reasons']` é normalizada (`reason.split(':', 1)[0]` → maiúsculas e `_` no lugar de espaço). Assim, `cash:` no upstream vira `CASH` e `daily loss:` vira `DAILY_LOSS` (ver `trader-risk/check.py` no pin `3d0f4ef`).

## Inventário do que será reusado (N101)

| Componente | Papel | Decisão nesta sprint |
|------------|-------|----------------------|
| `src/original.py` | Ponte para `trader-risk` | Reusar chamada; não reimplementar `check.py` |
| `src/strategy_catalog.py` | `UPSTREAM_VENDOR_PIN` | Manter pin; não atualizar vendor sem checklist |
| `src/risk_control_flags.py` | `fetch_control_flags`, centavos em `control_flags` | Estender com `us_paper_limits` (N101.1) |
| `src/gate_b_risk.py` | `config_for_fx`, `evaluate_signed_signal` | Hoje `risk_pct` pode substituir `max_loss_per_trade_usd`; unificar vista (N101.2) |
| `src/operation_params.py` | `resolve_max_loss_usd`, leitura de equidade paper | Alinhar à mesma vista (N101.2) |
| `src/signal_paper_runner.py` | `_parallel_usd_limits` | Alinhar à mesma vista (N101.3) |
| `src/paper_gateway_queue.py` | `broker_auto_allowed`, `process_after_gate_b` | Documentar fila; comportamento de envio automático inalterado salvo diagnóstico |
| `src/paper_audit.py` | `audit` → `timestamp_utc`, `account_shorting_enabled` | Reusar comando `paper-audit`; laço ganha chamada em N101.7 |
| `src/panel_ops_data.py` | `load_paper_audit_snapshot`, `paper_readiness` | Estender bundle do painel (N101.5) |
| `src/platform_health.py` | `probe_webhook` | Manter; exibir no painel (N101.5 / N101.13) |
| `src/c2_signal_feed.py` | `ENDPOINT` `/Strategies/GetStrategyActiveOrders` | Acrescentar caminho na nota 403 (N101.10) |
| `src/native_strategy_scan.py` | Snapshots `intelligence/native_strategy_*.json` | Só leitura no painel; diagnóstico em N101.8 |
| `scripts/v4_ops_main.sh` | `_health_supervisor` | Incluir `paper-audit` por volta (N101.7) |
| `scripts/run.sh` | entrada `paper-audit` | Reusar |

## Lacunas que justificam código (resumo do plano)

- Vista única dos limites US paper em dólar (`us_paper_limits`).
- Login do painel exigindo `DASHBOARD_OPERATOR_PASSWORD` (N101.4).
- Supervisor de saúde sem regravação periódica de `paper-audit.json` (N101.7).

`LIVE_TRADING_ENABLED` permanece false; esta sprint não habilita ordem real.