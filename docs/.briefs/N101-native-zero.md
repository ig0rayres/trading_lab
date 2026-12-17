# N101.8 — Diagnóstico: lista nativa com zero oportunidades

Documentação a partir de `src/native_strategy_scan.py`. O JSON de produção em `intelligence/` **não** foi lido neste worktree; os fatos de produção abaixo vêm do **painel do operador em 2026-12-15** (`as_of_utc` **2026-12-15T18:15:15Z**, **0** oportunidades).

## Arquivos no disco (contrato)

| Arquivo | Conteúdo relevante |
|---------|----------------------|
| `intelligence/native_strategy_opportunities.json` | `as_of_utc`, lista `opportunities`, lista `collect_errors` |
| `intelligence/native_strategy_scan.json` | resultado do último `run_once` com `skipped`, `enqueued`, `status`, `recorded_at_utc` |

Gravação:

- `persist_opportunities_snapshot` — oportunidades coletadas e erros de coleta por estratégia/símbolo.
- `_persist_status` — status do ciclo de enfileiramento (inclui `skipped`).

O painel (N101.5) só **lê** esses arquivos; não inventa setup.

## Quando zero oportunidades é resultado válido

Interpretação conjunta:

- `opportunities` vazia **e** `collect_errors` vazia **e** `skipped` vazia (no scan) → o scan rodou, os dados de mercado foram processados, e **nenhuma** das três famílias (momentum, Tá Barato, reversão média) produziu ticket enfileirável naquele `as_of`. Isso inclui o cenário do operador em 18:15 UTC com snapshot fresco e lista vazia: **pode ser ausência de setup**, não prova de bug de fórmula.

Durante a coleta, conflitos na mesma barra geram entrada em `collect_errors` com motivo `BOTH_SIDES_SAME_BAR` (e momentum pode registrar `MOMENTUM_BOTH_SIDES` no bundle de coleta).

## Quando zero oportunidades indica falha ou bloqueio

### `collect_errors` preenchida

Falha ou anomalia **na etapa de coleta** (por estratégia/símbolo). Exemplos já gravados no código: `BOTH_SIDES_SAME_BAR`, `MOMENTUM_BOTH_SIDES`.

### `skipped` preenchida (`native_strategy_scan.json`)

A oportunidade existia no snapshot, mas **não** foi para a fila TradingView. Motivos já implementados:

| Motivo | Significado resumido |
|--------|----------------------|
| `FX_MISSING` | Taxa `USD_BRL_REFERENCE` ausente ou inválida no envio |
| `NO_SIZE` | `size_with_upstream` não devolveu quantidade |
| `ALREADY_QUEUED` | `signal_id` já na deduplicação ou arquivo pendente |
| `DRY_RUN` | Rodada sem `--submit` |
| `SNAPSHOT_STALE_OR_MISSING` | Snapshot de oportunidades ausente ou velho demais para `--submit` |
| `INVALID_TICKET` | Venda fora de `US_EQUITY` (`_skip_short_non_us`) |
| Retorno de `_gate_enqueue` | Ex.: `STRUCTURE_QUEUE_DISABLED`, `SIGNAL_COPY_SECRET_MISSING`, `OUTSIDE_SIGNAL_SESSION`, rejeição de `gate_b_strategy_reject` |

Lista de erros de coleta ≠ lista vazia por “mercado quieto”.

## O que esta sprint não faz

- Não altera limiares de momentum, Tá Barato ou reversão média.
- Não propõe critério novo de TimesFM para nativas (nota de produto já separa TimesFM de nativas em `paper_readiness`).

## Conclusão

1. Com snapshot **fresco**, **zero** itens e **sem** `collect_errors`/`skipped`, o sistema está dizendo “nenhum setup elegível agora” — julgar estratégia exige olhar o JSON no servidor, não inferir só pelo git.
2. Se a página (após N101.13) mostrar erros em `collect_errors` ou motivos em `skipped`, o próximo passo é corrigir **dado, env ou fila** (taxa, segredo, snapshot velho, fila estrutural desligada), não reescrever a lógica de sinal nesta sprint.