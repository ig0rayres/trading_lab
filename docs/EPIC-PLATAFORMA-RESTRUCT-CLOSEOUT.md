# Épico PLATAFORMA-RESTRUCT — closeout

> Fechado: **2026-12-03** · `LIVE_TRADING_ENABLED=false` · deploy **#100–#103**

## Objetivo do épico

Painel operacional único: pérola curada, adoção demo C2, laço paper com gates, refresh honesto, um deploy por pacote MASTER.

## Entregas (main)

| Sprint / PR | Entrega |
|-------------|---------|
| N68–N76 | Inbox pérola, cap, duas tabelas |
| N65 / #100 | Laço C2 adotado → fila paper |
| N77 / #101 | Toggle operação demo (ledger) |
| N78 / #102 | Feed C2 + active orders + telemetria laço |
| N79 / #103 | Paint lean `/sinais` + `PLATFORM-FINALIZED.md` |

Campanha relacionada **SINAIS-3F** (N63–N65): adotar + operar demo — **código completo**; fill paper = evidência operacional.

## Critério de fechamento (aceito)

- Operador: demo ligada, #102/#103 no ar, adoção pérola homologada em prints 2026-12-03
- Código: pytest + CI verde em todos os merges acima
- **Não exige** primeira ordem real nem live

## Backlog explícito (épico seguinte)

| ID | Assunto |
|----|---------|
| ISS-025 | Discovery TradingView |
| — | Conta real / live (política G-MKT) |
| — | 1ª ordem paper com evidência em Ordens (operacional) |
| — | Performance GEARNOC / outros produtos (fora deste repo) |

## Operador

Um rebuild com `APP_GIT_SHA` do commit em produção confirma versão no Feed. Ver `docs/PLATFORM-FINALIZED.md`.