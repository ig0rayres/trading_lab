# Trading Lab — plataforma demo finalizada (operador)

> `LIVE_TRADING_ENABLED=false` · **FINALIZADA demo/paper 2026-12-04** · deploy **#100–#108** (`051895a` homolog)

## Definição de “finalizada” neste corte

A plataforma está **operável em demo/paper** quando todos os itens abaixo estão **OK**:

| # | Critério | Como verificar |
|---|----------|----------------|
| 1 | Login + menu Pipeline | Abrir `/sinais` logado |
| 2 | Pérola duas tabelas + adoção | Id adotado na tabela 2 |
| 3 | **Operação demo ligada** | Faixa verde (#101) |
| 4 | Laço C2 ativo | Linha “Último ciclo laço demo C2” no Feed (#102) |
| 5 | Refresh candidatos | POST com `sources_ok` (parcial `time_budget` aceitável) |
| 6 | Primeira evidência paper | `queued_intent` ou ordem em **Ordens** (não prometemos fill) |

**Conta real** não faz parte deste “finalizado”.

## Interruptores (ordem)

1. Liberar freio (se ativo)  
2. **Ligar operação demo** (painel — não EasyPanel)  
3. Adotar id C2 na pérola  
4. Aguardar `c2-active-feed` + v4-ops (~2 min)  
5. Opcional: `C2_CLOSED_TRADES_COLLECT_BUDGET_SEC=60` no EasyPanel  

## Fora do escopo fechado

- ISS-025 busca TradingView  
- Live broker / `LIVE_TRADING_ENABLED=true`  
- Performance multi-tenant (outros produtos, ex. GEARNOC)

## Deploy

Um **Deploy** por pacote MASTER (`docs/RELEASE-MASTER-OPERAR.md`). Operador só EasyPanel.