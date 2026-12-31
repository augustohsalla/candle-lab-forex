---
name: testar-estrategia
description: Use quando pedirem para testar, comparar ou aprovar uma regra de entrada ou saída no Candle Lab.
---
1. Escreva a regra antes de testar. Se algo estiver vago, pergunte; não invente parâmetro.
2. Coloque o sinal em `app/estrategias.js`, usando só candles fechados. Se ela for para o robô, repita em
   `estrategias.py` e confira que os dois dão os mesmos sinais.
3. Teste com `Estrategias.avaliar(candles, config, regra, 'estudo')`, sobre `dados/EURUSD_H1.csv`
   (gerado pelo `INICIAR.bat`). O script de teste vai em `testes/`, que fica só no computador. Requer Node.js.
4. Confira que o sinal não muda quando se acrescentam candles depois dele.
5. Não ajuste números olhando a prova. Só com a regra fechada, rode uma vez com `'prova'`.
6. Aprovação: critérios de `docs/REGRAS.md`, no estudo E na prova.
7. Informe o resultado também quando reprovar, e quantas tentativas já foram feitas.
Responda em português simples. Nunca prometa retorno.
