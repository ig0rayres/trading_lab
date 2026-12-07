# PACOTÃO N89 — Demo operacional OK (meta 07/12)

> Um Deploy · `LIVE_TRADING_ENABLED=false`

## Definição honesta «operacional OK hoje»

| Camada | Critério | Seu ambiente (homolog) |
|--------|----------|------------------------|
| **Interno** | Demo on, freio off, pérola adotada, ledger, snapshot C2 no disco, laço ingest | OK |
| **Externo C2** | Poll API Collective2 | **403** até chave/conta válida |
| **Pesquisa** | Google/TV ingest / refresh | OK com avisos esperados |
| **Live** | Fora | desligado |

Banner **amarelo** = interno OK + bloqueio externo C2 (não é regressão).

## Operador — ordens sem C2 poll

1. Manter demo ligada  
2. Sinais assinados via **TradingView webhook** (fluxo Gate A → worker)  
3. Ver **Ordens** / ledger `queued_intent`  
4. Para poll C2: corrigir **C2_API4_KEY** / assinatura nas estratégias adotadas  

## Deploy

Sem `APP_GIT_SHA` manual.