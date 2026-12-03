# PACOTÃO N83 — Caminho paper (observabilidade)

> Um Deploy · `LIVE_TRADING_ENABLED=false`

## Conteúdo

1. Bloco **Caminho paper (leitura)** em **Central** e **Ordens**
2. Contagens: demo, freio, fila TV pendente, ordens abertas, destinos dos sinais no painel
3. Eco do último ciclo laço demo (`enfileirados`) quando disponível

## Homologação operador

- Central e Ordens mostram a mesma linha `paper-observability`
- Com demo ligada e fila vazia: `fila TV pendente 0` é esperado
- **1ª ordem paper** continua dependente de Gates + C2 com ticket completo — este pacote não simula fill

## EasyPanel

```env
APP_GIT_SHA=<commit pós-merge N83>
```

## Fora do pacote

- Live trading
- ISS-025 marketplace
- Nova lógica de gate ou envio de ordem