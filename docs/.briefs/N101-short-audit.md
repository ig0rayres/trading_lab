# N101.6 — Diagnóstico: auditoria de venda americana (shorting)

Nota somente leitura do código e do relato do operador em **2026-12-15** no painel. Não houve chamada à Alpaca nem abertura do `paper-audit.json` de produção no disco da hospedagem.

## O que o operador vê hoje

Na prontidão da Central, a venda US aparece como **não**, com indicação de que há **auditoria gravada** (evidência do painel no dia 2026-12-15). Isso significa que existe um snapshot JSON legível pelo painel, não que a conta paper necessariamente permita short neste instante.

## O que o código grava e lê

### Comando `paper-audit` (`src/paper_audit.py`)

A função `audit` monta um dicionário incluindo:

- `timestamp_utc` — hora UTC em que o snapshot foi gerado.
- `account_shorting_enabled` — `true` somente se `account['shorting_enabled']` da corretora for explicitamente verdadeiro.

O comando só escreve o arquivo de saída quando a auditoria completa com sucesso; falha não apaga o JSON anterior (comportamento já descrito no plano N101.7).

### Onde o painel lê (`src/panel_ops_data.py`)

`load_paper_audit_snapshot(root)` procura, nesta ordem:

1. `{root}/paper/paper-audit.json`
2. `{root}/reports/paper/paper-audit.json`

`paper_readiness` usa esse snapshot: se `audit` for `None`, `account_shorting_enabled` fica no estado `audit_not_recorded` e uma nota em português avisa que a venda americana depende da permissão na hora do envio. Se houver snapshot, o painel mostra **sim** ou **não** conforme `account_shorting_enabled is True` — qualquer outro valor (incluindo `false`) aparece como **não** para venda US.

## O que o laço de ops faz hoje (`scripts/v4_ops_main.sh`)

Dentro de `_health_supervisor`, a cada `PLATFORM_HEALTH_INTERVAL_SEC` (padrão 60s), o processo só executa:

```text
PYTHONPATH=/app/src python3 /app/src/platform_health.py --root "$root"
```

**Não há** chamada a `/app/scripts/run.sh paper-audit` nesta função. Outros supervisores (TimesFM, day-radar, native-strategies, tv-worker, etc.) rodam em paralelo, mas nenhum deles substitui a regravação dedicada da auditoria paper planejada em **N101.7**.

Consequência: se o último `paper-audit` foi manual ou de um deploy antigo, `timestamp_utc` e `account_shorting_enabled` podem ficar **congelados** até alguém rodar o comando de novo ou até N101.7 entrar no ar.

## O que só a conta paper responde

Ligar **shorting** na conta demo da Alpaca é configuração da corretora, não patch desta frente. O código apenas relê o que a API devolveu na última auditoria bem-sucedida. Se a conta estiver com short desabilitado, o painel continuará mostrando venda US **não** mesmo com snapshot “fresco”.

## Conclusão

1. O laço de saúde **ainda não** regrava a auditoria; **N101.7** adiciona `paper-audit` em cada volta de `_health_supervisor`, e a página passará a mostrar `timestamp_utc` ao lado da frase de venda (N101.5 / N101.13).
2. Se, após regravações, `account_shorting_enabled` continuar falso, a interface manterá **não** — ação do operador: conferir permissão de venda a descoberto na conta paper Alpaca; o código não força `shorting` para `true`.