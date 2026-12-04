# PACOTÃO N87 — c2-active-feed + snapshot no volume

## Problema

`no_active_orders_report` no laço demo: feed não lia ledger (ids pérola) e às vezes **não gravava** `active-orders-latest.json`.

## Correções

1. `c2-active-feed` usa `resolve_c2_paper_copy_approved_ids` + ledger (`default_ledger_conn_factory`)
2. `run.sh` passa `--root` / `--output-dir` alinhados a `DASHBOARD_ROOT/providers/signals`
3. Sempre grava relatório (stub se sem chave/ids) para ingest e painel
4. Feed: linha **Instantâneo ordens ativas C2** na pérola
5. Ingest: notas `no_new_or_changed_c2_orders` vs `no_active_orders_report`

## Operador

- `C2_API4_KEY` no EasyPanel (API Collective2)
- Após ~2 min: pérola mostra instantâneo com `as_of` e contagem **ativas**
- Laço demo deixa de mostrar `no_active_orders_report` quando o arquivo existe

## Deploy

Um Deploy; **não** precisa `APP_GIT_SHA` manual.