# N101.9 — Diagnóstico: webhook e TradingView

Separa o que o serviço **trading-lab** já expõe do que depende do serviço **trading-lab-webhook**, da conta TradingView e do livro `signal_events`. Sem URL de exemplo, sem leitura de token, sem rede para produção.

## Saúde do webhook no trading-lab (`src/platform_health.py`)

`probe_webhook` lê `WEBHOOK_HEALTH_URL` do ambiente:

- Se a variável estiver vazia ou ausente, devolve `status` **skipped** e `detail` **`WEBHOOK_HEALTH_URL unset`** — exatamente o que a Central de plataforma mostrou ao operador em 2026-12-15 (“webhook skipped”).
- Se houver URL, faz GET com timeout de 5s e classifica OK / degraded / down conforme HTTP ou erro de conexão.

Isso **não** substitui o serviço EasyPanel `trading-lab-webhook`: é apenas uma sonda opcional configurada **no trading-lab** apontando para um endpoint de saúde que **você** define.

## Último sinal TradingView no livro

Sinais externos ficam em `signal_events` (Postgres do ledger). O painel passará a mostrar a última `received_at` com `source = tradingview` via N101.5 (`last_tradingview_received_at`).

**Evidência do operador (2026-12-15):** último evento TradingView em **2026-11-01T19:42:44** — cerca de seis semanas sem entrada nova no livro desta instalação.

Interpretação possível (não excludente):

1. Alertas do TradingView deixaram de disparar ou apontam para URL/host errado.
2. O serviço `trading-lab-webhook` parou, está inacessível ou não grava no mesmo ledger.
3. Sinais chegam mas falham antes do insert (diagnóstico fora deste repositório exige logs do webhook).

Este repositório e a sprint N101 **não** redeployam nem substituem `trading-lab-webhook`.

## O que o código desta frente fará

- Central: bloco de saúde de plataforma com o resultado de `probe_webhook` já existente.
- Mesma página: hora do último TradingView no livro (N101.5 / N101.13).

## Ações do operador (fora do patch de estratégia)

1. No serviço **trading-lab**, definir `WEBHOOK_HEALTH_URL` para o endpoint de saúde do **trading-lab-webhook** que você já opera (sem colar URL neste doc).
2. No EasyPanel, confirmar que **trading-lab-webhook** está rodando e que o ledger é o mesmo do painel.
3. Na conta TradingView, revisar alertas (ativo, URL do webhook, expiração).

## Conclusão

1. O “skipped” atual é **configuração esperada** enquanto `WEBHOOK_HEALTH_URL` não existir no trading-lab — não é, por si só, prova de que o webhook está morto.
2. O silêncio desde **2026-11-01** no `signal_events` aponta para cadeia **TradingView → webhook → ledger**; corrigir isso é operação e infra, enquanto o código desta sprint só torna o último sinal e o status da sonda visíveis no painel.