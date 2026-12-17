# Roteiro do operador — motivos nativos, limites em dólar e câmbio (N102)

Esta sprint altera código e painel, mas parte do comportamento depende **só de você**. `LIVE_TRADING_ENABLED` continua **false**; nada aqui habilita ordem real.

## O que você precisa fazer

### 1. Parâmetros de estrutura no painel

Grave no painel o **detector de estrutura**, as **barras do pivô**, o **M do zigzag** e o **K do ATR**.

Esses campos ficam vazios de propósito desde a sprint N98.3. Enquanto estiverem vazios, a **reversão média** e os tickets com **stop e alvo estruturais** não disparam como esperado; o painel passa a avisar, mas não preenche valor padrão por você.

### 2. Volume do TradingView e banco do ledger

Confira que o volume compartilhado do **TradingView** está montado no serviço **`trading-lab`** e que a variável **`LEDGER_DATABASE_URL`** está definida no ambiente desse serviço (sem colar connection string nem exemplo neste documento).

### 3. Chave da Collective2

Confira que a chave da **Collective2** tem permissão para **`GetStrategyActiveOrders`** nos ids já aprovados na N101:

- `114146885`
- `148311109`

Não registre a chave em arquivo de documentação nem no chat.

### 4. Venda a descoberto na Alpaca paper

Na conta **paper** da Alpaca, confira se a **venda a descoberto** está permitida. O código apenas relê o que a corretora reporta; não liga short sozinho.

### 5. Limites da conta americana em dólar (depois do deploy)

Depois que a migration **004** e o painel N102 estiverem no ar, **digite os limites da conta americana em dólar** nos campos `*_usd` da Central.

O sistema **não converte** os centavos de real que já existiam na tabela: eles continuam visíveis como legado em reais e **não** viram dólar automaticamente. Limites da **B3** seguem em **reais**.

Sem limites americanos confirmados em dólar, o portão pode recusar com limite de moeda não confirmado — isso é intencional.

## O que fica para a sprint N103

- Gravar **`SEC_USER_AGENT`** válido para leitura SEC.
- Nova definição de **Tá Barato** (lado venda, comparação com pares, fundamentos via `trader-analyst/facts.py`).

Detalhe do plano: `docs/.briefs/N103-ta-barato-fundamentals.plan.md` (ou o brief N103 ativo no repositório).