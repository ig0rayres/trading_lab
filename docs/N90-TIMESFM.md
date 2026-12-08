# TimesFM no Trading Lab (N90)

## O que faz

- **Anotação (sempre):** cada ordem processada pelo `tv-worker` ganha um campo `timesfm` no journal (`concorda` / `discorda` / `neutro` / `sem_previsao`). Nunca bloqueia a ordem.
- **Varredura:** job `timesfm-scan` lê o universo (`config/universe.json` + símbolos recentes do journal processado), roda o modelo e grava `intelligence/timesfm_forecasts_latest.json`.
- **Fonte de sinal (opcional):** com interruptor ligado e critérios numéricos preenchidos, `timesfm-enqueue` coloca tickets na mesma fila TV que o C2 demo — passando por Gate A/B e demo como hoje.

## Variáveis de ambiente (nomes apenas)

| Variável | Uso |
|----------|-----|
| `TIMESFM_ENABLED` | `true` / `1` / `yes` — habilita checkpoint e supervisor de scan |
| `TIMESFM_CHECKPOINT` | Ex.: `google/timesfm-2.5-200m-pytorch` |
| `TIMESFM_HORIZON` | Opcional; barras à frente (default 8) |
| `TIMESFM_SCAN_INTERVAL_SEC` | Intervalo do supervisor (default 900) |
| `HF_HOME` | Cache Hugging Face (imagem: `/app/reports/.cache/huggingface`) |
| `DASHBOARD_ROOT` | Raiz dos relatórios (`/app/reports`) |
| `SIGNAL_COPY_SECRET` | Assinatura HMAC dos tickets |
| `USD_BRL_REFERENCE` | FX para validação de risco |

## Primeira execução

Após rebuild da imagem com `timesfm` + `torch` CPU, a primeira varredura baixa os pesos do checkpoint para o volume em `HF_HOME`. Reserve RAM adequada para inferência CPU.

## Critérios no painel (Análise Google)

- **Usar TimesFM como fonte de sinal (paper):** interruptor; desligado = zero enfileiramento.
- **Movimento mínimo previsto (%)** e **Faixa máxima (%):** vazios = só sugestão (`CRITERIA_NOT_SET`).
- **Stop (%):** vazio = só sugestão (`STOP_NOT_SET`); preenchido com alvo **2R** pela regra de saída (compra via skill; venda espelhada no lab).
- **Máx. ativos por varredura:** opcional.

## `sem_previsao`

Significa que não havia snapshot OK, símbolo fora da última varredura, ou falha ao anotar — a ordem segue o fluxo normal.