# Guia do Candle Lab

Painel para analisar o EUR/USD: mostra o gráfico, os sinais de três regras, o teste de cada uma e calcula o tamanho da operação pelo risco. Ele **não envia ordens**.

## Instalação (uma vez)
Precisa de Windows 10 ou 11 e internet.

1. Baixe o projeto: no GitHub, **Code → Download ZIP** (o repositório é privado: entre na sua conta e aceite o convite antes).
2. Clique com o botão direito no ZIP → **Extrair tudo**. Não rode os arquivos de dentro do ZIP.
3. Dê dois cliques em **INICIAR.bat**. Se o Windows avisar que o arquivo veio da internet, confira que é o do projeto e use **Mais informações → Executar assim mesmo**.
4. Ele instala o que faltar. Quando pedir, abra o **MetaTrader 5** → **Arquivo → Abrir uma conta** → MetaQuotes → **conta demo**, e aperte uma tecla na janela preta. Guarde a senha com você; não precisa colocá-la no Candle Lab.
5. O painel abre no navegador.

## Uso no dia a dia
1. Abra o MetaTrader 5 (conta demo conectada).
2. Dois cliques em **INICIAR.bat**. Ele baixa os preços e abre o painel.
3. Para preços novos, rode de novo.

Só quer olhar sem atualizar? Abra o **ABRIR.html**. Sem preços baixados, ele mostra dados inventados.

## O que tem na tela
| Parte | O que mostra |
|---|---|
| Sinais | Último sinal de cada regra em 1h, 4h e diário. Linha apagada = sinal antigo; **AGORA** = último candle fechado |
| Gráfico | Candles, a linha da regra escolhida e as entradas simuladas (▲ compra, ▼ venda) |
| Regra escolhida, por tempo | A mesma regra nos três tempos |
| Teste nos preços carregados | Operações, acertos, resultado, pior queda e fator de lucro no período baixado |
| Tamanho da operação | Quanto comprar ou vender para perder só o risco definido se bater o stop |

**Stop** é o preço em que se aceita a perda. **Alvo** é o preço em que se realiza o ganho. **Fator de lucro** é quanto se ganhou para cada 1 perdido.

## As três regras
1. **Preço cruza a média de 50**, confirmado no fechamento.
2. **A mesma, só a favor da média de 200 do diário.**
3. **Rompimento da máxima ou mínima de ontem**, também a favor da média de 200.

**Nenhuma está aprovada.** Nos testes com histórico, nenhuma mostrou vantagem sobre entradas ao acaso suficiente para passar. Use os sinais só para estudo e conta demo. Critérios em [REGRAS.md](REGRAS.md).

## Ajustes
Abra **config.js** no Bloco de Notas, mude o número, salve e aperte F5 no painel.

| Nome | Significado |
|---|---|
| `capital` | Valor da conta |
| `riscoPorTrade` | % do capital em risco por operação |
| `periodoATR` | Candles usados para medir a oscilação |
| `stopEmATR` | Distância do stop, em oscilações |
| `alvoEmR` | Alvo, em múltiplos do risco |
| `custoPorTrade` | Spread e taxas, em preço |

## Dependências
| O quê | Para quê | Instalado por |
|---|---|---|
| Navegador | Abrir o painel | já vem no Windows |
| Python 3.14 | Baixar os preços | INICIAR.bat |
| Biblioteca `MetaTrader5` | Falar com o MetaTrader | INICIAR.bat |
| MetaTrader 5 com conta demo | Fonte dos preços | INICIAR.bat (a conta é você quem cria) |

## Problemas comuns
| Aparece | Faça |
|---|---|
| "Não consegui falar com o MetaTrader 5" | Abra o programa e confira se a conta demo está conectada |
| "Só uso conta DEMO" | Troque para a conta demo |
| "Histórico ainda curto" | Abra o gráfico H1 do EURUSD, espere carregar e rode de novo |
| `winget` não é reconhecido | Instale o Python 3.14 pelo site python.org e rode o INICIAR.bat de novo |
| Painel com "dados inventados" | Rode o INICIAR.bat |

