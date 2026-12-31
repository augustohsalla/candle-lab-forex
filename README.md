# Candle Lab Forex

Painel para acompanhar o mercado de forex e treinar em **conta demo** do MetaTrader 5, sem precisar saber programar. Com dois cliques ele abre o MetaTrader, baixa os preços e mostra gráficos, sinais, operações e resultados.

> **Só opera em conta demo. Não promete lucro.** Nenhuma das três regras de entrada foi aprovada nos testes com histórico: os sinais são para estudo.

## O que ele faz
| Aba | Para quê |
|---|---|
| **Análise** | Gráfico em 1h, 4h e diário, sinais com stop e alvo, teste da regra nos preços carregados e cálculo do tamanho da operação |
| **Mercado** | Sete pares lado a lado: preço, variação do dia, tendência, oscilação, spread e sinais |
| **Operar (demo)** | Ligar o robô, confirmar propostas ou deixar no automático, ajustar travas, placar do teste e modo treino |
| **Negociações** | O que está aberto e o que encerrou, com status, stop, alvo, resultado e botão para fechar |
| **Diário** | Curva de resultado, resultado por par e por hora, e suas anotações |

Também tem relógio das sessões (Ásia, Londres, Nova York) e **acesso pelo celular** com senha e QR code.

**Pares:** EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD, USD/CHF e NZD/USD.

**As três regras**
1. Preço cruza a média de 50.
2. A mesma, só a favor da média de 200 do diário.
3. Rompimento da máxima ou mínima de ontem, a favor da média de 200.

**Dois jeitos de operar na demo**
- **Teste:** as três regras em EUR/USD, com risco limitado. É o que vale para avaliar.
- **Treino:** muitas operações curtas nos sete pares, só para ver o robô trabalhando. Tem placar separado e não é uma estratégia.

## Começar
Precisa de Windows 10 ou 11 e internet.

1. Baixe o projeto (**Code → Download ZIP**) e use **Extrair tudo**.
2. Dê dois cliques em **INICIAR.bat**. Ele instala o que faltar.
3. Na primeira vez, crie uma **conta demo** no MetaTrader 5 (**Arquivo → Abrir uma conta → MetaQuotes**).
4. O painel abre no navegador. Deixe a janela preta aberta.

Nos outros dias, é só o passo 2. Para parar, feche a janela preta.

## Limites de segurança
- Conta real é bloqueada no código; não há botão para liberar.
- Automático e treino vêm desligados.
- No teste: até 0,5% de risco por operação, com parada ao perder 1,5% no dia, 3% na semana ou 10% no total.
- Toda operação vai com stop e alvo, que ficam no MetaTrader mesmo com o robô fechado.
- Pelo celular, só aparelhos da sua rede Tailscale, com senha.

## O que ele não faz
- Não envia aviso no celular.
- Não avisa dia de notícia forte.
- O teste com histórico não considera o juro de virar a noite (swap) nem a variação do spread.

## Documentos
- **[Guia](docs/GUIA.md):** instalar, operar, celular, ajustes e problemas comuns.
- **[Regras](docs/REGRAS.md):** limites de risco e o que uma estratégia precisa para ser aprovada.
- **[Governança](docs/GOVERNANCA.md):** quem decide, como mudar e o que fazer se algo der errado.

**Ajustes:** capital, risco, stop e alvo ficam no `config.js` (Bloco de Notas; salve e aperte F5).

## Habilidades para o Claude
Opcional. Quem usar o Claude Code pode abrir esta pasta e pedir em português.

| Habilidade | Peça assim | O que ele faz |
|---|---|---|
| `ajustar-painel` | "Muda o risco para 0,3%" | Altera o `config.js` ou a tela e explica o efeito |
| `testar-estrategia` | "Testa esta regra: compra quando..." | Escreve a regra, testa no histórico e diz se passa nos critérios |

Para testar regras é preciso ter o [Node.js](https://nodejs.org).

## Próximas evoluções
Sem prazo, na ordem que o uso pedir.
- Aviso no celular quando abrir ou fechar uma operação.
- Aviso de dia de notícia forte.
- Abrir junto com o Windows.
- Comparar as operações da demo com o que o histórico previa.
- Incluir swap e spread real no teste.
- Ouro, ações e cripto.

Uma regra só deixa de ser "estudo" se cumprir todos os critérios de [Regras](docs/REGRAS.md), incluindo 3 meses em conta demo.

## Arquivos
| Onde | O que é |
|---|---|
| `INICIAR.bat` | instala, abre o MetaTrader, atualiza os preços e abre o painel |
| `ABRIR.html` e `app/` | o painel |
| `config.js` | seus ajustes |
| `robo.py` | o robô: serve o painel e envia ordens na demo |
| `estrategias.py` | as três regras para o robô |
| `atualizar.py` | baixa os preços |
| `acesso.py` | senha e acesso pelo celular |
| `dados/` | preços, placar e anotações (não vão para o GitHub) |
| `docs/` | guia, regras e governança |
| `.claude/skills/` | habilidades para o Claude |
