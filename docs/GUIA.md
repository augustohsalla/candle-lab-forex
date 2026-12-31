# Guia do Candle Lab

Painel para acompanhar sete pares de forex e operar em **conta demo**: gráficos, sinais de três regras, teste de cada uma, cálculo do tamanho da operação, negociações e diário. Ordens só em demo, com a sua confirmação, no modo automático ou no modo treino.

## Instalação (uma vez)
Precisa de Windows 10 ou 11 e internet.

1. Baixe o projeto: no GitHub, **Code → Download ZIP** (o repositório é privado: entre na sua conta e aceite o convite antes).
2. Clique com o botão direito no ZIP → **Extrair tudo**. Não rode os arquivos de dentro do ZIP.
3. Dê dois cliques em **INICIAR.bat**. Se o Windows avisar que o arquivo veio da internet, confira que é o do projeto e use **Mais informações → Executar assim mesmo**.
4. Ele instala o que faltar. Quando pedir, abra o **MetaTrader 5** → **Arquivo → Abrir uma conta** → MetaQuotes → **conta demo**, e aperte uma tecla na janela preta. Guarde a senha com você; não precisa colocá-la no Candle Lab.
5. O painel abre no navegador.

## Uso no dia a dia
1. Dois cliques em **INICIAR.bat**. Ele abre o MetaTrader 5 (se estiver fechado), baixa os preços e abre o painel.
2. A tela se atualiza sozinha enquanto a janela preta estiver aberta; não precisa apertar F5.

Só quer olhar sem atualizar? Abra o **ABRIR.html**. Sem preços baixados, ele mostra dados inventados.

## Operar na demo, passo a passo
1. Dois cliques em **INICIAR.bat** e deixe a janela preta aberta.
2. Confira se o MetaTrader 5, que ele abre, está na conta demo.
3. No painel, abra a aba **Operar (demo)**.
4. Confira os cartões: MetaTrader **Conectado**, conta **DEMO**, **Algo Trading** e **Robô** ligados. Se o Algo Trading estiver desligado, clique em **Ligar Algo Trading**.
5. Confira as travas (operações ao mesmo tempo e risco somado) e salve se mudar.
6. Escolha como operar:
   - **Confirmando:** quando houver proposta, leia entrada, stop, alvo, perda e ganho, clique em **Enviar na demo** e clique de novo.
   - **Automático:** escolha a regra e o tempo e clique em **Ligar automático** duas vezes.
7. Os cartões **Em aberto agora**, **Se bater os alvos** e **Se bater os stops** mostram só as operações já abertas; não são previsão de lucro.
8. Acompanhe em **Operações abertas**, **encerradas** e no placar do teste.

Todo botão que envia ou liga algo pede **dois cliques**.

**Modo treino:** serve só para ver o robô entrando e saindo, na demo. A cada candle de 1 min, em 7 pares, ele segue a direção do candle com 0,01 lote, stop e alvo de 5 pips; mantém até 5 abertas (uma por par e no máximo 3 no mesmo sentido numa moeda), fecha cada uma em 15 minutos e para em 200 por dia. Tem placar separado (quantas fecharam no alvo, no stop, no tempo ou à mão, e o custo do spread) e não mexe no teste. Espere resultado perto de zero ou negativo.

**Cores das operações:** verde = a favor ou stop já protegendo a entrada; amarelo = perto da entrada; laranja = andou mais de 40% até o stop; vermelho = perto do stop ou sem stop. Nas encerradas, verde é ganho e vermelho é perda.

**Modo automático:** escolha a regra e o tempo e ligue. Ele envia sozinho enquanto a janela preta estiver aberta, mesmo com a página fechada, e continua ligado se o robô for reaberto. O computador não dorme enquanto estiver ligado.

**Teste em andamento:** um placar só (operações, acertos, resultado, pior queda), contado desde que o automático foi ligado pela primeira vez. Mudanças de travas e do config.js ficam anotadas com a data, sem zerar.

Travas ajustáveis na tela: operações ao mesmo tempo (1 a 10) e risco somado das abertas (0,5% a 3%). Fixas: só conta demo, uma por regra e tempo, sem operações em sentidos opostos, risco de até 0,5% da `capital` do config.js, parada com perda de 1,5% no dia, 3% na semana ou 10% no total, e spread de até 2 pips. O stop e o alvo ficam no MetaTrader mesmo se o painel for fechado.

## Ver e controlar pelo celular (opcional)
O computador continua fazendo tudo, então precisa ficar ligado, com o MetaTrader e a janela preta abertos.

**Preparar (uma vez)**
1. Instale o [Tailscale](https://tailscale.com/download) no computador e no celular.
2. Entre com a **mesma conta** nos dois e deixe conectado.

**Conectar o celular**
1. No computador, aba **Operar (demo)**, abra a parte do celular.
2. Na primeira vez, clique em **Ver senha** e anote a senha sugerida (ou escreva a sua, com 8 caracteres ou mais).
3. Escolha por quanto tempo o QR code vale (30 s, 1 ou 5 min) e clique no botão ao lado do campo da senha. Se o Tailscale pedir para ativar HTTPS, siga o link que ele mostrar.
4. No celular, aponte a câmera para o QR code e toque em **Entrar**.
5. Se quiser, use **Adicionar à tela de início**.

O QR code vale uma vez só. Venceu? **Gerar outro QR**. Não vai usar? **Desligar QR**. Sem QR code, abra o endereço no celular e digite a senha.

Pelo celular você opera na demo como no computador. A senha só pode ser trocada no computador.

Só os aparelhos da sua rede Tailscale chegam ao painel. Não use "Funnel" nem abra portas no roteador: isso publicaria o painel na internet. Perdeu o celular? Veja [Governança](GOVERNANCA.md).

## As outras abas
- **Análise:** o seletor no alto troca o par (EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD, USD/CHF, NZD/USD).
- **Mercado:** os 7 pares lado a lado: preço, variação do dia, tendência, oscilação, spread e sinais. Clique num par para ver o gráfico.
- **Negociações:** operações abertas e encerradas, com atualização a cada 5 segundos.
- **Diário:** curva de resultado, resultado por par e por hora, e suas anotações (ficam em `dados/`, só neste computador).
- **Relógio:** mostra as sessões de Ásia, Londres e Nova York. Os horários são aproximados.

O teste automático opera só EUR/USD. Os outros pares servem para olhar e para o modo treino.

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

## Atualizar para uma versão nova
1. Feche a janela preta.
2. Baixe o ZIP novo e extraia em outra pasta.
3. Copie da pasta antiga a pasta `dados/` e o seu `config.js`.
4. Dois cliques em **INICIAR.bat** na pasta nova.

## Dependências
| O quê | Para quê | Instalado por |
|---|---|---|
| Navegador | Abrir o painel | já vem no Windows |
| Python 3.14 | Baixar os preços e rodar o robô | INICIAR.bat |
| Biblioteca `segno` (opcional) | QR code do celular | INICIAR.bat |
| Biblioteca `MetaTrader5` | Falar com o MetaTrader | INICIAR.bat |
| Tailscale (opcional) | Abrir pelo celular | você instala |
| MetaTrader 5 com conta demo | Preços e ordens na demo | INICIAR.bat (a conta é você quem cria) |

## Problemas comuns
| Aparece | Faça |
|---|---|
| "Não consegui falar com o MetaTrader 5" | Abra o programa e confira se a conta demo está conectada |
| "Só uso conta DEMO" | Troque para a conta demo |
| "Histórico ainda curto" | Abra o gráfico H1 do EURUSD, espere carregar e rode de novo |
| `winget` não é reconhecido | Instale o Python 3.14 pelo site python.org e rode o INICIAR.bat de novo |
| Painel com "dados inventados" | Rode o INICIAR.bat |
| Não entra nenhuma operação | Confira se o automático ou o treino está ligado e se o mercado está aberto (fim de semana e feriado não) |
| "Algo Trading" não liga pelo painel | No MetaTrader, aperte Ctrl+E |

