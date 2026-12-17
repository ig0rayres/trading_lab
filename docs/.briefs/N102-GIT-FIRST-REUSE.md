# N102 — Git First e inventário de reuso

Registro lido no worktree `signals-fx-value` (branch `front/signals-fx-value`) em **2026-12-17**, antes de alterações em `src/` nesta sprint.

## Commits verificados

| Referência | SHA |
|------------|-----|
| `git rev-parse HEAD` na frente | `cf46408f4f3fe67c38a2698bf1ad4c0be7103923` |
| `origin/main` (base após merge N101) | `d90470a39dfb6dbd4e415da618731629cfae8079` |
| Checkout vendor (`/home/igor/cursor/trading-lab/vendor/day-trader-skill`) | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| Constante `UPSTREAM_VENDOR_PIN` em `src/strategy_catalog.py` | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |

O pin local bate com o gravado no repositório. **Git First remoto verificado** em 2026-12-17: `git ls-remote https://github.com/Jakeschincariol/day-trader-skill.git refs/heads/main` devolveu `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, igual ao pin (conferência anterior em 2026-12-15 já constava no plano).

O vendor é somente leitura nesta frente. Não editar arquivos em `/home/igor/cursor/trading-lab/vendor/day-trader-skill`.

## Risco continua no upstream

As regras de tamanho, caixa e perda **não** são reimplementadas em `src/`. O portão monta o dicionário e chama `risk.check` do módulo upstream `trader-risk/check.py`, carregado por `src/original.py` via `load_original().risk`. A sprint N102 pode mudar **quais números** entram nesse dicionário (limites em dólar versus real, ausência de câmbio válido), mas não substitui a lógica de `check.py` no pin acima.

## Estado do código na linha de base (antes do patch N102)

| Tópico | Onde | Comportamento hoje |
|--------|------|-------------------|
| Carga upstream | `src/original.py` `SCRIPTS` | Entry, exit, risk, budget e scanner. **Não** carrega `trader-analyst` nesta sprint. |
| Analyst / SEC | Sprint **N103** | Quem passa a carregar `trader-analyst/facts.py` é a N103 (`load_analyst` ao lado de `load_original`, sem colocar analyst em `SCRIPTS`). Não copiar `facts.py` para `src/`. |
| Limites US paper | `src/risk_control_flags.py` `us_paper_limits` | Converte centavos de **real** (`capital_cents`, `max_*_cents`, …) para dólar dividindo pela taxa (`_brl_cents_to_usd`). |
| Auditoria paper | `src/paper_audit.py` `validate_env` | Exige `USD_BRL_REFERENCE` explícita; mensagem *explicit BRL per USD, not fetched or guessed* — não busca câmbio na rede. |
| Gráfico de ação | `src/v4_equity_feed.py` `parse_chart` / `_chart_result_meta` | Aceita só `instrumentType` `EQUITY` ou `ETF`; caso contrário `UNSUPPORTED_INSTRUMENT`. |
| Taxa implícita 5 | `src/operation_params.py` | Vários caminhos usam `USD_BRL_REFERENCE` com default `'5'` quando a variável está vazia (corrigido em N102.2). |

`LIVE_TRADING_ENABLED` permanece **false**; esta sprint não habilita ordem real nem host de corretora live.

## Inventário do que será reusado (N102)

| Capacidade | Onde está | Decisão nesta sprint |
|------------|-----------|----------------------|
| Coleta nativa e snapshot | `src/native_strategy_scan.py` `persist_opportunities_snapshot`, `_persist_status` | Estender com `rejections`. Não criar outro scanner. |
| Motivo no ticket | `build_ta_barato_ticket`, `build_mean_reversion_ticket`, `build_momentum_ticket` | Só ler `reason` quando `ok` é falso. Não mudar regra de entrada. |
| Quadro nativo no painel | `src/panel_ops_data.py` `load_native_board`; `src/panel_ops_html.py` `_n101_native_board_html` | Estender chaves `native_board` e HTML. |
| Estrutura vazia | `src/operation_params.py` `DEFAULT_SETTINGS`; `src/structural_levels.py` `STRUCTURE_PARAMS_UNSET` | Avisar no painel. Não preencher padrão. |
| Centavos e vista US (N101) | `src/risk_control_flags.py` `us_paper_limits`, `brl_from_cents` | Vista americana deixa de dividir centavos de real; B3 continua em `brl_from_cents`. |
| Gravação auditada de gatilhos | `src/v4_web_dashboard.py` `apply_trigger_patch` | Reusar; chaves `*_usd` passam a gravar centavos de **dólar** (`us_*_cents`), sem taxa. |
| Cliente Yahoo existente | `src/v4_equity_feed.py` `ENDPOINT`, `_fetch_yahoo_chart_json` | Nova função para `USDBRL=X` only; `parse_chart` de ação inalterado. |
| Faixa do câmbio | `src/paper_audit.py` `validate_env` (2 a 12) | Reusar faixa; permitir busca pública quando variável vazia (decisão 2026-12-17). |
| Ledger / migration | `src/ledger_migrate.py`, `migrations/003_*` | Migration `004_us_limits`, estilo 003, sem `UPDATE` de backfill. |
| Checagem upstream | `trader-risk/check.py` via `src/original.py` | Não reimplementar; portão só muda o dicionário passado. |
| Ponte upstream | `src/original.py` | `reuse_as: call`; conferência `rg "trader-risk" src/original.py`. |
| Pin do vendor | `src/strategy_catalog.py` `UPSTREAM_VENDOR_PIN` | Manter pin; conferência `rg "UPSTREAM_VENDOR_PIN" src/strategy_catalog.py`. |

## Lacunas que justificam código (resumo do plano N102)

- Colunas `us_*_cents` em `control_flags` e leitura sem converter silenciosamente o real antigo.
- Snapshot nativo sem `rejections` quando o ticket volta `ok` falso.
- Cotação `USDBRL=X` buscada com faixa e validade; fim do default `5` sem variável.
- Painel mostrando motivos, estrutura vazia, moeda do limite e estado do câmbio.

Se o remoto do vendor ficar inacessível numa rodada futura, registrar **Git First remoto não verificado** e **parar** a implementação em `src/` até nova conferência.