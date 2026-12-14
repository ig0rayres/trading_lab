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
sprint_id: N99
planner: planejador-melhorias
status: plan_only
plan_only: true
titulo_humano: Um só pacote fecha o que está aberto
review: senior+qa
bom_ref: BOM-1, BOM-2, BOM-3, BOM-4
sprint_atual_unchanged: true
open_decision: []
operator_locked:
  - LIVE_TRADING_ENABLED permanece false
  - PAPER_* permanecem desligados no código; nenhum caminho novo de corretora
  - detector zigzag, M=2, K=1 já decididos; o código não inventa default
  - D1 janela 1 mês (2026-12-14); period='1mo' sem mudança
  - D2 defaults false; operador liga no painel após deploy (2026-12-14)
  - D3 orb autorizado a paper neste merge no desenho N99.14 (2026-12-14)
  - F-032 teto risk_pct 3% (2026-12-14)
  - F-035 lab.py momentum estrutural K=1 zigzag M=2 (2026-12-14)
  - CQ-004 incluso (2026-12-14)
  - escopo must-have + N99.6 + N99.9 (2026-12-14)
  - um implementador por vez nesta worktree
  - um branch, um pedido de revisão, um merge na principal no fim
---

# Pacote Mestre N99 — uma build, um deploy

> Rascunho `/pmo plan` 2026-12-14 · worktree `sinais-raw-path` · branch `feat/zigzag-structure` · `plan_only: true`
> **Não** define `sprint_atual`. EXECUTE espera o pai após revisão. Este rascunho **não** fabrica PASS de revisor.
> ID: **N99**. Tamanho: **grande**. Um pedido de revisão. Um merge na `main`. Um deploy EasyPanel `trading-lab`.
> `LIVE_TRADING_ENABLED` permanece false. Sem chave real, sem host live, sem ligar paper por código.
> Vendor pin documentado: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`. Não subir.
> `auditor_subagent_id: plan-only` — o pai dispara a revisão.
> Suíte: `.cursorsession` desta frente não declara `suite_anchor`. Sem aviso de contrato cross-repo.

## Classificação

Categoria **N**. Subtipo **melhoria** (dívida de checkboxes, findings e testes) com trechos **feature-sem-domínio** (`levels_source`, simetria short, teto 3%, promoção `orb`, momentum estrutural). Sem tabela nova, sem tela nova, sem serviço EasyPanel novo. Passo 2 pulado. Decisões do operador **travadas em 2026-12-14**.

```yaml
category: N
subtype: melhoria
confidence: alta
plan_only: true
sprint_atual_unchanged: true
sprint_size: large
one_pr: true
one_merge_to_main: true
one_deploy: trading-lab
live_trading: false
vendor_pin: 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
origin_main_cited: 89b739d
git_verified_this_turn: false
implementers_in_worktree: 1
```

> Status: planejada
> titulo_humano: Um só pacote fecha o que está aberto
> plan_only: true (não define sprint_atual)

### Em uma frase

Tudo que ainda está em aberto no laboratório entra num único pacote: o que já foi feito é carimbado, o que dá para codificar fecha, e o que depende de você ou de fora fica escrito — um merge, um deploy.

### O que muda para você

- Acabam as entregas picadas: um único pedido de revisão e um único merge na principal no fim.
- Caixinhas velhas no plano são marcadas com evidência, sem reimplementar o que já está no ar.
- Compra e venda passam a ter a mesma prova automática; o que cada conta demo faz com venda fica testado sem rede.
- O rompimento da abertura pode ir a paper no código; você roda o SQL depois do deploy. Os envios reais continuam atrás das chaves PAPER_*, que nascem desligadas.
- Risco percentual no máximo 3%. Momentum da pesquisa usa fundo e topo, não 0,75%. Depois do deploy você liga os dois interruptores no painel.

| nº | Entrega | Como você confere |
|----|---------|-------------------|
| 1 | Plano velho carimbado | Abrir o roadmap e ver as sprints já no ar com caixinha marcada e o motivo ao lado |
| 2 | Venda e compra com a mesma regra | Pedir a bateria: o mesmo recorte vale nos seis caminhos; o que faltar aparece como lacuna, não como silêncio |
| 3 | Venda nas contas demo, sem rede | Pedir o teste que manda vender em cada adaptador de demonstração e mostra o que acontece |
| 4 | Rompimento da abertura no paper | Pedir o teste: fase paper limitado aceita; sombra recusa; o ticket traz a chave orb; reversão média continua recusada |
| 5 | Um merge, um deploy | Um pedido de revisão na principal; depois do merge, rebuild, SQL da fase, e ligar os dois interruptores no painel |

Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Depende de | Aceite |
|--------|---------|--------|------------|--------|
| [ ] | P | N99.0 Registrar a base e o reuso | — | SHA da `main` e do vendor (`3d0f4ef`); reuso sem reescrever trader-* |
| [ ] | P | N99.1 Carimbar o que já está entregue | N99.0 | Só balde A; janela D1 da N98 = «1 mês, confirmado» |
| [ ] | M | N99.12 Recusar risco percentual acima de 3 | N99.0 | `risk_pct` > 3 recusado; F-032 fecha |
| [ ] | M | N99.2 Recusar venda sem permissão de short no corredor | N99.0 | F-034; sem ligar paper |
| [ ] | M | N99.3 Declarar a origem dos níveis no Prodígio e no News First | N99.0 | F-033; sem stop percentual novo |
| [ ] | M | N99.14 Promover o rompimento da abertura a paper no catálogo | N99.0 | `orb` fora de NEVER_PAPER; ticket `strategy_key=orb`; `mean_reversion` intacto |
| [ ] | M | N99.13 Trocar o stop percentual do momentum da pesquisa | N99.0 | zigzag M=2 + K=1; F-035 fecha |
| [ ] | P | N99.6 Filtrar origens TradingView quando a fonte existe | N99.0 | CQ-003 |
| [ ] | M | N99.9 Gravar a espera de atualizar candidatos | N99.6 | CQ-004 incluso |
| [ ] | M | N99.5 Mostrar o que cada adaptador demo faz com venda | N99.0 | N98.10 |
| [ ] | M | N99.4 Provar simetria de compra e venda em cada caminho | N99.2, N99.3, N99.14 | N98.9 |
| [ ] | P | N99.15 Provar a fila estrutural com os interruptores ligados | N99.4 | temp root enfileira; `orders_sent=0`; defaults false |
| [ ] | P | N99.7 Fechar o diagnóstico das ordens nativas | N99.14 | N98.11; DB NOT VERIFIED |
| [ ] | P | N99.8 Documentar a promoção do rompimento da abertura | N99.14, N99.7, N99.4 | dossiê + SQL; N98.12 |
| [ ] | P | N99.10 Rodar a suíte e carimbar este pacote | N99.1–N99.9, N99.12–N99.15 | unittest discover completo |
| [ ] | P | N99.11 Subir um único pacote na principal | N99.10 | um PR, um merge, checklist F |

**Ondas:** `N99.0` → `N99.1` → `N99.12` → `N99.2` → `N99.3` → `N99.14` → `N99.13` → `N99.6` → `N99.9` → `N99.5` → `N99.4` → `N99.15` → `N99.7` → `N99.8` → `N99.10` → `N99.11`. Um PR. Um merge.

## Corte (escopo aprovado 2026-12-14)

Must-have **e** should (N99.6, N99.9) **entram**. Um PR. Um merge.

**Entra:** carimbo A; F-034; F-033; teto 3% (F-032); momentum estrutural (F-035); promoção `orb` (D3); simetria long/short; sell demo; CQ-003; CQ-004; teste D2 (interruptores ligados só no temp root); diagnóstico de bloqueios; dossiê de promoção com SQL.

**Não entra em código:** paridade ORB sem artefatos v0.5 (F-003); N71.1; ligar PAPER_* ou LIVE; promover `mean_reversion`; busca TradingView; adaptadores reais Clear/OANDA; chave Collective2. Defaults de fila/fonte **permanecem false**.

## Tabela de triagem (cada item em um balde)

Baldes: **A** entregue, caixa velha · **B** superado · **C** codificável neste pacote · **D** decisão sua · **E** bloqueado fora · **F** passo só seu.

### ROADMAP — linhas ainda `[ ]`

| Item | Fonte | Balde | Evidência ou plano |
|------|-------|-------|-------------------|
| D1 `parity.py` / orb-parity | ROADMAP D1; F-003 | E | Faltam artefatos v0.5 (`watchlist-*.json`, trades CSV, cache `/app/reports/orb`). `docs/TEST-EVIDENCE.md` § orb-parity: não rodou. Pacote: manter aberto e citar o bloqueio; não inventar artefato. |
| N7.1–N7.6 catálogo + Gate B | ROADMAP N7 `Status: concluida` | A | `src/strategy_catalog.py`; `tests/test_strategy_catalog.py` (`test_orb_never_paper_even_if_phase_paper`, `test_research_blocks_paper`); `tests/test_gate_b_risk.py`. Carimbar as 6 linhas. |
| N10.5 `/git front finish` | ROADMAP N10 | F | Sprint `concluida`. Frente atual ainda existe de propósito. Não bloqueia o pacote. |
| N12.4 fill Alpaca + N12.5 Feature 5 | ROADMAP N12 | A | Feature 5 já `[x]` em `docs/REQUIREMENTS.md` com AAPL 2026-10-29 @349.85 qty 1 (`docs/TEST-EVIDENCE.md` § N20; N20.3/N20.4). Superado pelo N20; carimbar N12.4–N12.5. |
| N17.2 homolog Tá Barato shadow→paper | ROADMAP N17; ISS-011 | F | Código N17.1/N17.5 `[x]`; paper blocked upstream. Homologação é sua. Pacote não liga paper. |
| N17.4 repriorizar F-003 | ROADMAP N17 | B | Opcional pós-1.1. F-003 permanece E. Não reabre paridade. |
| N20.2 SHA imagem webhook + Git | ROADMAP N20 | F | Parcial: digest Docker `trading-lab`; falta webhook + SHA Git. Anotar no checklist de deploy N99.11. |
| N27.4 sinal→ordem demo | ROADMAP N27; ISS-011 | A | ISS-011: smoke MSFT `PAPER_SUBMITTED` 2026-11-16 pós-#35. Carimbar. |
| N27.5 chave live não muda destino | ROADMAP N27 | A | `tests/test_paper_gateway_queue.py` `test_n27_5_live_looking_key_keeps_paper_alpaca_host`. |
| N27.6 restart sem duplicar | ROADMAP N27 | A | `tests/test_paper_restart_no_duplicate.py` `test_n30_demo_operation_on_restart_no_second_broker_post`; REQUIREMENTS Feature 7 `[x]`. |
| N29.5 credenciar Clear + OANDA | ROADMAP N29; ISS-010 | E | Adaptadores mock + wiring N34/N35 no código. Homolog ao vivo e chaves só no EasyPanel. Pacote: testes offline de `sell` (N99.5), sem HTTP real. |
| N29.6 desbloquear N27.2 | ROADMAP N29 nota N35 | B | N27.2 já `[x]` via N34/PR #45. A nota manda **não** marcar N29.6 até N29.5. Residual E/F, não retrabalho. |
| N49.0–N49.5 proveniência | ROADMAP N49 `planejada` | A | `tests/test_panel_ops.py` `test_n49_*`; ISS-019 EXECUTE 2026-11-17; operador pós-#67. Carimbar 6 linhas; status `concluida`. |
| N50.0–N50.5 C2 + seções | ROADMAP N50 | A | `test_n50_*`; allowlist; `provider_id`. Carimbar 6. |
| N51.0–N51.5 pré-aprovação | ROADMAP N51 | A | `test_n51_*`; migration `003_signal_provider_approvals`. Carimbar 6. |
| N52.0–N52.3 cockpit | ROADMAP N52 | A | `test_n52_*`; cockpit + métricas. Carimbar 4. ISS-022 visual restante = N72 (F). |
| N61.0–N61.5 versão + HTTP | ROADMAP N61 `concluida` | A | PR #81 `a3c2a75`; `N61Collective2RefreshHonestyTests`. Carimbar 6. |
| N63.0–N63.5 pérola hero | ROADMAP N63 `concluida` | A | PR #87; `N63SinaisPearlHeroTests`; homolog 2026-11-27. Carimbar 6. |
| N67.5b homolog → N69 | ROADMAP N67 | B | Homolog da lista bruta substituída pelo gate N69 (inbox curada). |
| N69.5 homolog → N65 | ROADMAP N69 | A | Épico `docs/EPIC-PLATAFORMA-RESTRUCT-CLOSEOUT.md`: adoção pérola homologada 2026-12-03; N65/#100 no ar. Carimbar N69.5. |
| N71.1 patch de peso | ROADMAP N71; `PANEL-HTML-BASELINE.md` | D | Hipóteses escritas, **não** implementadas. N79 já enxugou `/sinais`. **2026-12-14:** nenhuma hipótese neste pacote. |
| N72.0 screenshots RoboQuant | ROADMAP N72 | F | N72.1 wireframes `[x]`. Faltam notas suas e assinatura (N72.2–N72.3). |
| N72.2 tabela de gaps | ROADMAP N72 | F | Depende de N72.0. |
| N72.3 assinar mapa | ROADMAP N72 | F | Antes de N73 — N73 já `concluida` no índice. Assinatura atrasada; não retrabalha o shell. |
| N65.0–N65.4 laço demo C2 | ROADMAP N65 `on_hold` | A | Código: `src/c2_demo_ingest.py`, `tests/test_c2_demo_ingest.py`, `tests/test_master_operar.py`; épico #100. Status do bloco está podre (`on_hold`). Carimbar 5; status `concluida`. |
| N97.0–N97.6 SL/TP estrutural | ROADMAP N97 `planejada` | A | Testes `tests/test_n97_*.py`, `tests/test_structural_levels.py`; `src/structural_levels.py`. Operador: no ar via `89b739d` / `fa25f7d`. Carimbar 7; status `concluida`. |
| N98.0 SHA + reuso | ROADMAP N98 | A | `docs/.briefs/N98-reuse-inventory.md` (2026-12-14): `origin/main` `89b739d90f2e25268b33b74b747aff265c6a7446`; vendor `3d0f4ef`. Carimbar. |
| N98.1 harness replay | ROADMAP N98 | A | `src/structure_replay.py`, `scripts/structure_replay.py`, `tests/test_structure_replay.py`. |
| N98.2 fractal vs ZigZag | ROADMAP N98 | A | `docs/.briefs/N98-2-replay-report.md`; `src/structure_replay_grid.py`. Proxy cripto (Yahoo 429 nas ações). D1 detector/M/K `[x]`. |
| N98.4 inventário níveis | ROADMAP N98 | A | `docs/STRATEGY-LEVELS.md` cobre o catálogo. |
| N98.9 simetria long/short | ROADMAP N98 | C | N99.4. Teste parametrizado por caminho. |
| N98.10 `sell` fora de ações US | ROADMAP N98 | C | N99.5. Offline, adaptadores demo. |
| N98.11 bloqueios nativos | ROADMAP N98 | C | Rascunho `docs/NATIVE-ORDERS-BLOCKERS.md` existe; DB de produção **NOT VERIFIED**. N99.7 fecha o rascunho sem fingir fase real. |
| N98.12 decisão orb→paper | ROADMAP N98 | C | N99.8 vira **dossiê de promoção** (autorizado 2026-12-14): SQL, rollback, validação. Código da promoção = N99.14. PAPER_* off. |

N98.3, N98.5, N98.6, N98.7, N98.8, D1 (detector) já `[x]` no ROADMAP — não reentram.

### FINDINGS abertos

| Item | Fonte | Balde | Evidência ou plano |
|------|-------|-------|-------------------|
| F-003 orb-parity | FINDINGS-INDEX | E | Sem artefatos v0.5. Igual D1. Pacote documenta; não executa `parity.py`. |
| CQ-003 origens TV | FINDINGS N55 L | C | `_unique_tradingview_origins` hoje usa `origin` ou `source` como fallback, **sem** filtrar quando `source` existe e não é TradingView. N99.6. |
| CQ-004 lock/cooldown | FINDINGS N55 M | C | **2026-12-14: incluso.** Persistência mínima no JSON de refresh (N99.9). Sem redesign de threading. |
| F-032 teto `risk_pct` | FINDINGS N93 L | C | **2026-12-14: teto 3%.** N99.12. Fechar o finding com nodeid. |
| F-033 `levels_source` | FINDINGS N98 M | C | `KNOWN_LEVELS_SOURCE_GAPS = prodigy_15d, news_first`. N99.3. |
| F-034 `shorting_enabled` | FINDINGS N98 M parcial | C | Barreira em `paper_gateway.py` `account_gate`; falta em `signal_paper_runner.risk_check`. N99.2. |
| F-035 `lab.py` 0,75% | FINDINGS N98 L | C | **2026-12-14: converter momentum** para zigzag M=2 + K×ATR K=1. N99.13. Pesquisa only. Fechar o finding. |

### ISSUES ISS-009 a ISS-025

| Item | Status no arquivo | Balde | Evidência ou plano |
|------|-------------------|-------|-------------------|
| ISS-009 laço demo multi-mercado | aberto | B | Resto = ISS-010 / N29.5. US+cripto entregues (N30/N32). Fechar o chamado apontando ISS-010. |
| ISS-010 Clear/OANDA | aberto | E | Mock + fail-closed no código. Homolog e credencial = você. N99.5 só prova `sell` offline. |
| ISS-011 Features 7–11 | aberto (resto) | E | Trilha Alpaca stamped. Resto: ISS-010 + N17.2. Pacote não fecha o épico. |
| ISS-012 G-AJUSTE | fechado | — | Já fechado (PR #38/#39). Fora da conta de abertos. |
| ISS-013 copy do freio | aberto | A | N36 `concluida`. Texto novo no código. Carimbar chamado. |
| ISS-014 saúde | fechado | — | PR #52. |
| ISS-015 faixa do freio | fechado | — | PR #54. |
| ISS-016 mapa | aberto (orientação) | A | `docs/OPERATOR-PANEL-MAP.md` existe. Fecha como registro entregue; o mapa continua vivo. |
| ISS-017 painel completo | aberto | E | Ondas 1–4 código/runbook; passeio N44 e N45–N47 bloqueados em N17.2/N29.5. Não fecha neste pacote. |
| ISS-018 conceito Sinais | fechado | — | Confirmado EasyPanel 2026-11-17. |
| ISS-019 proveniência | aberto | A | Código N49 + testes. Fecha no papel. |
| ISS-020 C2 + reorganizar | aberto | A | Código N50 + testes. Fecha no papel. |
| ISS-021 pré-aprovação | aberto | A | Código N51 + testes. Fecha no papel. |
| ISS-022 redesign UX | aberto | F | Código N52 parcial; visual segue N72 (sua assinatura). Não reimplementa UI neste pacote. |
| ISS-023 refresh + shell v2 | aberto | A | N53 #71 + N54 #73 em `main`. Fecha no papel. |
| ISS-024 critérios ao vivo | aberto no cabeçalho / fechado na nota 2026-11-27 | A | Homolog EasyPanel pós-#84. Alinhar cabeçalho a «fechado no escopo Feature 9». ISS-025 intacto. |
| ISS-025 busca TradingView | aberto | E | Sem API no repo nem no vendor `3d0f4ef`. Fail-closed `tradingview_scan_out:ISS-025` permanece. Não inventar endpoint. |

### Sessão, N96, decisões

| Item | Fonte | Balde | Evidência ou plano |
|------|-------|-------|-------------------|
| `sprint_atual: N97` | `.cursorsession` | B | Podre. Este plano **não** grava `sprint_atual`. O pai inicia N99 depois da revisão, se quiser. |
| `proximos_passos` (N37) | `.cursorsession` | B | Texto de novembro. N37/N38/N39 já `concluida`. N99.1 pode atualizar a sessão só se o pai pedir; não é código de produto. |
| `features_pendentes` (ponte, ORB, export EasyPanel) | `.cursorsession` | B | Ponte/gates/ledger já existem; ORB sai de NEVER_PAPER neste pacote (N99.14); export EasyPanel continua F. |
| Detector zigzag, M=2, K=1 no painel | ROADMAP N98.3 | F | Código aceita os campos sem default. Você salva no painel de operação. |
| N96 `/qa validar` | FINDINGS F-032; brief N96 | F | Radar e validações citadas no finding; N96 **não** está no ROADMAP. Sem `tests/test_n96_*.py` nomeado. Pacote não reexecuta N96. Validação oficial é sua. |
| D1 janela 1 vs 3 meses | ROADMAP N98 | A | **2026-12-14: 1 mês confirmado.** `bars_for`/`closes_for` já usam `period='1mo'`. Sem mudança de código. N99.1 corrige a linha D1 da N98 (já aplicada neste plano). Relatório 3 meses = só replay. |
| D2 fila + fonte de sinais | ROADMAP N98 | C | **2026-12-14:** defaults **false**; teste N99.15 com os dois ligados só no temp root. Ligar no painel = F no checklist N99.11. |
| D3 orb→paper | ROADMAP N98 | C | **2026-12-14 autorizado.** N99.14 código; N99.8 dossiê + SQL. SQL na instância = F no checklist. PAPER_* off. `mean_reversion` NEVER_PAPER. |
| D4 C2 HTTP 403 | ROADMAP N98 | E | Chave/assinatura externas. Código fail-closed já existe. |

## Ondas (um implementador; ordem de dependência)

Não há paralelo na mesma worktree. Escopo 2026-12-14: must-have + N99.6 + N99.9.

| Onda | IDs | Tamanho | Por quê esta ordem |
|------|-----|---------|-------------------|
| 0 | N99.0 → N99.1 | P, P | Git First, carimbo A, janela D1 da N98. |
| 1 | N99.12 | M | Teto 3% antes de qualquer sizing na simetria. |
| 2 | N99.2 | M | `shorting_enabled` no corredor. |
| 3 | N99.3 | M | `levels_source` nos gaps. |
| 4 | N99.14 | M | Promoção `orb` antes da simetria e do diagnóstico. |
| 5 | N99.13 | M | Momentum estrutural (`lab.py`; arquivos disjuntos, mesmo assim serial). |
| 6 | N99.6 → N99.9 | P, M | CQ-003 depois CQ-004 (mesmo dashboard). |
| 7 | N99.5 | M | `sell` nos adaptadores. |
| 8 | N99.4 → N99.15 | M, P | Simetria (inclui ticket `orb`); depois D2 temp-root. |
| 9 | N99.7 → N99.8 | P, P | Bloqueios atualizados pós-N99.14; dossiê com SQL. |
| 10 | N99.10 → N99.11 | P, P | Suíte; um PR; checklist operador. |

## Tarefas

### Task N99.0 — Registrar a base e o reuso

**Entrega:** SHA da principal, SHA do vendor e lista do que se reusa antes do primeiro commit de produto.
**Como conferir:** O relatório cita os dois SHA completos e diz se o GitHub do skill foi alcançado. Se não foi, o texto admite a limitação.
**Por quê:** A regra do repositório exige essa conferência; este rascunho não rodou git.

**Detalhe técnico**

**Aceite:** `origin/main` conferido (citado `89b739d`); vendor `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` sem bump; busca no vendor sem swing/ZigZag (já em `docs/.briefs/N98-reuse-inventory.md` — revalidar); GitHub indisponível → não afirmar main atual.
**Arquivos:** nenhum de produto. Relatório da tarefa.
**depends_on:** []
**Risco:** LOW. **size:** P.

**executor_prompt**:
Record SHAs of trading-lab `origin/main` and vendor pin. Do not upgrade the pin. Do not edit product code. Reuse inventory for N99.2–N99.15: `atr_of` via `src/original.py`; `short_size`; `paper_gateway.account_gate`; `demo_broker_adapters.submit_order`; `structure_levels_zigzag` / `compose_structural_levels`; `ensure_strategy_defaults` insert-if-missing; no reimplementation of trader-entry/exit/budget/risk/scanner. If GitHub is unreachable, stop the "checked against current main" claim.

```yaml
id: N99.0
size: P
bom_ref: BOM-2
depends_on: []
files: []
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-0-no-vendor-bump
        target: docs/VENDOR-PIN.md
        check: echo pin-unchanged
        pass_condition: vendor pin stays 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd
reuse_targets:
  - src/original.py
  - docs/VENDOR-PIN.md
  - docs/.briefs/N98-reuse-inventory.md
```

### Task N99.1 — Carimbar o que já está entregue

**Entrega:** As sprints e chamados que já estão no ar aparecem como feitos, com SHA ou nome de teste ao lado, sem código novo de produto.
**Como conferir:** Abrir o roadmap e os chamados listados no balde A; cada caixinha marcada aponta evidência. Nada do balde C/D/E foi marcado como feito.
**Por quê:** Vinte e uma sprints com linha aberta escondem o trabalho real deste pacote.

**Detalhe técnico**

**Aceite:** Todas as linhas A da tabela de triagem `[x]`; status de N7/N49–N52/N65/N97 alinhados a `concluida` **somente** nesses blocos (sem reescrever o corpo das sprints além de status + checkbox + uma linha de evidência); ISS-013/016/019/020/021/023/024 fechados no papel; ISS-009 aponta ISS-010; N67.5b nota B. Linha D1 da N98: «1 mês, confirmado pelo operador» (já aplicada neste plano; conferir se o carimbo EXECUTE permanece). **Não** marcar N98.9–N98.12, F-032–F-035, CQ-003/004, N17.2, N29.5, ISS-025, F-003 (F-032/035 fecham nas N99.12/N99.13).
**Arquivos:** `docs/ROADMAP.md` (checkboxes + status nos blocos A), `docs/ISSUES.md`, `docs/FINDINGS.md` (só notas de carimbo A, sem fechar F-003/032/033/034/035).
**depends_on:** [N99.0]
**Risco:** LOW. **size:** P.

**executor_prompt**:
Tick only bucket-A rows with cited evidence from the N99 plan table. Do not rewrite other sprint bodies. Do not tick C/D/E/F items. Do not set sprint_atual. Do not enable paper or live. English commits, Portuguese operator notes.

```yaml
id: N99.1
size: P
bom_ref: BOM-1
depends_on: [N99.0]
files:
  - docs/ROADMAP.md
  - docs/ISSUES.md
  - docs/FINDINGS.md
reuse_targets:
  - docs/ROADMAP.md
  - docs/EPIC-PLATAFORMA-RESTRUCT-CLOSEOUT.md
```

### Task N99.2 — Recusar venda sem permissão de short no corredor

**Entrega:** Se a conta paper não tem short ligado, o corredor recusa a venda antes da fila, com o mesmo espírito do portão da conta.
**Como conferir:** Pedir o teste em que a conta vem sem short: a venda é recusada; a compra não usa esse motivo; dinheiro real continua desligado.
**Por quê:** Hoje só o portão posterior recusa; o checador de risco do corredor deixa passar.

**Detalhe técnico**

**Estado atual:** `signal_paper_runner.risk_check` não lê `shorting_enabled`. `paper_gateway.py` recusa `sell` se `shorting_enabled is not True` (F-034).
**Estado desejado:** o mesmo recorte no `risk_check`; motivo estável (reusar o do gateway se existir, senão um código já usado no corredor — não inventar string morta). Sem ligar paper. Sem mudar `LIVE_TRADING_ENABLED`.
**Aceite:** teste novo ou extensão de `tests/test_n98_8_short_reasons.py` / `tests/test_signal_paper_runner.py`; F-034 fecha ou fica «corrigido» com nodeid; gateway inalterado em comportamento.
**Arquivos:** `src/signal_paper_runner.py`, testes do corredor.
**depends_on:** [N99.0]
**Risco:** MED. **size:** M.

**executor_prompt**:
Reuse `paper_gateway.account_gate` shorting check; do not reimplement broker GET. Add fail-closed `sell` refusal in `risk_check` when `shorting_enabled` is not True. Tests without network. Do not enable PAPER_* flags. Do not touch live. Reuse inventory: capability=short account gate; upstream=none (Alpaca field); decision=adapt lab runner.

```yaml
id: N99.2
size: M
bom_ref: BOM-3
depends_on: [N99.0]
files:
  - src/signal_paper_runner.py
  - tests/test_signal_paper_runner.py
  - tests/test_n98_8_short_reasons.py
  - docs/FINDINGS.md
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-2-no-paper-enable
        target: src/signal_paper_runner.py
        check: rg "PAPER_EXECUTION_ENABLED|LIVE_TRADING_ENABLED" src/signal_paper_runner.py
        pass_condition: no new truthy paper/live default
      - id: n99-2-no-trader-rewrite
        target: src/original.py
        check: echo unchanged
        pass_condition: original.py not edited
reuse_targets:
  - src/paper_gateway.py
  - src/signal_paper_runner.py
```

### Task N99.3 — Declarar a origem dos níveis no Prodígio e no News First

**Entrega:** Ticket dessas duas famílias ou traz a origem dos níveis, ou é recusado com motivo. A bateria do contrato deixa de listá-las como exceção.
**Como conferir:** Pedir a bateria do contrato de níveis: as duas chaves saem da lista de lacunas conhecidas; ticket sem origem não passa.
**Por quê:** O contrato N98.6 já falha em silêncio nessas duas; o operador não vê de onde veio o stop.

**Detalhe técnico**

**Estado atual:** `prodigy_paper_ingest.map_rank_to_signal` monta entry/stop/target do ticket do operador sem `levels_source`. News First no gateway manual idem. `KNOWN_LEVELS_SOURCE_GAPS` no teste.
**Estado desejado:** `levels_source` explícito (ex. `operator_ticket`) quando os três preços existem; recusa se faltar. `news_first_sim` continua `NO_TRADE` sem preços — não inventar stop. Sem promoção de fase. Sem paper.
**Aceite:** `tests/test_n98_6_level_contract.py` gaps vazios; F-033 corrigido com nodeid.
**Arquivos:** `src/prodigy_paper_ingest.py`, `src/paper_gateway.py` (ramo news_first se emitir ticket), `tests/test_n98_6_level_contract.py`.
**depends_on:** [N99.0]
**Risco:** MED. **size:** M.

**executor_prompt**:
Do not invent stop/target formulas. Operator ticket prices stay operator prices. Add `levels_source` (reuse existing token style: `signal` / `structure_1h` / `operator_ticket`). Clear `KNOWN_LEVELS_SOURCE_GAPS`. No phase promotion. No paper enable. Reuse: `sign()` existing; catalog phases unchanged.

```yaml
id: N99.3
size: M
bom_ref: BOM-3
depends_on: [N99.0]
files:
  - src/prodigy_paper_ingest.py
  - src/paper_gateway.py
  - tests/test_n98_6_level_contract.py
  - docs/STRATEGY-LEVELS.md
  - docs/FINDINGS.md
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-3-no-percent-stop
        target: src/prodigy_paper_ingest.py
        check: rg "pct:|stop_pct" src/prodigy_paper_ingest.py || true
        pass_condition: no new percent stop
      - id: n99-3-orb-never-paper
        target: src/strategy_catalog.py
        check: echo unchanged
        pass_condition: NEVER_PAPER_KEYS untouched
reuse_targets:
  - src/prodigy_paper_ingest.py
  - tests/test_n98_6_level_contract.py
```

### Task N99.4 — Provar simetria de compra e venda em cada caminho

**Entrega:** Uma bateria percorre webhook, Collective2, previsão, abertura, adiamento e gateway com as mesmas regras de suporte, risco, relação e tamanho — e lista o que ainda não espelha.
**Como conferir:** Pedir o teste parametrizado; cada caminho tem o caso compra e o caso venda; lacuna vira nome no relatório, não teste pulado escondido.
**Por quê:** Short só estava provado em recortes isolados; a pergunta 3 da N98 pede o mapa inteiro.

**Detalhe técnico**

**Caminhos:** webhook (`tradingview_worker` / `tradingview_webhook`), C2 (`c2_demo_ingest`), TimesFM (`timesfm_scan` compose), ORB (`compose_orb_levels` / `or-mid`), defer (`market_defer`), gateway (`paper_gateway` + `risk_check` pós-N99.2).
**Invariantes:** bracket válido por lado; R:R; dimensionamento via `short_size` / `compute` existentes; recusa sem estrutura; `orders_sent=0` nos testes; LIVE false.
**Aceite:** `tests/test_n99_long_short_symmetry.py` (nome sugerido); N98.9 `[x]`; lacunas explícitas (não falhar o teste por mercado sem adaptador real).
**Arquivos:** testes novos; leitura de `src/short_size.py`, `src/timesfm_scan.py`, `src/market_defer.py`. Só editar `src/` se um caminho quebrar invariante óbvia — aí fail-closed, sem limiar novo.
**depends_on:** [N99.2, N99.3, N99.14]
**Risco:** MED. **size:** M.

**executor_prompt**:
Parametrize long/short per path. After N99.14, ORB-derived TimesFM tickets must carry `strategy_key='orb'`. Reuse `short_size.short_exit_from_prices` and upstream `compute` via `original.py`. Do not invent ATR/K/pivot. Do not POST brokers. Document gaps. One implementer.

```yaml
id: N99.4
size: M
bom_ref: BOM-3, BOM-4
depends_on: [N99.2, N99.3, N99.14]
files:
  - tests/test_n99_long_short_symmetry.py
  - docs/ROADMAP.md
reuse_targets:
  - src/short_size.py
  - src/timesfm_scan.py
  - src/market_defer.py
  - src/c2_demo_ingest.py
  - src/tradingview_worker.py
  - src/paper_gateway.py
  - src/original.py
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-4-no-live
        target: tests/test_n99_long_short_symmetry.py
        check: echo offline
        pass_condition: no network, orders_sent remains 0
```

### Task N99.5 — Mostrar o que cada adaptador demo faz com venda

**Entrega:** Teste sem rede: Clear simulada, OANDA Practice e Alpaca paper recebem `sell` e o resultado (aceite, sinal invertido, recusa) fica escrito. Nenhuma conexão real.
**Como conferir:** Pedir o teste com abridor falso; OANDA usa quantidade negativa na venda; Clear e Alpaca passam o lado; live ligado explode; sem credencial real.
**Por quê:** A pergunta 3 da N98 para mercados que não são ação americana ainda não tem prova.

**Detalhe técnico**

**Estado atual:** `demo_broker_adapters.py` — OANDA `units = -qty` no sell; Clear/Alpaca passam `side`. Sem teste dedicado de sell. Homolog real = N29.5 (fora).
**Aceite:** `tests/test_n99_demo_adapter_sell.py`; N98.10 `[x]`; lacunas (sem bracket no submit demo — já documentado ISS-010) listadas no teste ou em `docs/NATIVE-ORDERS-BLOCKERS.md`.
**depends_on:** [N99.0]
**Risco:** LOW. **size:** M.

**executor_prompt**:
Offline only (`opener` fake). Do not call CLEAR_SIM_BASE_URL, OANDA or Alpaca. Do not read .env. Assert live flag still raises. Do not mark N29.5 done.

```yaml
id: N99.5
size: M
bom_ref: BOM-3
depends_on: [N99.0]
files:
  - tests/test_n99_demo_adapter_sell.py
  - src/demo_broker_adapters.py
reuse_targets:
  - src/demo_broker_adapters.py
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-5-no-real-http
        target: tests/test_n99_demo_adapter_sell.py
        check: echo mocked-opener
        pass_condition: tests inject opener; no urlopen to real hosts
```

### Task N99.6 — Filtrar origens TradingView quando a fonte existe

**Entrega:** A lista de origens da varredura mínima não mistura linha que já declara outra fonte.
**Como conferir:** Pedir o teste: linha com fonte Collective2 não entra; linha TradingView entra; linha sem fonte segue a origem como hoje.
**Por quê:** Achado leve da N55 ainda aberto; o botão de atualizar não deve fingir busca (ISS-025 intacto).

**Detalhe técnico**

**Aceite:** comportamento em `panel_ops_data._unique_tradingview_origins`; teste em `tests/test_panel_ops.py`; CQ-003 corrigido. Sem HTTP TradingView.
**depends_on:** [N99.0]
**Risco:** LOW. **size:** P.

**executor_prompt**:
If `source` is present, keep only tradingview (case-insensitive). Do not invent a search API. ISS-025 stays open.

```yaml
id: N99.6
size: P
bom_ref: BOM-3
depends_on: [N99.0]
files:
  - src/panel_ops_data.py
  - tests/test_panel_ops.py
  - docs/FINDINGS.md
reuse_targets:
  - src/panel_ops_data.py
```

### Task N99.7 — Fechar o diagnóstico das ordens nativas

**Entrega:** O documento de bloqueios lista cada trava com o arquivo, o padrão, quem muda, e marca o banco de produção como não conferido.
**Como conferir:** Abrir o documento: nenhuma fase de produção inventada; C2 403 e fila desligada aparecem; N98.11 pode ser marcado.
**Por quê:** O rascunho já existe; falta o carimbo honesto e o cruzamento com a simetria.

**Detalhe técnico**

**Aceite:** `docs/NATIVE-ORDERS-BLOCKERS.md` completo vs lista N98.11; `orb` já fora de NEVER_PAPER (N99.14); fase de produção `NOT VERIFIED` até o SQL F; N98.11 `[x]`.
**depends_on:** [N99.14]
**Risco:** LOW. **size:** P.

**executor_prompt**:
Do not query production DB or print secrets. Do not run the production UPDATE. Document that `orb` left NEVER_PAPER in N99.14; live phase still needs operator SQL. Extend the existing draft only.

```yaml
id: N99.7
size: P
bom_ref: BOM-3
depends_on: [N99.14]
files:
  - docs/NATIVE-ORDERS-BLOCKERS.md
  - docs/ROADMAP.md
reuse_targets:
  - docs/NATIVE-ORDERS-BLOCKERS.md
  - src/strategy_catalog.py
```

### Task N99.8 — Documentar a promoção do rompimento da abertura

**Entrega:** O documento de promoção traz o plano de validação, o SQL de produção, o SQL de rollback e o rollback de código. Não é mais um pedido em branco.
**Como conferir:** Abrir o texto: SQL de UPDATE para paper limitado e de volta para sombra; as chaves PAPER_* continuam desligadas; a reversão média não é promovida.
**Por quê:** N98.12 vira o dossiê da autorização 2026-12-14, não um formulário vazio.

**Detalhe técnico**

**Aceite:** `docs/ORB-PAPER-DECISION.md` com: data 2026-12-14; resumo do catálogo (N99.14); SQL de produção e rollback; rollback de código (`orb` de volta a NEVER_PAPER, default shadow); plano de validação (Gate B, ticket `strategy_key=orb`, sem fill); PAPER_* off; `mean_reversion` intacto. N98.12 `[x]`. Esta tarefa **não** edita o catálogo.
**depends_on:** [N99.14, N99.7, N99.4]
**Risco:** LOW. **size:** P.

**executor_prompt**:
Write `docs/ORB-PAPER-DECISION.md` as the promotion pack (N98.12), not a blank request. Include operator authorization 2026-12-14; exact SQL:
`UPDATE strategy_states SET phase='paper_limited' WHERE strategy_key='orb' AND deleted_at IS NULL;`
rollback: `UPDATE strategy_states SET phase='shadow' WHERE strategy_key='orb' AND deleted_at IS NULL;`
code rollback: re-add `orb` to NEVER_PAPER_KEYS and default shadow. Do not flip PAPER_* or LIVE. Do not edit strategy_catalog.py here.

```yaml
id: N99.8
size: P
bom_ref: BOM-4
depends_on: [N99.14, N99.7, N99.4]
files:
  - docs/ORB-PAPER-DECISION.md
  - docs/ROADMAP.md
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-8-no-catalog-edit
        target: src/strategy_catalog.py
        check: echo not-edited
        pass_condition: this task does not edit strategy_catalog.py
      - id: n99-8-no-paper-env
        target: docs/ORB-PAPER-DECISION.md
        check: echo sql-only
        pass_condition: PAPER_* remain off; no new broker path
```

### Task N99.9 — Gravar a espera de atualizar candidatos

**Entrega:** Reiniciar o painel não zera a espera de trinta segundos do botão Atualizar; a trava em memória continua para dois cliques no mesmo processo.
**Como conferir:** Pedir o teste: depois de um refresh gravado, um segundo pedido imediato (mesmo após novo processo simulado) ainda espera; 403 não dispara a espera extra já existente.
**Por quê:** O achado pedia persistência; o corte evita redesign de thread.

**Detalhe técnico**

**Corte:** persistir `refreshed_at` / monotonic equivalente no JSON de refresh já usado (`intelligence/candidates-refresh-latest.json` ou o path canônico atual). Não novo store. Não Redis. Feature 4 / 15d intactos.
**2026-12-14:** CQ-004 **incluso** neste pacote. Sem segundo PR.
**depends_on:** [N99.6]
**Risco:** MED. **size:** M.

**executor_prompt**:
Minimal persist of cooldown using existing refresh JSON. Keep threading.Lock for in-process double-click. Do not change Prodigy 15d constants. Do not call C2. Tests fake clock.

```yaml
id: N99.9
size: M
bom_ref: BOM-3
depends_on: [N99.6]
files:
  - src/v4_web_dashboard.py
  - tests/test_panel_ops.py
  - docs/FINDINGS.md
reuse_targets:
  - src/v4_web_dashboard.py
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-9-no-feature4-change
        target: src/prodigy_rank.py
        check: echo unchanged
        pass_condition: prodigy_rank.py not edited
```

### Task N99.12 — Recusar risco percentual acima de 3

**Entrega:** O formulário de operação não grava risco acima de 3% do capital paper, o cálculo de tamanho também não passa disso, e a tela mostra o teto.
**Como conferir:** Pedir o teste: 3 passa; 3,01 é recusado com motivo; vazio continua o teto em reais que já existe.
**Por quê:** Decisão 2026-12-14 (F-032): teto 3%.

**Detalhe técnico**

**Estado atual:** `_validate_risk_pct` só exige positivo; `resolve_max_loss_usd` aplica o percentual sem teto.
**Aceite:** save recusa `risk_pct > 3` com motivo estável; leitores de sizing (`resolve_max_loss_usd` / Gate B) nunca aplicam > 3%; painel mostra o limite; F-032 fecha com nodeid.
**depends_on:** [N99.0]
**Risco:** MED. **size:** M.

**executor_prompt**:
Ceiling is 3.0 percent of paper equity. `_validate_risk_pct` rejects > 3 with a stable reason. Sizing readers clamp or refuse so they never apply > 3%. Panel copy shows the limit. Null `risk_pct` still uses the existing R$ 50 path. Do not invent other thresholds. Close F-032 with nodeids.

```yaml
id: N99.12
size: M
bom_ref: BOM-4
depends_on: [N99.0]
files:
  - src/operation_params.py
  - src/panel_ops_html.py
  - src/gate_b_risk.py
  - tests/test_operation_params.py
  - docs/FINDINGS.md
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-12-ceiling-is-three
        target: src/operation_params.py
        check: echo ceiling-3
        pass_condition: reject risk_pct > 3; do not invent another number
reuse_targets:
  - src/operation_params.py
```

### Task N99.13 — Trocar o stop percentual do momentum da pesquisa

**Entrega:** No laboratório de pesquisa, o momentum deixa o stop de 0,75% e usa o mesmo fundo/topo ZigZag já escolhido, com folga de 1 ATR, só com barras até o sinal.
**Como conferir:** Pedir o teste antes/depois: com estrutura, o stop é preço; sem estrutura, recusa com motivo e não inventa percentual; as outras estratégias deste laboratório não mudam neste pacote.
**Por quê:** Decisão 2026-12-14 (F-035). Continua só pesquisa.

**Detalhe técnico**

**Aceite:** só `strategy=='momentum'` em `lab.simulate`; zigzag M=2 via `structure_levels_zigzag`; ATR `atr_of`; K=1; barras até o sinal; recusa com motivo; orb/vwap percent intactos; F-035 fecha.
**depends_on:** [N99.0]
**Risco:** MED. **size:** M.

**executor_prompt**:
Only `strategy=='momentum'` in `lab.simulate`. Reuse `structural_levels.structure_levels_zigzag` with M=2 (`threshold = 2 * atr`) and K=1 (`atr_k=1`). ATR from upstream `atr_of` via `original.py` on bars **up to the signal bar only** (no look-ahead). Refusal reason when no structure; skip that entry. Research only; no broker. orb/vwap percent path in `simulate` stays. Before/after in `tests/test_lab.py`. Close F-035.

```yaml
id: N99.13
size: M
bom_ref: BOM-1, BOM-2
depends_on: [N99.0]
files:
  - src/lab.py
  - tests/test_lab.py
  - docs/FINDINGS.md
  - docs/STRATEGY-LEVELS.md
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-13-no-lookahead
        target: src/lab.py
        check: echo bars-to-signal
        pass_condition: ATR/swings use bars up to signal index only
      - id: n99-13-research-only
        target: src/lab.py
        check: echo no-broker
        pass_condition: lab.py still has no broker import
reuse_targets:
  - src/structural_levels.py
  - src/original.py
```

### Task N99.14 — Promover o rompimento da abertura a paper no catálogo

**Entrega:** O rompimento da abertura deixa de ser «nunca paper» no código: instalação nova nasce em paper limitado; ticket dessa origem usa a chave orb; a reversão média continua bloqueada; produção só muda de fase com o SQL que você roda.
**Como conferir:** Pedir os testes: fase paper limitado aceita orb; sombra recusa; ticket ORB traz chave orb; reversão média ainda recusada; PATCH do painel deixa de devolver 422 de proibido.
**Por quê:** Autorização explícita 2026-12-14 (D3). Envios reais continuam atrás das chaves PAPER_*, desligadas.

**Detalhe técnico**

**Código:** tirar `orb` de `NEVER_PAPER_KEYS` (fica só `mean_reversion`); `DEFAULT_PHASE_BY_KEY['orb'] = 'paper_limited'`. `ensure_strategy_defaults` é insert-if-missing — **não** atualiza linha existente. Em `timesfm_scan._build_ticket_body` (~1362) e `_build_manual_ticket_body` (~1652), se `levels_source == 'orb_upstream'` então `strategy_key = 'orb'`; senão `signal_copy`. Sem caminho de corretora novo. Sem ligar `PAPER_*`.

**SQL produção (passo operador, F):**
```sql
UPDATE strategy_states SET phase = 'paper_limited' WHERE strategy_key = 'orb' AND deleted_at IS NULL;
```
**Rollback SQL:**
```sql
UPDATE strategy_states SET phase = 'shadow' WHERE strategy_key = 'orb' AND deleted_at IS NULL;
```
**Rollback de código:** devolver `orb` a `NEVER_PAPER_KEYS` e default `shadow`.

**Testes a atualizar (hoje afirmam NEVER_PAPER no orb):**
- `tests/test_strategy_catalog.py` `test_orb_never_paper_even_if_phase_paper` → aceitar `paper_limited`; recusar `shadow`
- `tests/test_gate_b_risk.py` `test_orb_not_paper` → aceitar com `paper_limited`; caso extra shadow recusa
- `tests/test_strategy_homolog_traceability.py` `test_signal_copy_only_default_paper_limited` e `test_never_paper_keys_are_shadow_family`
- `tests/test_prodigy_paper_ingest.py` `test_never_paper_strategy_rejected` → `mean_reversion` ou fase shadow
- `tests/test_panel_triggers.py` `test_orb_to_paper_limited_is_422` → PATCH deixa de ser `STRATEGY_PAPER_FORBIDDEN`
- `tests/test_n98_6_level_contract.py` linha `orb` (hoje `STRATEGY_NOT_PAPER`)
- `tests/test_n97_4_orb_or_mid_ticket.py` — ticket ORB deve carregar `strategy_key='orb'`
- `docs/REQUIREMENTS.md`; `docs/TEST-EVIDENCE.md` matriz N13; `.cursor/rules/20-backend-python.mdc`

**depends_on:** [N99.0]
**Risco:** HIGH. **size:** M.

**executor_prompt**:
Remove `orb` from NEVER_PAPER_KEYS; set DEFAULT_PHASE_BY_KEY['orb']='paper_limited'. Tag TimesFM ORB tickets (`levels_source=='orb_upstream'`) as `strategy_key='orb'`. Keep `mean_reversion` in NEVER_PAPER. Do not enable PAPER_* or LIVE. Do not run production SQL. Update the listed tests. Gate B accepts orb when paper_limited, rejects when shadow.

```yaml
id: N99.14
size: M
bom_ref: BOM-3, BOM-4
depends_on: [N99.0]
files:
  - src/strategy_catalog.py
  - src/timesfm_scan.py
  - src/v4_web_dashboard.py
  - tests/test_strategy_catalog.py
  - tests/test_gate_b_risk.py
  - tests/test_strategy_homolog_traceability.py
  - tests/test_prodigy_paper_ingest.py
  - tests/test_panel_triggers.py
  - tests/test_n98_6_level_contract.py
  - tests/test_n97_4_orb_or_mid_ticket.py
  - docs/REQUIREMENTS.md
  - docs/TEST-EVIDENCE.md
  - docs/STRATEGY-LEVELS.md
  - .cursor/rules/20-backend-python.mdc
guardrail_contract:
  - class: subagent-safety
    guardrails:
      - id: n99-14-mean-reversion-stays
        target: src/strategy_catalog.py
        check: rg "mean_reversion" src/strategy_catalog.py
        pass_condition: mean_reversion remains in NEVER_PAPER_KEYS
      - id: n99-14-no-paper-env
        target: src/timesfm_scan.py
        check: echo no-paper-enable
        pass_condition: PAPER_* and LIVE defaults unchanged
reuse_targets:
  - src/strategy_catalog.py
  - src/timesfm_scan.py
```

### Task N99.15 — Provar a fila estrutural com os interruptores ligados

**Entrega:** Com os dois interruptores ligados só no diretório de teste, sai um ticket estrutural na fila e nenhuma ordem. No código, os dois continuam desligados por padrão.
**Como conferir:** Pedir o teste de raiz temporária: os dois ligados → enfileirado; envios zero; chaves PAPER_* ausentes ou false.
**Por quê:** D2 (2026-12-14): o pacote deixa o caminho pronto; você liga no painel depois do deploy.

**Detalhe técnico**

**Aceite:** temp root; `structure_queue_enabled=True` e `signal_source_on=True` só no fixture; defaults em `operation_params` / `timesfm_scan.DEFAULT_SETTINGS` permanecem False; ticket estrutural enfileirado; `orders_sent==0`; PAPER_SIGNAL_AUTO_ENABLED / PAPER_EXECUTION_ENABLED off.
**depends_on:** [N99.4]
**Risco:** MED. **size:** P.

**executor_prompt**:
Temp dashboard root. Save `structure_queue_enabled=True` and TimesFM `signal_source_on=True`. Defaults in `operation_params` / `timesfm_scan.DEFAULT_SETTINGS` stay False. Fixture bars, no network. Assert a structural ticket is enqueued and `orders_sent==0` with PAPER_SIGNAL_AUTO_ENABLED / PAPER_EXECUTION_ENABLED off. Do not enable those env flags in product code.

```yaml
id: N99.15
size: P
bom_ref: BOM-3
depends_on: [N99.4]
files:
  - tests/test_n99_structure_queue_ready.py
reuse_targets:
  - src/timesfm_scan.py
  - src/operation_params.py
```

### Task N99.10 — Rodar a suíte e carimbar este pacote

**Entrega:** A bateria completa verde nesta frente; as linhas C deste pacote marcadas; findings F-032 a F-035 e CQ-003/CQ-004 atualizados com nodeid.
**Como conferir:** Você pede a suíte (mesmo comando de sempre, com o vendor pinado). Contagem relatada é a desta máquina, não um ZIP antigo.
**Por quê:** Closeout só com evidência. Fila e HTTP 200 não são fill.

**Detalhe técnico**

**Comando:** `UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest discover -s tests`  
Baseline citada pelo operador: 1062 OK, 22 skipped. Relatar o número **deste** run.
**depends_on:** [N99.1, N99.2, N99.3, N99.4, N99.5, N99.6, N99.7, N99.8, N99.9, N99.12, N99.13, N99.14, N99.15]
**Risco:** LOW. **size:** P.

**executor_prompt**:
Run the full unit suite with UPSTREAM_DIR pin. Do not skip. Do not claim fill. Tick N98.9–N98.12 and N99 tasks only after evidence. Confirm F-032 and F-035 closed. `/qa validar` N96 remains operator (F).

```yaml
id: N99.10
size: P
bom_ref: BOM-1, BOM-2
depends_on: [N99.1, N99.2, N99.3, N99.4, N99.5, N99.6, N99.7, N99.8, N99.9, N99.12, N99.13, N99.14, N99.15]
files:
  - docs/ROADMAP.md
  - docs/FINDINGS.md
  - docs/TEST-EVIDENCE.md
```

### Task N99.11 — Subir um único pacote na principal

**Entrega:** Um pedido de revisão com tudo da N99; depois do merge, um rebuild do serviço de laboratório. Assunto do commit descreve o pacote (vira o rótulo EasyPanel).
**Como conferir:** Um PR, um merge na `main`, nenhum merge intermediário. Você confirma o rebuild. Webhook SHA (N20.2) anotado se visível, sem inventar URL.
**Por quê:** «Subir = commitar na main», mas este pacote pede um único merge no fim, sem etapas.

**Detalhe técnico**

**Fora do agente:** merge na `main` e rebuild EasyPanel são seus (regra de time + AGENTS.md). O pai monta o PR. Sem `--no-verify`. Sem force-push. Sem segundo serviço.
**Assunto sugerido (descritivo, Conventional Commits):**  
`feat: master package structural short symmetry and honest closeout (N99)`
**Checklist deploy (operador, F):**
1. Suíte N99.10 verde.
2. PR único `feat/zigzag-structure` → `main`; um merge.
3. EasyPanel `trading-lab` rebuild com `--build-arg APP_GIT_SHA=<sha do merge>`.
4. Confirmar `LIVE_TRADING_ENABLED=false` e PAPER_* desligados.
5. Salvar no painel: detector zigzag, M=2, K=1.
6. Ligar no painel `structure_queue_enabled` e `signal_source_on` (D2).
7. Rodar o SQL: `UPDATE strategy_states SET phase='paper_limited' WHERE strategy_key='orb' AND deleted_at IS NULL;`
8. Rollback se preciso: `UPDATE strategy_states SET phase='shadow' WHERE strategy_key='orb' AND deleted_at IS NULL;` + devolver `orb` a NEVER_PAPER no código.
9. Anotar digest + SHA (N20.2 se os dois serviços aparecerem).
10. Não tratar fila/HTTP 200 como fill.
**depends_on:** [N99.10]
**Risco:** MED (deploy). **size:** P.

**executor_prompt**:
Do not push main from the subagent. Do not deploy. Parent + operator own git push/PR/merge. Descriptive commit subject required because EasyPanel labels the deploy with it.

```yaml
id: N99.11
size: P
bom_ref: BOM-1
depends_on: [N99.10]
files: []
```

## Decisões travadas (2026-12-14)

| ID | Decisão | Onde entra |
|----|---------|------------|
| Escopo | Aprovado must-have + should (N99.6 e N99.9) | Corte + ondas |
| D1 | Janela **1 mês**. `period='1mo'` já no código; sem mudança. Relatório 3 meses = replay. | N99.1; linha D1 da N98 |
| D2 | Caminho pronto e testado; **defaults false**; você liga os dois interruptores no painel após deploy | N99.15 + checklist F |
| D3 | **Autorizado** promover `orb` a paper neste merge no desenho N99.14. SQL de produção é seu. `mean_reversion` NEVER_PAPER. PAPER_* off. | N99.14, N99.8, F |
| D4 | C2 403 externo; fail-closed; sem workaround | fora |
| F-032 | Teto **3%** de `risk_pct` (percentual do capital paper) | N99.12; fechar finding |
| F-035 | Converter momentum em `lab.py` para zigzag M=2 + K×ATR K=1 | N99.13; fechar finding |
| CQ-004 | Incluso | N99.9 |
| N71.1 | Nenhuma hipótese neste pacote | fora |
| Painel | Salvar detector zigzag, M=2, K=1 | F |
| N96 | `/qa validar` permanece seu | F |

## Explicitamente fora deste build

| O quê | Por quê |
|-------|---------|
| `LIVE_TRADING_ENABLED=true`, host live, chave live | AGENTS.md / ENGINEERING_RULES / invariante do lab |
| Ligar Alpaca Paper ou PAPER_* por implementação | AGENTS.md item 6; envios reais continuam atrás das flags, desligadas |
| Promover `mean_reversion` no catálogo | permanece NEVER_PAPER |
| Inventar limiar de estratégia ou stop percentual além do 3% / K=1 | só o que o operador fechou em 2026-12-14 |
| `parity.py` / artefatos v0.5 | F-003 / E |
| API de busca TradingView | ISS-025 |
| Adaptadores reais Clear/OANDA e credencial | N29.5 / E; chaves só EasyPanel |
| Consultar ledger/DB de produção | Sem acesso; não ler `.env` |
| Freeze Yahoo de ações (HTTP 429) | Replay N98.2 já usou proxy cripto; não fingir cobertura US |
| Workaround C2 403 | D4 externo |
| N45–N47 (Tá Barato / B3 / forex no menu) | Stubs bloqueados em N17.2 / N29.5 |
| Reimplementar trader-entry/exit/budget/risk/scanner | Reuse first |
| Segundo serviço EasyPanel ou pacote paralelo | Regra 10-general |
| Idéias novas fora de ROADMAP/FINDINGS | 00-no-cowboy-coding — sinalizar, não entrar |
| Validação oficial N96 (`/qa validar`) | F, sua |
| Salvar zigzag/M/K no painel | F, sua |
| Vários PRs / merges intermediários | Intenção do operador |

## Inventário de reuso (Git First — planejamento)

| Capacidade | Onde | Decisão | Motivo |
|------------|------|---------|--------|
| ATR | vendor `trader-exit` via `src/original.py` `atr_of` | reusar | Nunca reimplementar |
| Exit long | vendor `compute` / `parse_stop` / `parse_target` | reusar | Preço estrutural já vira `price:X` |
| Exit short | `src/short_size.py` | reusar | Espelho do vendor long-only |
| Swing / ZigZag | `src/structural_levels.py` | reusar | Upstream sem swing (N98.0) |
| Gate short conta | `src/paper_gateway.py` | adaptar no corredor | F-034 |
| Adaptadores demo | `src/demo_broker_adapters.py` | reusar + teste | Sem HTTP real |
| Contrato níveis | `tests/test_n98_6_level_contract.py` | estender | F-033 |
| Refresh C2/TV | `v4_web_dashboard` job existente | adaptar cooldown | CQ-004 mínimo |
| ORB | `day_radar` + `or-mid` upstream; tickets TimesFM `orb_upstream` | promover no catálogo (N99.14); SQL de fase = F | D3 2026-12-14 |
| Teto `risk_pct` | `operation_params._validate_risk_pct` / `resolve_max_loss_usd` | adaptar teto 3% | F-032 |
| Momentum lab | `lab.simulate` + `structure_levels_zigzag` + `atr_of` | adaptar só momentum | F-035 |

Este turno de planejamento **não** reexecutou `git` nem alcançou o GitHub do skill. SHA da principal e do vendor vêm de `docs/.briefs/N98-reuse-inventory.md` e do enunciado do operador (`89b739d`, pin `3d0f4ef`). N99.0 revalida na EXECUTE.

## Riscos

| Risco | Mitigação |
|-------|-----------|
| Escopo explodir (N71, UI ISS-022) | CQ-004 incluso; N71.1 fora; um implementador; um PR |
| Carimbar A demais e esconder C | N99.1 tem lista negativa explícita |
| Dois implementadores na mesma frente | Proibido (lição N97) |
| Tratar fila/HTTP como fill | Gate de evidência; N99.10 |
| Ligar paper «só para testar orb» | PAPER_* off; SQL de fase é F; N99.15 prova fila sem ordem |
| Yahoo 429 / C2 403 / DB | E: testes offline e «NOT VERIFIED» |
| Session Beesy podre vs AGENTS «Beesy não usa» | plan_only; não gravar `sprint_atual` aqui |
| Assunto de commit genérico no EasyPanel | N99.11 exige assunto descritivo |
| N96 sem bloco no ROADMAP | Não reabre N96; validação F |

## Dívida técnica

Este pacote **é** a sprint de dívida (carimbo + findings + testes). Não abre feature de tela nova. Alerta: N72/ISS-022 visual permanece F; N71.1 permanece D.

## Gate final

1. N99.10: unittest discover completo com vendor pinado; relatar OK/skip desta máquina.
2. `/qa validar` N96 continua **seu** (F) — não bloqueia o merge deste pacote, mas não finja que rodou o gate Beesy (`validation-stamp.py` ausente neste repo, nota FINDINGS 2026-12-14).
3. Um PR `feat/zigzag-structure` → `main`. Sem merge intermediário.
4. Você faz o merge. Push na `main` dispara EasyPanel `trading-lab`.
5. Checklist N99.11. `trading-lab-webhook` só se o digest ainda faltar (N20.2) — **sem** segundo pacote de código.

## O que este planejamento não conseguiu verificar

- SHA ao vivo de `origin/main` e do GitHub `Jakeschincariol/day-trader-skill` (git não rodou neste turno).
- Fase real em `strategy_states` de produção.
- `shorting_enabled` da conta paper Alpaca.
- Digest EasyPanel atual vs `89b739d`.
- Se o 403 Collective2 e o 429 Yahoo ainda ocorrem hoje.
- Presença completa da N96 no código (não há `tests/test_n96_*.py`; F-032 atribui parte à N96/N95).
- Se as frentes antigas do N10.5 ainda existem para `git front finish`.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `AGENTS.md` | GIT FIRST; Delivery flow «Subir = comitar pra main»; LIVE false |
| `ENGINEERING_RULES.md` | Reuse first; Evidence before promotion; Git First checklist |
| `.cursor/rules/00-no-cowboy-coding.mdc` | Triage gate; ideias novas não entram |
| `.cursor/rules/10-general.mdc` | LIVE false; EasyPanel services; evidence |
| `.cursor/rules/20-backend-python.mdc` | ORB never paper; scheduler sem broker |
| `.cursor/rules/60-testing.mdc` | unittest/pytest; sem broker real |
| `docs/ROADMAP.md` | Índice; D1; N7; N10; N12; N17; N20; N27; N29; N49–N52; N61; N63; N65; N67; N69; N71; N72; N97; N98 |
| `docs/FINDINGS.md` | FINDINGS-INDEX F-003, CQ-003, CQ-004, F-032–F-035; nota N98 2026-12-14 |
| `docs/ISSUES.md` | ISS-009 a ISS-025 |
| `docs/NATIVE-ORDERS-BLOCKERS.md` | rascunho N98.11; DB NOT VERIFIED |
| `docs/STRATEGY-LEVELS.md` | inventário N98.4; gaps prodigy/news_first |
| `docs/.briefs/N98-reuse-inventory.md` | SHA main/vendor; upstream sem swing |
| `docs/.briefs/N98-2-replay-report.md` | grid fractal/zigzag; proxy cripto |
| `docs/.briefs/N98-short-evidence.md` | ledger produção não verificado |
| `docs/EPIC-PLATAFORMA-RESTRUCT-CLOSEOUT.md` | N65/#100; homolog 2026-12-03 |
| `docs/PANEL-HTML-BASELINE.md` | N71.1 hipóteses não implementadas |
| `docs/VENDOR-PIN.md` | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `docs/REQUIREMENTS.md` | Feature 5 fill `[x]` AAPL 2026-10-29 |
| `docs/PROJECT-BRIEF.md` | Plano de Montagem BOM-1 a BOM-4 |
| `docs/.briefs/N96-orb-radar-closeout.plan.md` | N96 fora do ROADMAP; `/qa validar` pendente |
| `.cursorsession` | `fase_atual` 10; `sprint_atual` N97; `proximos_passos`; `features_pendentes` |

### Contratos afetados

Nenhum endpoint novo. Campos existentes: ticket `levels_source` (Prodígio / News First); `risk_check` honra `shorting_enabled` no `sell`; JSON de refresh guarda espera; `risk_pct` teto 3%; tickets ORB com `strategy_key=orb`. Painel não ganha POST de ordem. `orb` sai de `NEVER_PAPER_KEYS`; `mean_reversion` permanece. Defaults `structure_queue_enabled` / `signal_source_on` permanecem false.

### Assumido

- Janela de busca de 1h permanece `period='1mo'` (D1 2026-12-14); nenhuma tarefa altera o período.
- Interruptores de fila e fonte nascem **false**; o teste N99.15 liga só no temp root; você liga no painel após deploy.
- Teto `risk_pct` = 3%; momentum da pesquisa = zigzag M=2 + K=1 ATR.
- `ensure_strategy_defaults` não reescreve linha existente; fase de produção `orb` só muda com o SQL F.
- Banco e ledger de produção inacessíveis; textos dizem NOT VERIFIED até você rodar o SQL.
- Um implementador; um PR.

### Quality Brief (Pacote N99)

Maintain: `LIVE_TRADING_ENABLED=false`; paper host only; dashboard does not submit market orders; `trader-*` only via `src/original.py`; vendor pin `3d0f4ef`; `structure_queue_enabled` and `signal_source_on` default false; `mean_reversion` in `NEVER_PAPER_KEYS`; PAPER_* off.
Avoid: enabling Alpaca paper env; promoting `mean_reversion`; inventing thresholds beyond 3% / K=1; TradingView search; real Clear/OANDA HTTP; reading `.env`; multiple merges; cowboy items not in ROADMAP/FINDINGS.
EXPIRES at end of N99.
