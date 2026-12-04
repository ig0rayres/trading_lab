# PACOTÃO N84 — queued_intent no painel

> Um Deploy · `LIVE_TRADING_ENABLED=false`

## Conteúdo

1. Linha N83 ampliada: contagens **ledger** `queued_intent` / `paper_fills` quando DSN conectado
2. Contagem `queued_intent` nas ordens abertas do painel
3. Aviso destacado em **Ordens** quando existir linha `queued_intent`

## Homologação

- Com ledger no ar e intenção persistida: Central mostra `ledger queued_intent N` e Ordens o banner laranja Gate B
- Sem linhas no ledger: zeros e aviso ausente — normal
- **queued_intent ≠ fill** permanece explícito

## EasyPanel

```env
APP_GIT_SHA=<commit pós-merge N84>
```

## Fora do pacote

- Envio live, mock de fill, mudança em Gate B