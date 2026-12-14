---
sprint_id: F1
category: F
plan_only: false
status: approved
review: senior+qa
planner: planejador-correcoes
planner_subagent_id: plan-only
auditor_subagent_id: plan-only
audited_at: null
findings_count: 0
titulo_humano: Abertura sem dado deixa de reprovar o sinal
findings: [F-036, F-037, F-038, F-039, F-040, F-041]
sprint_atual_unchanged: true
gate: "F-036..F-041 em status corrigido, cada um com o teste nomeado, e a suíte completa verde"
operator_locked:
  - LIVE_TRADING_ENABLED permanece false
  - PAPER_* permanecem desligados; nenhum caminho novo de corretora
  - não inventar limiar de estratégia; RISK_PCT_MAX=3.0 e o teto fixo de R$50 já existem
  - arquivo antigo com risk_pct acima de 3% continua limitado a 3% no cálculo (N99.12 / F-032); não cai no teto de R$50
  - não reimplementar trader-* ; src/original.py fica intocado
  - um implementador por vez nesta worktree, salvo decisão contrária do pai
---

# Sprint F1 — Fechar o que a validação da N96 ainda deixou aberto

> Status: planejada
> Categoria: F
> Gate: F-036 a F-041 ficam `corrigido`, cada um com o teste nomeado na task, e a suíte completa verde.
> Fonte: `docs/FINDINGS.md` (F-036 médio; F-037 a F-041 baixos), nota «N96 / validação 2026-12-14».
> review: senior+qa
> titulo_humano: Abertura sem dado deixa de reprovar o sinal
> plan_only: true
> Gerado em 2026-12-14. Não define `sprint_atual`. Não é passe de revisor.

### Em uma frase

Falta de dado na abertura deixa de reprovar o sinal, um percentual de risco ilegível volta ao teto fixo de 50 reais, e um salvamento recusado deixa de gravar a configuração.

### O que muda para você

- Sem as barras de abertura, esse critério deixa de contar como reprovado e deixa de empurrar o modo percentual para baixo.
- Percentual de risco ilegível (não numérico, negativo ou infinito) passa a usar o teto fixo de 50 reais. Valor antigo acima de 3% continua limitado a 3%.
- Enviar uma lista ou um número no lugar do formulário da operação é recusado e não cria o arquivo de configuração.
- Intervalo inválido do radar de abertura volta a 15 minutos. Fora do horário de busca, o último resultado do dia deixa de valer.
- O processo antigo de radar deixa de poder substituir o relatório que o serviço principal grava, e os seis achados só fecham com a suíte completa.

| Entrega | Como você confere |
|---------|-------------------|
| Critério de abertura sem as barras deixa de contar como reprovado | No painel, com falta de barra, o critério de abertura aparece como não se aplica |
| Percentual de risco ilegível volta ao teto de 50 reais | Um arquivo antigo com percentual inválido limita a perda como se o percentual estivesse vazio |
| Salvamento recusado não cria a configuração | Enviar uma lista ou um número no lugar do formulário devolve recusa e não cria o arquivo |
| Radar estável e resultado velho ignorado fora do horário | Intervalo inválido volta a 15 minutos; depois do fechamento o critério de abertura não usa o último resultado |
| Processo antigo não pisa no relatório do dia | A documentação deixa de mandar subir esse processo no lugar do serviço principal |
| Os seis achados fecham com teste | A suíte completa passa e cada achado fica marcado como corrigido |

> Tabela para o agente; o operador lê as tarefas abaixo.

| Status | Tamanho | Tarefa | Depende de |
|--------|---------|--------|------------|
| [ ] | P | F1.0 Tratar falta de barra na abertura como não se aplica (F-036) | — |
| [ ] | M | F1.1 Descartar percentual de risco ilegível ao carregar (F-037) | — |
| [ ] | M | F1.2 Recusar corpo que não é objeto sem gravar a configuração (F-038) | F1.1 |
| [ ] | M | F1.3 Manter o radar em 15 minutos e ignorar relatório fora do horário (F-039) | F1.0 |
| [ ] | M | F1.4 Impedir o processo antigo de substituir o relatório do dia (F-040) | — |
| [ ] | M | F1.5 Cobrir os testes que a validação deixou de fora (F-041) | F1.0, F1.3 |
| [ ] | P | F1.6 Fechar os achados depois da suíte completa (F-036..F-041) | F1.0, F1.1, F1.2, F1.3, F1.4, F1.5 |

### Ondas

Arquivos da mesma onda não se cruzam. Aresta de dependência impede paralelo. Recomendação desta worktree: um implementador por vez, na ordem da tabela. As ondas só liberam paralelo se o pai decidir o contrário.

| Onda | Tasks | Por que juntas |
|------|-------|----------------|
| 0 | F1.0, F1.1, F1.4 | Sem dependência. Arquivos disjuntos: critério de abertura, parâmetros da operação, processo antigo + os dois documentos. |
| 1 | F1.2, F1.3 | F1.2 depois de F1.1 (mesmo `src/operation_params.py`). F1.3 depois de F1.0 (mesmo `src/timesfm_criteria.py` e o teste desse módulo). Entre si não compartilham arquivo. |
| 2 | F1.5 | Depois de F1.3, porque os dois editam `tests/test_timesfm_criteria.py`. |
| 3 | F1.6 | Só `docs/FINDINGS.md` e a suíte, depois de todas as correções. |

`files` por task (para o grafo):

- F1.0: `src/timesfm_criteria.py`, `tests/test_timesfm_criteria.py`
- F1.1: `src/operation_params.py`, `tests/test_operation_params.py`
- F1.2: `src/v4_web_dashboard.py`, `src/operation_params.py`, `tests/test_n95_execute_panel.py`
- F1.3: `scripts/v4_ops_main.sh`, `src/timesfm_criteria.py`, `tests/test_v4_ops_layout.py`, `tests/test_timesfm_criteria.py`
- F1.4: `src/dual_daemon.py`, `DUAL_RADAR.md`, `DUAL_LONG_SHORT.md`, `tests/test_dual_daemon.py`
- F1.5: `tests/test_timesfm_criteria.py`, `tests/test_n95_verifier_fixes.py`, `tests/test_n94_criteria_xyz_display.py`, `tests/test_day_radar.py`
- F1.6: `docs/FINDINGS.md`

### Task F1.0 — Tratar falta de barra na abertura como não se aplica

**Entrega:** Quando faltam as barras de abertura, o critério deixa de contar como reprovado e deixa de reduzir o modo percentual.
**Como conferir:** Um relatório do dia com falta de barra, barra repetida ou barra de confirmação ausente mostra o critério como não se aplica, igual a um dia fora da janela.
**Por quê:** Hoje esses três casos viram reprovação. Num feriado em dia de semana o critério fica reprovado o dia todo e pode barrar a fila automática.

depends_on: []

**Achado:** F-036. Severidade média.

**Aceite:** Os três códigos existentes passam a `na`. `NO_ORB_BREAKOUT` continua `fail`. Fila automática e worker não ganham um segundo avaliador. `orders_sent` segue 0. Nenhum limiar novo.

**Detalhe técnico**

Arquivos: `src/timesfm_criteria.py` (`_orb_na_blockers` linhas 178–182, usado por `_orb_status` 239–259 e por `orb_execution_setup_for_forecast` 223), `tests/test_timesfm_criteria.py`. Não editar `src/timesfm_scan.py` nem `src/tradingview_worker.py`.

**ANTES:** `_orb_na_blockers` só devolve verdadeiro para `OUTSIDE_ORB_WINDOW`, `NOT_A_WEEKDAY` e `MARKET_DATA_UNAVAILABLE`. `day_radar.assess` também devolve `OPENING_BARS_MISSING` (linha 62), `OPENING_BARS_DUPLICATED` (linha 63) e `NO_COMPLETED_CONFIRMATION_BAR` (linha 66). Sem setup, `_orb_status` cai em `fail` (linha 258). No modo percentual, `fail` entra em Y (`evaluate_minimum`, linha 453) e pode gerar `TIMESFM_CRITERIA_BELOW_MIN`. `na` fica fora de Y (`_score_fields_from_items`, linhas 72–74).

**DEPOIS:** Os três códigos entram no mesmo conjunto de `_orb_na_blockers`. Status do critério: `na`. O overlay de execução (`orb_execution_setup_for_forecast`) continua devolvendo `None` quando o bloqueio é `na` (já chama `_orb_na_blockers`). Sem número novo e sem hora nova.

Paridade já conferida nesta árvore: `timesfm_scan.enqueue_once` chama `evaluate_signal_criteria` (`src/timesfm_scan.py` 1504–1506) e `tradingview_worker._continue_after_validate` chama a mesma função (`src/tradingview_worker.py` 187–192). As duas passam por `_orb_status`. Não duplicar a lista de códigos em outro módulo.

reuse_targets:
- component: `src/timesfm_criteria.py::_orb_na_blockers`
  reuse_as: extend
  convergence_check: `rg "OPENING_BARS_MISSING|OPENING_BARS_DUPLICATED|NO_COMPLETED_CONFIRMATION_BAR" src/timesfm_criteria.py`
- component: `evaluate_signal_criteria` (fila e worker)
  reuse_as: call
  convergence_check: `rg "evaluate_signal_criteria" src/timesfm_scan.py src/tradingview_worker.py`

Testes a acrescentar (nodeid):
- `tests/test_timesfm_criteria.py::TimesFmCriteriaStrengthOrbMomentumTests.test_missing_bar_blockers_are_na_not_fail` — subTest dos três códigos; status `na`; Y não os conta.
- `tests/test_timesfm_criteria.py::TimesFmCriteriaStrengthOrbMomentumTests.test_missing_bar_blocker_excluded_from_percent_gate` — com os outros critérios em `na` e só esse bloqueio, `evaluate_minimum` no modo percentual não recusa por esse item (Y não cresce). O caso `NO_ORB_BREAKOUT` continua `fail`.
- `tests/test_timesfm_criteria.py::TimesFmCriteriaStrengthOrbMomentumTests.test_enqueue_once_and_worker_call_evaluate_signal_criteria` — lê o fonte dos dois módulos e afirma a mesma chamada; não cria avaliador novo.

Não alterar nesta task o relógio de `test_orb_today_session_matching_side_passes` (isso é F1.3 / F1.5).

executor_prompt: |
  Estender `_orb_na_blockers` com os três códigos que `day_radar.assess` já emite para falta de dado. Não copiar a função. Não editar a fila nem o worker. Não inventar limiar. LIVE_TRADING_ENABLED permanece false. Não ligar PAPER_*. Não importar paper gateway neste módulo (o teste `test_module_does_not_import_paper_gateway_queue` segue verde).
  guardrail_contract:
    - class: tests
      guardrails:
        - id: f036-missing-bars-na
          target: src/timesfm_criteria.py
          check: UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest tests.test_timesfm_criteria.TimesFmCriteriaStrengthOrbMomentumTests.test_missing_bar_blockers_are_na_not_fail tests.test_timesfm_criteria.TimesFmCriteriaStrengthOrbMomentumTests.test_missing_bar_blocker_excluded_from_percent_gate tests.test_timesfm_criteria.TimesFmCriteriaStrengthOrbMomentumTests.test_enqueue_once_and_worker_call_evaluate_signal_criteria
          pass_condition: exit 0; os três códigos são na; NO_ORB_BREAKOUT continua fail

### Task F1.1 — Descartar percentual de risco ilegível ao carregar

**Entrega:** Um percentual de risco gravado de forma ilegível deixa de valer. A perda volta ao teto fixo de 50 reais. Um valor antigo acima de 3% continua limitado a 3%.
**Como conferir:** Com percentual inválido no arquivo, o cálculo usa o mesmo teto de quando o percentual está vazio. Com percentual antigo acima de 3%, o cálculo continua em 3% e o arquivo não é reescrito.
**Por quê:** O carregamento copia o arquivo sem passar pelos validadores do salvamento. Um valor não numérico atravessa a comparação com o teto e a perda deixa de ser um número.

depends_on: []

**Achado:** F-037. Severidade baixa. Tamanho M porque o texto do achado («mesmo validador e, se der erro, o padrão») apagaria o teto de 3% já fechado em F-032. A task separa os dois casos.

**Aceite:** Valor ilegível de `risk_pct` (não numérico, infinito, negativo, zero, booleano) vira `None` só na memória. `resolve_max_loss_usd` segue o ramo já existente de `risk_pct is None` e usa `_DEFAULT_RISK_BRL` (50) dividido pelo câmbio. Valor numérico acima de `RISK_PCT_MAX` (3.0) permanece no objeto carregado para o grampo `RISK_PCT_CLAMPED` (linhas 286–289) continuar. O arquivo não é reescrito no carregamento. Os outros campos conhecidos usam o mesmo validador do salvamento e, em `ValueError`, o valor de `DEFAULT_SETTINGS`. Não criar teto novo.

**Detalhe técnico**

Arquivos: `src/operation_params.py` (`load_settings` 67–81; validadores 84–162; `save_settings` 164–190; `resolve_max_loss_usd` 271–291), `tests/test_operation_params.py`.

**ANTES:** `load_settings` atribui `out[key] = val` para qualquer chave em `_KNOWN_KEYS`. `resolve_max_loss_usd` faz `float(risk_pct)` e só grampeia se `pct > RISK_PCT_MAX`. `nan > 3.0` é falso em Python, então o limite de perda vira não-numérico. O salvamento já rejeita esses valores (`_reject_non_number`, `_validate_risk_pct`).

**DEPOIS:** Depois de ler o objeto, cada chave conhecida passa pelo mesmo validador que `save_settings` já usa (`_validate_stop_pct`, `_validate_positive` para `target_r` e `min_reward_risk`, `_validate_risk_pct`, `_validate_structure_detector`, `_validate_structure_pivot`, `_validate_structure_zigzag_m`, `_validate_structure_atr_k`, `_validate_structure_queue`). `ValueError` com texto `RISK_PCT_ABOVE_MAX` não troca o número por `None`. Qualquer outro `ValueError` troca a chave pelo padrão (`risk_pct` padrão é `None`). Não gravar o arquivo aqui. Não mudar `RISK_PCT_MAX`. Não mudar `_DEFAULT_RISK_BRL`.

O teste já existente `tests/test_operation_params.py::OperationRiskBudgetTests.test_legacy_file_above_ceiling_is_clamped_in_sizing` tem de continuar verde (arquivo com `risk_pct` 10, patrimônio 10000, câmbio 5, perda 60 dólares e nota `RISK_PCT_CLAMPED`).

reuse_targets:
- component: `src/operation_params.py::_validate_risk_pct`
  reuse_as: call
  convergence_check: `rg "_validate_risk_pct" src/operation_params.py`
- component: `src/operation_params.py::resolve_max_loss_usd` (grampo `RISK_PCT_CLAMPED`)
  reuse_as: call
  convergence_check: `rg "RISK_PCT_CLAMPED" src/operation_params.py`

Testes a acrescentar (nodeid):
- `tests/test_operation_params.py::OperationParamsInvalidNumberTests.test_loaded_nan_risk_pct_uses_fixed_fifty_and_leaves_file`
- `tests/test_operation_params.py::OperationParamsInvalidNumberTests.test_loaded_negative_and_non_numeric_fields_use_defaults`
- Manter `tests/test_operation_params.py::OperationRiskBudgetTests.test_legacy_file_above_ceiling_is_clamped_in_sizing`

executor_prompt: |
  Sanitizar em memória o que `load_settings` leu, com os validadores que `save_settings` já chama. Erro `RISK_PCT_ABOVE_MAX` preserva o número para o grampo existente. Qualquer outro ValueError usa `DEFAULT_SETTINGS` daquela chave. `risk_pct` inválido fica `None` e o cálculo cai no teto fixo de R$50 já escrito. Não reescrever o JSON no carregamento. Não alterar `RISK_PCT_MAX`. LIVE_TRADING_ENABLED permanece false. Não ligar PAPER_*.
  guardrail_contract:
    - class: tests
      guardrails:
        - id: f037-load-sanitize-keeps-clamp
          target: src/operation_params.py
          check: UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest tests.test_operation_params.OperationParamsInvalidNumberTests.test_loaded_nan_risk_pct_uses_fixed_fifty_and_leaves_file tests.test_operation_params.OperationParamsInvalidNumberTests.test_loaded_negative_and_non_numeric_fields_use_defaults tests.test_operation_params.OperationRiskBudgetTests.test_legacy_file_above_ceiling_is_clamped_in_sizing
          pass_condition: exit 0; NaN não permanece; arquivo com 10% continua grampeado em 3%

### Task F1.2 — Recusar corpo que não é objeto sem gravar a configuração

**Entrega:** Enviar uma lista ou um número no lugar do formulário da operação passa a ser recusado, e uma recusa não cria o arquivo de configuração.
**Como conferir:** O pedido com lista ou número volta recusado. Se o arquivo ainda não existia, ele continua ausente. Um formulário válido continua gravando.
**Por quê:** Hoje a lista e o número viram formulário vazio e a resposta é sucesso. Além disso, a cópia do stop antigo grava o arquivo antes da validação, então uma recusa pode criar a configuração.

depends_on: [F1.1]

**Achado:** F-038. Severidade baixa.

**Aceite:** Corpo JSON que não é objeto responde 400 com `reject_code` `INVALID_BODY` e não cria `intelligence/operation_settings.json`. Corpo vazio (sem bytes) continua objeto vazio e sucesso, como hoje. Objeto inválido continua 400 e também não cria o arquivo quando ele ainda não existe. A cópia do stop do TimesFM para a memória, quando o arquivo da operação não existe, continua. A gravação dessa cópia só ocorre num salvamento que passou na validação, ou numa leitura normal que não está no meio de um salvamento. Não mudar a rota de configuração do TimesFM nesta task (ela tem o mesmo disfarce, fora do achado).

**Detalhe técnico**

Arquivos: `src/v4_web_dashboard.py` (rota `POST /api/operation/settings`, linhas 1853–1872), `src/operation_params.py` (`save_settings` 164–170 chama `load_settings` antes dos validadores; `_maybe_copy_timesfm_stop` 44–64 grava o arquivo), `tests/test_n95_execute_panel.py`. Não editar `tests/test_operation_params.py` (é da F1.1).

Não existe rota `POST /api/operation`. O contrato real é `POST /api/operation/settings`.

**ANTES:** Linha 1868 faz `body if isinstance(body, dict) else {}`. `save_settings` já levanta `INVALID_BODY` se o corpo não for objeto (linhas 165–166), mas o painel esconde isso. `read_operation_settings_body` (658–671) devolve `{}` quando não há bytes, e o JSON analisado quando há corpo. `load_settings`, se o arquivo não existe, chama `_maybe_copy_timesfm_stop`, que grava `operation_settings.json` (linhas 60–63) antes de `save_settings` validar.

**DEPOIS:** Passar `body` sem trocar não-objeto por `{}`. O `ValueError` já vira 400 na linha 1869–1870. Em `save_settings`, ler com cópia só em memória (`persist` falso). Validar. Só então o `write_text` que já existe grava. Leitura normal (painel, cálculo de perda) mantém a gravação única da cópia, para `test_one_shot_copy_timesfm_stop_when_operation_empty` seguir vendo `stop_pct` 1.25. Não criar validador novo.

reuse_targets:
- component: `src/operation_params.py::save_settings` (`INVALID_BODY`)
  reuse_as: call
  convergence_check: `rg "INVALID_BODY" src/operation_params.py src/v4_web_dashboard.py`
- component: `src/operation_params.py::_maybe_copy_timesfm_stop`
  reuse_as: extend
  convergence_check: `rg "_maybe_copy_timesfm_stop" src/operation_params.py`

Testes a acrescentar (nodeid):
- `tests/test_n95_execute_panel.py::N95ExecuteEndpointHttpTests.test_operation_settings_non_object_body_returns_400_and_creates_no_file` — corpos `[]` e `5`, status 400, `reject_code` `INVALID_BODY`, arquivo ausente mesmo com `timesfm_settings.json` contendo `stop_pct`. A classe que já contém `test_operation_settings_json_nan_and_infinity_return_400` é `N95ExecuteEndpointHttpTests` (linha 250). Não criar outra classe.
- Completar o caso: objeto com `target_r` inválido e arquivo ainda ausente também não cria o arquivo (pode ser o mesmo teste com subTest, ou `test_operation_settings_reject_does_not_persist_timesfm_copy`).

O teste já existente `test_operation_settings_json_nan_and_infinity_return_400` segue 400 e não altera o arquivo que já existia.

executor_prompt: |
  Parar de transformar corpo que não é objeto em `{}` na rota `POST /api/operation/settings`. Deixar `save_settings` levantar `INVALID_BODY`. Na gravação, carregar a cópia do stop só em memória e persistir depois da validação. Leitura fora do salvamento pode continuar gravando a cópia única. Não mexer em `POST /api/timesfm/settings`. LIVE_TRADING_ENABLED permanece false. Não ligar PAPER_*.
  guardrail_contract:
    - class: tests
      guardrails:
        - id: f038-non-object-400-no-file
          target: src/v4_web_dashboard.py
          check: UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest tests.test_n95_execute_panel
          pass_condition: exit 0; lista e número recebem 400 INVALID_BODY; arquivo novo não aparece

### Task F1.3 — Manter o radar em 15 minutos e ignorar relatório fora do horário

**Entrega:** Um intervalo inválido não derruba o radar nem dispara busca sem pausa. Fora do horário em que o radar busca cotação, o critério de abertura não usa o último resultado do dia.
**Como conferir:** Texto ou zero no intervalo voltam a 15 minutos e o laço continua. Depois do fechamento, um resultado do mesmo dia deixa de contar como atendido ou reprovado.
**Por quê:** Texto no intervalo encerra o laço em silêncio. Zero busca cotação sem espera. O leitor só compara a data, então o último atendido ou reprovado vale até a meia-noite mesmo com o laço parado.

depends_on: [F1.0]

**Achado:** F-039. Severidade baixa.

**Aceite:** `DAY_RADAR_INTERVAL_SEC` não numérico ou `0` vira `900`, que já é o padrão da linha 55. Não inventar outro piso nem outro teto. `1` ou mais, se for inteiro, permanece (o operador escolheu). Fora de `day_radar._quotes_due`, `_orb_status` devolve `na` e `orb_execution_setup_for_forecast` devolve `None`, mesmo com `session` igual à data de Nova York. Dentro da janela, a data e os bloqueios continuam como estão. Não copiar o par de horas `(9, 50)`–`(16, 0)` para o critério. Não chamar a rede no leitor.

**Detalhe técnico**

Arquivos: `scripts/v4_ops_main.sh` (`set -eu` linha 4; `_day_radar_supervisor` 54–61), `src/timesfm_criteria.py` (`_orb_status` 239–244 e `orb_execution_setup_for_forecast` 209–212 hoje só comparam a data), `tests/test_v4_ops_layout.py`, `tests/test_timesfm_criteria.py`.

`day_radar._quotes_due` (linhas 20–21) já é dia útil e `_ny_orb_clock_open` (linhas 16–17). Reusar essa função com o relógio de Nova York de agora. Não criar hora nova.

O laço está em segundo plano. `sleep` com texto falha, e com `set -eu` o subshell morre porque o `sleep` não tem `|| true`. `sleep 0` sucede e o laço gira sem pausa. O `|| true` da linha 59 fica só no comando do radar, como hoje.

**ANTES:** `interval="${DAY_RADAR_INTERVAL_SEC:-900}"` e `sleep "${interval}"`. Leitor: sessão diferente de hoje → `na`; sessão de hoje → segue para bloqueio ou setup.

**DEPOIS:** Normalizar o intervalo no próprio script, antes do `sleep`: vazio, texto ou zero → `900`. Introduzir um único relógio interno (por exemplo `_ny_now`) usado pela data de sessão e pela chamada a `_quotes_due`. Se `_quotes_due` for falso, `na` / `None` antes de ler o setup. Congelar esse relógio nos testes que hoje esperam atendido ou reprovado, numa terça dentro da janela já usada no arquivo (`2026-10-27` 11:00 America/New_York). Sem isso a suíte quebra fora do horário (o leitor passaria a olhar a hora real).

Testes existentes que esperam `pass` ou `fail` e precisam do relógio congelado dentro da janela:
- `test_orb_inside_window_no_setup_fails`
- `test_orb_long_only_legacy_setup_short_fails_long_passes`
- `test_orb_short_side_uses_research_setups`
- `test_orb_session_from_market_time_ny`
- `test_orb_today_session_matching_side_passes` (hoje usa `datetime.now` na linha 503; trocar pelo relógio fixo — isto também cobre o item de F-041 sobre essa linha)
- `test_orb_reads_run_output_breakout_and_outside_window` (a metade que espera pass/fail)

Testes que já esperam `na` (arquivo ausente, `OUTSIDE_ORB_WINDOW`, `MARKET_DATA_UNAVAILABLE`, sessão errada) continuam `na` com ou sem a janela.

reuse_targets:
- component: `src/day_radar.py::_quotes_due`
  reuse_as: call
  convergence_check: `rg "_quotes_due" src/timesfm_criteria.py`
- component: padrão `900` de `DAY_RADAR_INTERVAL_SEC`
  reuse_as: extend
  convergence_check: `rg "DAY_RADAR_INTERVAL_SEC" scripts/v4_ops_main.sh`

Testes a acrescentar (nodeid):
- `tests/test_v4_ops_layout.py::V4OpsLayoutTests.test_day_radar_interval_non_numeric_and_zero_use_900` — executa a função do script num `sh -c` isolado (não dar source no arquivo inteiro: o final sobe os supervisores). Casos: `abc`, `0`, vazio → `900`. Inteiro positivo permanece. `set -eu` não aborta.
- `tests/test_timesfm_criteria.py::TimesFmCriteriaStrengthOrbMomentumTests.test_same_session_outside_quotes_window_is_na` — sessão de hoje, setup presente, relógio 2026-10-27 09:40 e também 16:00 e um sábado 11:00 → `na`. 11:00 de terça com setup → `pass`. Sem `urlopen`.
- `tests/test_timesfm_criteria.py::TimesFmCriteriaStrengthOrbMomentumTests.test_execution_setup_outside_quotes_window_returns_none`

executor_prompt: |
  No laço do radar, texto e zero em `DAY_RADAR_INTERVAL_SEC` voltam ao 900 já escrito. No leitor, chamar `day_radar._quotes_due` com o agora de Nova York; fora disso, `na` e sem setup de execução. Não copiar a hora para `timesfm_criteria.py`. Congelar o relógio dos testes que esperam pass ou fail. LIVE_TRADING_ENABLED permanece false. Não ligar PAPER_*. O comando do radar continua com `|| true`. Não adicionar `dual-daemon` ao script.
  guardrail_contract:
    - class: tests
      guardrails:
        - id: f039-interval-and-window
          target: scripts/v4_ops_main.sh
          check: UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest tests.test_v4_ops_layout.V4OpsLayoutTests.test_day_radar_interval_non_numeric_and_zero_use_900 tests.test_timesfm_criteria.TimesFmCriteriaStrengthOrbMomentumTests.test_same_session_outside_quotes_window_is_na tests.test_timesfm_criteria.TimesFmCriteriaDayRadarIntegrationTests
          pass_condition: exit 0; não há literal novo de hora em timesfm_criteria.py; rg "_quotes_due" src/timesfm_criteria.py encontra a chamada

### Task F1.4 — Impedir o processo antigo de substituir o relatório do dia

**Entrega:** O processo antigo de radar deixa de gravar por cima do relatório que o serviço principal usa, e a documentação deixa de mandar subir os dois.
**Como conferir:** A documentação do radar duplo aponta o serviço que a imagem já sobe. O processo antigo, se alguém ainda o iniciar, grava outro arquivo e não o relatório do critério de abertura.
**Por quê:** Esse processo chama o radar do dia sem caminho e sem a lista de símbolos. O padrão atual é o mesmo arquivo do laço principal. Os dois textos ainda mandam usar esse processo como comando do painel e ainda citam o caminho antigo.

depends_on: []

**Achado:** F-040. Severidade baixa. Segue a recomendação D2-A. Se o operador escolher D2-B antes de executar, o pai troca só o caminho de saída e o texto da documentação. Não implementar as duas.

**Aceite:** `v4_ops_main.sh` e o `CMD` do `Dockerfile` não ganham `dual-daemon`. `day_run` é chamado com símbolos lidos de `DAY_SYMBOLS` (o mesmo padrão `DEFAULT` de `day_radar.py`) e com `output` explícito `{DASHBOARD_ROOT}/day/dual-daemon.json` (fallback `/app/reports`, o mesmo de `_default_output_path`). O leitor do critério continua só em `day/latest.json`. Swing permanece no caminho que o processo já usa. Documentos em inglês: o comando da imagem é `v4-ops`; não rodar `dual-daemon` junto do laço; a saída do dia desse processo não é `day/latest.json`. `NO_TRADE` e zero ordens permanecem.

**Detalhe técnico**

Confirmação nesta árvore (produção do repositório, não do EasyPanel ao vivo):
- `Dockerfile` linha 30 e `Dockerfile.demo` linha 12: `CMD` é `v4-ops`.
- `scripts/v4_ops_main.sh` 54–61 e 109–111 sobem `day-radar` para `${DASHBOARD_ROOT}/day/latest.json`. Não citam `dual_daemon`.
- `scripts/run.sh` 10–12 expõe `v4-ops`; 221–223 expõe `dual-daemon` como comando opcional, não como padrão.
- `src/dual_daemon.py` linha 24: `day_run()` sem argumentos.
- `day_radar.run` (linha 107) usa `DEFAULT` quando `symbols` é `None`, então ignora `DAY_SYMBOLS`. O `main` (linhas 137–140) lê `DAY_SYMBOLS`. A saída padrão (linhas 87–89) é `$DASHBOARD_ROOT/day/latest.json`.
- `DUAL_RADAR.md` linhas 5 e 10 e `DUAL_LONG_SHORT.md` linhas 16–18 ainda citam `/app/reports/day/latest.json` e o comando `dual-daemon`.

**ANTES:** `result=day_run()`. Documentos mandam EasyPanel iniciar `dual-daemon` e apontam a saída para `/app/reports/day/latest.json`.

**DEPOIS:** chamada explícita, reusando `run` e `DEFAULT`. Saída `day/dual-daemon.json` debaixo do mesmo `DASHBOARD_ROOT`. Documentos corrigidos. Sem segundo laço no `v4-ops`.

reuse_targets:
- component: `src/day_radar.py::run` e `DEFAULT`
  reuse_as: call
  convergence_check: `rg "day_run\\(" src/dual_daemon.py`
- component: `DASHBOARD_ROOT` já usado em `_default_output_path`
  reuse_as: mirror_shape
  convergence_check: `rg "dual-daemon.json" src/dual_daemon.py`

Testes a acrescentar (nodeid):
- `tests/test_dual_daemon.py::DualDaemonOutputTests.test_day_run_gets_explicit_output_and_day_symbols` — não entra em laço infinito: patch em `dual_daemon.day_run` e `dual_daemon.swing_run`, patch em `time.sleep` para encerrar depois do primeiro ciclo, relógio numa terça com minuto entre 570 e 959. Afirma `output` terminando em `day/dual-daemon.json`, símbolos vindos de `DAY_SYMBOLS`, e que o output não é `day/latest.json`. Sem rede. `LIVE_TRADING_ENABLED=false`.

executor_prompt: |
  Implementar só D2-A. Passar símbolos e output na chamada `day_run` que já existe. Output explícito em `day/dual-daemon.json` sob `DASHBOARD_ROOT`. Atualizar `DUAL_RADAR.md` e `DUAL_LONG_SHORT.md` em inglês: imagem sobe `v4-ops`; não rodar os dois; o critério não lê o arquivo do processo antigo. Não acrescentar o processo ao `v4_ops_main.sh` nem ao Dockerfile. Não mover o swing. LIVE_TRADING_ENABLED permanece false. Não ligar PAPER_*.
  guardrail_contract:
    - class: tests
      guardrails:
        - id: f040-explicit-output
          target: src/dual_daemon.py
          check: UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest tests.test_dual_daemon
          pass_condition: exit 0; a chamada não usa day/latest.json; v4_ops_main.sh segue sem dual_daemon

### Task F1.5 — Cobrir os testes que a validação deixou de fora

**Entrega:** Os casos que a validação apontou passam a ter teste: dia que não é pregão, adiamento que continua adiado, status do diário em português, e zero ordens fora da janela e no fim de semana.
**Como conferir:** Cada caso novo falha se o comportamento voltar atrás. O teste da sessão de hoje não depende mais da hora em que a suíte roda.
**Por quê:** A validação mostrou buracos ao redor de comportamento que o código já tem ou que F1.0 e F1.3 corrigem. Sem esses testes, a próxima suíte não segura a regressão.

depends_on: [F1.0, F1.3]

**Achado:** F-041. Severidade baixa.

**Aceite:** Só testes. Nenhum limiar. Nenhum texto novo de painel: usar os rótulos que já existem. O relógio fixo de `test_orb_today_session_matching_side_passes` fica como F1.3 deixou (sem `datetime.now`). Esta task acrescenta o caso `NOT_A_WEEKDAY` se F1.3 não tiver acrescentado.

**Detalhe técnico**

Arquivos (somente testes):
- `tests/test_timesfm_criteria.py` — `NOT_A_WEEKDAY` já é `na` em `_orb_na_blockers` (linha 180) e não tem teste. `test_orb_today_session_matching_side_passes` (linha 503) usa `datetime.now`; F1.3 troca isso. Não reabrir o assert de pass.
- `tests/test_n95_verifier_fixes.py` — `N95SituationJournalTests` só faz `assertNotEqual(..., 'adiada para abertura')` (linhas 165, 198, 275) nos casos em que o adiamento foi liberado. Falta o caso em que o evento `DEFERRED_UNTIL_OPEN` permanece. O rótulo já nasce em `panel_ops_data._label_from_worker_result` (linhas 964–965) e em `build_timesfm_execute_situation_index` (linhas 1008–1012).
- `tests/test_n94_criteria_xyz_display.py` — a tabela de anotações já passa o status por `_journal_status_pt` (`panel_ops_html.py` 1446–1465 e 1533). Não há assert dos três textos. Classe `N94PanelAndJournalTests` já renderiza a página de sinais.
- `tests/test_day_radar.py` — `test_run_zero_orders` (linha 56) afirma `broker_orders_sent == 0`. `test_run_outside_orb_skips_fetch` (59–69) e `test_run_weekend_skips_fetch` (70–78) não afirmam.

reuse_targets:
- component: `src/panel_ops_html.py::_journal_status_pt`
  reuse_as: call
  convergence_check: `rg "_JOURNAL_STATUS_PT" src/panel_ops_html.py`
- component: `src/panel_ops_data.py::build_timesfm_execute_situation_index`
  reuse_as: call
  convergence_check: `rg "adiada para abertura" tests/test_n95_verifier_fixes.py`

Testes a acrescentar (nodeid):
- `tests/test_timesfm_criteria.py::TimesFmCriteriaStrengthOrbMomentumTests.test_not_a_weekday_blocker_is_na`
- `tests/test_n95_verifier_fixes.py::N95SituationJournalTests.test_open_defer_stays_adiada_para_abertura` — só o evento `DEFERRED_UNTIL_OPEN` (e o resultado do worker com o mesmo status), sem `DEFERRED_RELEASED` / `DEFERRED_CLOSE_RELEASED`. `assertEqual` com `adiada para abertura`. Os testes que limpam o rótulo permanecem.
- `tests/test_n94_criteria_xyz_display.py::N94PanelAndJournalTests.test_journal_status_portuguese_queued_blocked_deferred` — três linhas de diário com `result.status` `QUEUED`, `BLOCKED` e `DEFERRED_UNTIL_OPEN`. O HTML contém `na fila`, `recusada` e `adiada para abertura`.
- Estender `tests/test_day_radar.py::DayRadarTests.test_run_outside_orb_skips_fetch` e `test_run_weekend_skips_fetch` com `broker_orders_sent == 0`. Não chamar rede real (o `fetch` injetado já existe).

executor_prompt: |
  Só testes, nas classes que já existem, mais os asserts de zero ordens nos dois casos do radar. Não criar rótulo novo. Não usar datetime.now no caso da sessão. LIVE_TRADING_ENABLED permanece false. Não ligar PAPER_*. Não tratar status HTTP nem fila de pesquisa como execução.
  guardrail_contract:
    - class: tests
      guardrails:
        - id: f041-gaps
          target: tests/test_n95_verifier_fixes.py
          check: UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest tests.test_timesfm_criteria.TimesFmCriteriaStrengthOrbMomentumTests.test_not_a_weekday_blocker_is_na tests.test_n95_verifier_fixes.N95SituationJournalTests.test_open_defer_stays_adiada_para_abertura tests.test_n94_criteria_xyz_display.N94PanelAndJournalTests.test_journal_status_portuguese_queued_blocked_deferred tests.test_day_radar.DayRadarTests.test_run_outside_orb_skips_fetch tests.test_day_radar.DayRadarTests.test_run_weekend_skips_fetch
          pass_condition: exit 0

### Task F1.6 — Fechar os achados depois da suíte completa

**Entrega:** Os seis achados ficam marcados como corrigidos, cada um com o teste que o segura, e a suíte completa foi rodada de verdade.
**Como conferir:** Na lista de achados, F-036 a F-041 deixam de estar abertos. O relatório da suíte entra na nota da validação, com a contagem que o comando imprimiu.
**Por quê:** A validação deixou os achados abertos de propósito. Fechar sem a suíte repetiria o buraco que a própria validação apontou.

depends_on: [F1.0, F1.1, F1.2, F1.3, F1.4, F1.5]

**Achados:** F-036, F-037, F-038, F-039, F-040, F-041.

**Aceite:** Único arquivo de produto desta task: `docs/FINDINGS.md`. Status `corrigido` no índice, no mesmo estilo das linhas F-027 em diante, citando os nodeids das tasks F1.0–F1.5. Uma linha na nota «N96 / validação 2026-12-14» com a contagem real da suíte. Não inventar a contagem. Não marcar `fechado` no lugar de `corrigido`. Não apagar achados anteriores.

**Detalhe técnico**

Comando, na raiz do repositório:

`UPSTREAM_DIR=/home/igor/cursor/trading-lab/vendor/day-trader-skill PYTHONPATH=src python3 -m unittest discover -s tests`

Baseline informado pelo operador nesta árvore, antes desta sprint: 1113 OK, 22 skipped. O executor registra o número que sair. Não reduzir skipped apagando teste. Não tratar HTTP 200, `PAPER_GATEWAY_QUEUE_ONLY` ou `OK_RESEARCH_ONLY` como execução.

Nodeids que a nota deve citar (os que as tasks criaram ou estenderam):
- F-036: `test_missing_bar_blockers_are_na_not_fail`, `test_missing_bar_blocker_excluded_from_percent_gate`, `test_enqueue_once_and_worker_call_evaluate_signal_criteria`
- F-037: `test_loaded_nan_risk_pct_uses_fixed_fifty_and_leaves_file`, `test_loaded_negative_and_non_numeric_fields_use_defaults`, mais o grampo já existente `test_legacy_file_above_ceiling_is_clamped_in_sizing`
- F-038: `test_operation_settings_non_object_body_returns_400_and_creates_no_file`
- F-039: `test_day_radar_interval_non_numeric_and_zero_use_900`, `test_same_session_outside_quotes_window_is_na`, `test_execution_setup_outside_quotes_window_returns_none`
- F-040: `test_day_run_gets_explicit_output_and_day_symbols`
- F-041: `test_not_a_weekday_blocker_is_na`, `test_open_defer_stays_adiada_para_abertura`, `test_journal_status_portuguese_queued_blocked_deferred`, `test_run_outside_orb_skips_fetch`, `test_run_weekend_skips_fetch`

executor_prompt: |
  Rodar a suíte completa com o comando acima. Só então atualizar as seis linhas do índice e a nota da N96. Não editar src, tests, ROADMAP nem .cursorsession nesta task. LIVE_TRADING_ENABLED permanece false.

### Leituras

| Artefato | Trecho / linhas |
|----------|-----------------|
| `docs/FINDINGS.md` | Índice F-036..F-041 (linhas 46–51) e a nota «N96 / validação 2026-12-14» |
| `src/timesfm_criteria.py` | `_orb_na_blockers`, `_orb_status`, `orb_execution_setup_for_forecast`, `evaluate_signal_criteria`, `evaluate_minimum`, `_score_fields_from_items` |
| `src/day_radar.py` | `assess` (`OPENING_BARS_MISSING`, `OPENING_BARS_DUPLICATED`, `NO_COMPLETED_CONFIRMATION_BAR`), `_quotes_due`, `_default_output_path`, `main` com `DAY_SYMBOLS` |
| `src/timesfm_scan.py` | `enqueue_once` chama `evaluate_signal_criteria` |
| `src/tradingview_worker.py` | `_continue_after_validate` chama `evaluate_signal_criteria` |
| `src/operation_params.py` | `load_settings`, `_maybe_copy_timesfm_stop`, `_validate_risk_pct`, `RISK_PCT_MAX`, `save_settings`, `resolve_max_loss_usd` |
| `src/v4_web_dashboard.py` | `POST /api/operation/settings` e `read_operation_settings_body` |
| `scripts/v4_ops_main.sh` | `set -eu` e `_day_radar_supervisor` |
| `src/dual_daemon.py` | `day_run()` sem argumentos |
| `scripts/run.sh` | comandos `v4-ops` e `dual-daemon` |
| `Dockerfile` | `CMD` `v4-ops` e `UPSTREAM_COMMIT` |
| `DUAL_RADAR.md` | saída `/app/reports/day/latest.json` e comando `dual-daemon` |
| `DUAL_LONG_SHORT.md` | comando `dual-daemon` e `/app/reports/day/latest.json` |
| `src/panel_ops_html.py` | `_JOURNAL_STATUS_PT` |
| `src/panel_ops_data.py` | `_label_from_worker_result` e `build_timesfm_execute_situation_index` |
| `tests/test_timesfm_criteria.py` | `test_orb_today_session_matching_side_passes` e a classe `TimesFmCriteriaStrengthOrbMomentumTests` |
| `tests/test_n95_verifier_fixes.py` | `N95SituationJournalTests` (`assertNotEqual` de `adiada para abertura`) |
| `tests/test_day_radar.py` | `test_run_zero_orders`, `test_run_outside_orb_skips_fetch`, `test_run_weekend_skips_fetch` |
| `tests/test_operation_params.py` | `test_legacy_file_above_ceiling_is_clamped_in_sizing` |
| `tests/test_n95_execute_panel.py` | `test_operation_settings_json_nan_and_infinity_return_400` |
| `tests/test_v4_ops_layout.py` | `test_day_radar_supervisor_wiring` e `test_dockerfile_default_is_v4_ops` |
| `AGENTS.md` | `## GIT FIRST — mandatory pre-development gate` |
| `ENGINEERING_RULES.md` | `# Engineering rule 1 — REUSE FIRST` |
| `.cursor/rules/10-general.mdc` | `## 4. Live trading` e `## 5. Evidence` |
| `.cursor/rules/20-backend-python.mdc` | `## 4. Strategy phase` |

Git First nesta rodada: sem rede, o `main` atual de `Jakeschincariol/day-trader-skill` no GitHub não foi lido. O checkout local `vendor/day-trader-skill` está em `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`, igual ao `ARG UPSTREAM_COMMIT` do `Dockerfile`. Nenhuma task chama `src/original.py` nem reescreve `trader-entry`, `trader-exit`, `trader-budget`, `trader-risk` ou `trader-scanner`. O buraco é só do Trading Lab (critério, parâmetros, painel, laço, documentação e testes).

### Contratos afetados

`POST /api/operation/settings` (não há rota `POST /api/operation`).

Corpo JSON que não é objeto (`[]`, número, `null`, texto) hoje entra como `{}` e responde 200. Passa a responder **400** com `reject_code: INVALID_BODY`. Corpo sem bytes continua `{}` e 200. Objeto inválido continua 400. Recusa com arquivo ainda ausente **não cria** `intelligence/operation_settings.json`, mesmo que exista stop antigo do TimesFM para copiar.

Fora deste contrato: `POST /api/timesfm/settings` ainda transforma não-objeto em `{}` e responde 422. Não entra nesta sprint.

Nenhuma tabela de banco. Nenhum contrato entre repositórios.

### Assumido

Nenhuma.

### Decisões do operador (2026-12-14)

- **D1 = dentro do PR #123**, antes do merge. Uma build só.
- **D2 = D2-A.** O operador escolheu depois da explicação do processo antigo.
- **Escopo = as sete tasks** (F-036..F-041), com F-036 e F-037 primeiro.

### Decisões (texto original do plano)

**D1 — Onde entregar a F1.** Recomendação: dentro do PR #123, nesta branch, antes do merge. O operador pediu uma build só. O PR #123 está aberto com o pacote da N99 e ainda não foi mergeado; F-036 a F-041 são correção dessa mesma árvore. Uma frente nova depois do merge seriam dois deploys. Custo: o PR #123 cresce estes consertos e a revisão fica maior. Este plano não faz merge.

**D2 — F-040, processo antigo de radar.** O repositório não sobe `dual-daemon` na imagem (`CMD` é `v4-ops`, e o laço do dia já grava `day/latest.json`). O comando real do EasyPanel não foi conferido (sem rede e sem credencial).

- Recomendação **D2-A** (é o texto da F1.4): não ligar o processo antigo no serviço principal. Documentação deixa de mandar usá-lo no lugar do `v4-ops`. Se alguém ainda o iniciar, a saída do dia é `day/dual-daemon.json`, não o arquivo que o critério lê. Motivo: o arquivo do critério fica com um dono só.
- **D2-B**, só se o operador confirmar que o serviço no ar ainda é `dual-daemon` e é o único a gravar o dia: aí a saída explícita é `$DASHBOARD_ROOT/day/latest.json`, os símbolos vêm de `DAY_SYMBOLS`, e o laço `DAY_RADAR_AUTOSTART` não pode rodar junto. Não implementar B enquanto essa confirmação não existir.

Trava já decidida, não é pergunta: arquivo antigo com percentual acima de 3% continua limitado a 3% no cálculo. Não volta para 50 reais. Isso está na F1.1 para não reabrir F-032.

### Não verificado

- `main` do GitHub de `day-trader-skill` (sem rede). Vale o pin local citado em Leituras.
- Comando de start ao vivo no EasyPanel (sem rede, sem credencial). D2 fica em aberto por isso.
- PR #123 não foi relido na API. O plano usa o que o operador informou: aberto, com o pacote da N99, não mergeado. Nesta máquina a branch local é `feat/zigzag-structure`, HEAD `82a4ce6`, 20 commits à frente de `origin/feat/zigzag-structure`. O remoto `front/sinais-raw-path` não foi consultado.
- Conteúdo do `operation_settings.json` de produção. O achado F-037 já diz que o arquivo de produção não foi verificado. A correção é no carregamento, para qualquer arquivo ilegível.
- A suíte não foi reexecutada nesta escrita. A baseline 1113 OK e 22 skipped é a informada pelo operador.
