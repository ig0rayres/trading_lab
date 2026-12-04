# PACOTÃO N86 — Demo E2E (pérola → laço C2)

> Fecha o buraco “adotado na pérola mas `no_adopted_c2_ids` no ar”

## Causa

`c2-demo-ingest` no v4-ops rodava **sem** `conn_factory` → só lista nomeada em disco, **ignorava** adoções do ledger/pérola.

## Correção

1. `c2_demo_ingest.main()` usa ledger quando `LEDGER_DATABASE_URL` existe
2. `resolve_c2_paper_copy_approved_ids` inclui ids com `pearl_demo_adoption_active`
3. UI laço demo mostra **ids adotados** no último ciclo

## Operador após deploy

1. Demo ligada · freio liberado  
2. **Adotar** candidato na pérola (aprova prodigy + espelha C2)  
3. Aguardar ~2 min v4-ops  
4. Feed: laço com `ids adotados: …` (não `no_pearl_adopted_c2_ids` se adoção ok)  
5. Se C2 tiver `new_or_changed` com ticket completo → fila TV → Ordens (≠ fill garantido)

## Fora

- Google LM / Análise = pesquisa  
- Live · ISS-025 marketplace  