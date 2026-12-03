# Política — operação demo/paper (N66)

> **`LIVE_TRADING_ENABLED=false`** · referência: `docs/PRODUCT-PLATFORM.md`

## Princípio

A plataforma deve **poder operar** em demo/paper quando o operador assina sinais de terceiros e liga os interruptores corretos. Bloqueios default só onde o risco é irreversível ou confunde pesquisa com fill.

## Interruptores (ordem)

1. **Login** — sem sessão, sem PATCH nem adoção.
2. **Kill switch** — bloqueia ordem nova no próximo ciclo; não desliga demo sozinho.
3. **`demo_operation_on`** — necessário para `c2-demo-ingest` enfileirar mudanças C2 dos ids adotados; enquanto false, adopt/approve só prepara ledger.
4. **Gate A / Gate B** — por sinal; falha = barrado com motivo legível.
5. **`market_controls` / conta demo** — mercado sem path (`NO_DEMO_ACCOUNT_PATH`) visível e barrado.

## O que não bloqueia por padrão

- Ver candidatos e métricas de pesquisa.
- **Atualizar candidatos** (refresh server-side).
- **Aprovar / Rejeitar / Adotar para execução (demo)** — persiste ledger; ≠ fill.
- Listar inventário e auditoria.

## Calibração pós-contrato

| Tema | Hoje | Alvo (N65/N67) |
|------|------|----------------|
| Lista vazia na hero | Filtro pérola 15d | Fila Sinais multiplataforma |
| Aviso demo off | Sempre visível se flag false | Mantém até N65; copy não culpa operador por «não operar» |
| Partial refresh | Honesto; preserva fila N55 | Hero deve consumir mesma fila |

## Live

Conta real = mesmo fluxo documentado, só troca de destino no ambiente — **sem** implementação neste repo até autorização explícita.