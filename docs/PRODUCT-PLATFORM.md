# Contrato de plataforma — Trading Lab (operador)

> **Gerado via:** `/pmo plan` 2026-11-30  
> **Status:** ATIVO (substitui vocabulário “pérola” e herói N62 como definição de produto)  
> **`LIVE_TRADING_ENABLED=false`** até autorização explícita.

## Norte

Plataforma automatizada de trading orientada a **lucro**, operando em **demo/paper** por padrão.

**Referência UX (2026-11-30):** paridade de **telas e interação** com [RoboQuant](https://roboquant.org/) (Feed → decisão → execução → performance + **backtest** research-only), adaptada a **sinais de terceiros** + pérola — ver `docs/design/UX-REFERENCE-ROBOQUANT.md` e sprints **N72–N75**. Não é reescrita em Kotlin. O operador **descobre → assina sinais de terceiros → o motor executa** com gates de risco — sem confundir pesquisa com fill.

**Princípio operacional:** a plataforma **deve operar** em demo/paper. Regras restritivas só onde o custo é alto (live acidental, fraude, duplicata, kill switch, perda no teto). Defaults devem permitir demo legítimo quando o operador assina e liga `demo_operation_on`.

---

## Mercados

Forex, B3, Crypto, US equity — mesma **lógica** de sinais e gates; destino/corretora por mercado via config (B3/Forex fail-closed até integração demo — ver ISS-010).

---

## Sessões do painel

### Central

Freio, saúde, mercados, limites globais, `demo_operation_on`. Kill switch bloqueia ordens novas; liberar freio **não** liga demo sozinho.

### Sinais (`/sinais`) — seção principal

0. **Inbox pérola** — a superfície mais importante da plataforma; ver `docs/INBOX-PEARL.md` (camada **pérola** ≠ coleta bruta; cap **10** elegíveis; implementação **N69**).
1. **Atualizar candidatos** — recalcula elegíveis no servidor (C2 + origens TV ingeridas + dados em `providers/raw`). Resposta honesta se `partial` / `time_budget`.
2. **Lista na pérola** — candidatos **elegíveis** de **terceiros** (Collective2, TradingView ingerido, etc.), com **métricas de pesquisa na tela** (P/L, win rate, PF, drawdown, idade do histórico; ausente = indisponível). **Não** listar todo `providers/raw` na hero (gap N67 → **N69**).
3. **Assinar / Parar de assinar** — qualquer provedor; persiste em `signal_provider_approvals`; **não é fill**.
4. **Sub-sessão Prodígio** — dentro de Sinais: bom desempenho com **histórico &lt; 6 meses** (critério e métricas distintos da lista principal).
5. Blocos secundários (operação, C2 assinados, inventário, auditoria, critérios Feature 4/9 visíveis).

**Não inclui:** estratégias internas do catálogo (ORB, momentum…) — essas ficam em **Estratégias**.

### Estratégias (`/estrategias`)

Catálogo interno com fases (research / shadow / paper_limited). Notícias como **catalisador** de hipótese (news_first em research), não ordem automática por texto.

### Ordens, Histórico, Performance

Ordens abertas; histórico só **fills confirmados**; performance bruta e por sinal quando vínculo existir.

### Auto-aprendizado

Pós-trade: registro, propostas supervisionadas, operador aplica — sem alterar âncoras de risco automaticamente.

---

## Fluxo de execução (terceiros)

```
Atualizar → Lista Sinais → Assinar → Ingest (C2/TV) → Gate A → Gate B → demo_operation_on → paper
```

Assinar habilita cópia; live futuro = mesmo fluxo, troca de destino no ambiente.

---

## Gestão de risco (resumo)

| Camada | Função |
|--------|--------|
| Gate A | Autenticidade, frescor, idempotência |
| Gate B | Capital, risco/trade, posições, sessão, estratégia paper, perda diária/semanal |
| Painel | Kill switch, `demo_operation_on`, `market_controls` |
| Ambiente | `LIVE_TRADING_ENABLED=false` |

---

## Drift conhecido (`main` pós-N64)

| Contrato | Hoje |
|----------|------|
| Lista Sinais multiplataforma + métricas | Hero N62: top 10 Prodígio 15d |
| Prodígio &lt;6m sub-sessão | Rank 15d na hero |
| Operar demo após assinar | N65 planejado; lista ainda errada |

**Sprint de reconciliação:** N66 (este doc + REQUIREMENTS) → N67 (código Sinais) → **depois** N65 (laço demo renumerado / dependente).

---

## Fora de escopo neste contrato

- Live sem autorização; varredura TV marketplace (ISS-025); redesign ISS-022 completo.
- Inventar limiares numéricos novos sem operador — reusar Feature 4/9 e ranks existentes adaptados.