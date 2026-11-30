# Inbox pérola — sessão mais importante da plataforma

> **Campanha:** PLATAFORMA-RESTRUCT · **Sprint:** N68 (canon) → N69 (código)  
> **Complementa:** `docs/PRODUCT-PLATFORM.md` · pós-N67 / PR #90

## Princípio

A **Inbox pérola** em `/sinais` é a **pérola da plataforma**: onde o operador **decide** (assinar / adotar demo / rejeitar). Tudo que é **coleta**, **cache** ou **inventário bruto** fica **fora** desta superfície ou em secundário.

**Homolog 2026-11-30:** N67 reabriu multiplataforma mas a hero puxou **centenas** de IDs C2 via `providers/raw` — **viola** este princípio até **N69**.

---

## Duas camadas

| Camada | Função | Na UI |
|--------|--------|--------|
| **Coleta / descoberta** | SearchStrategies, raw glob, refresh partial, TV ingest | Avisos, metadados, “N candidatos no servidor” — **não** mil linhas na hero |
| **Pérola (inbox)** | Só **elegíveis** Feature 4 / 15d (e ranks já no código), **ordenados**, **cap 10** | Tabela principal **Inbox pérola** |

Cap padrão: **10** linhas na hero (mesmo espírito N62/mockups, **multiplataforma**).

---

## Conteúdo da hero (pérola)

- **Collective2, Prodígio, TradingView (ingerido)** quando **elegível** na janela de pesquisa — não “todo JSON em disco”.
- **Métricas de pesquisa** na linha (rotuladas; não fill).
- **Adotar para execução (demo)** / Aprovar / Rejeitar (N64).
- Sub-sessão **Prodígio &lt; 6 meses** abaixo da pérola (não substitui a lista).

**Fora da pérola:** estratégias internas (`/estrategias`), inventário com fill, auditoria, critérios leitura.

---

## Ordenação e honestidade

- Reusar sorts existentes (`pearl_sort_key`, research ranks C2) — **sem** limiar novo inventado.
- Se houver mais elegíveis que o cap: bundle expõe `pearl_total_eligible` (ou equivalente) **sem** renderizar o resto na hero.
- Refresh parcial: mantém pérola das fontes que responderam (N55+).

---

## Operação

- Pérola **não** exige `demo_operation_on` para **ver** candidatos.
- Adotar/assinar **não** é fill; laço automático → **N65** após N69 homolog.

---

## Gate N69

- EasyPanel: hero **≤10** linhas típicas; operador consegue decidir sem scroll infinito.
- pytest: C2 raw discover **não** infla `pearl_queue`.

`LIVE_TRADING_ENABLED=false`

---

## Validação operador (N68.0)

| Campo | Valor |
|-------|--------|
| Documento | Este arquivo |
| Status | **Aguardando** leitura/OK explícito do operador |
| Bloqueia código N69? | Não — gate N69 exige hero ≤10 no ar |