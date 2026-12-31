# Candle Lab Forex

O Candle Lab Forex é um painel simples para analisar o EUR/USD: com dois cliques, ele baixa os preços de uma conta demo do MetaTrader 5, mostra o gráfico em 1 hora, 4 horas e diário, aponta os sinais de três regras de entrada com stop e alvo, testa cada regra nos preços carregados e calcula o tamanho da operação conforme o risco escolhido. Serve para estudar e decidir com mais critério, sem precisar saber programar.

> Envia ordens só em conta demo (confirmadas por você, no modo automático ou no modo treino) e não promete lucro. Nenhuma das regras atuais foi aprovada nos testes: os sinais são para estudo e conta demo.

## O que faz hoje
- **Baixa os preços** do EUR/USD pelo MetaTrader 5 (conta demo).
- **Mostra o gráfico** em 1 hora, 4 horas e diário, atualizando sozinho com a janela preta aberta.
- **Aponta sinais** de três regras, com preço, stop e alvo:
  1. preço cruza a média de 50;
  2. a mesma, só a favor da média de 200 do diário;
  3. rompimento da máxima ou mínima de ontem, a favor da média de 200.
- **Testa cada regra** nos preços carregados: operações, acertos, resultado, pior queda e fator de lucro.
- **Calcula o tamanho da operação** para arriscar só o percentual definido.
- **Opera na demo:** na aba "Operar (demo)" você vê o estado em cartões e confirma cada proposta, ou liga o modo automático.
- **Acompanha o teste:** um placar com operações, acertos, resultado e pior queda, e cartões com o que está aberto.
- **Modo treino:** abre muitas operações curtas na demo (candle de 1 min, até 5 abertas), só para ver o robô trabalhando. Tem placar separado e não é uma estratégia.
- **Sete pares:** gráfico e sinais de EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD, USD/CHF e NZD/USD, mais uma aba com todos lado a lado.
- **Negociações e diário:** tabela das operações rolando, curva de resultado, resultado por par e hora, e anotações.
- **Relógio das sessões:** Ásia, Londres e Nova York.
- **Abre no celular:** com senha e QR code, pela sua rede Tailscale.

## O que não faz
- Não opera em conta real: ela é bloqueada. Os modos automático e treino vêm desligados e só valem na demo.
- Não manda aviso no celular (mas dá para [abrir o painel pelo celular](docs/GUIA.md)).
- O teste não considera o juro de virar a noite (swap) nem a variação do spread.

## Como usar
Precisa de Windows 10 ou 11 e internet.

**Primeira vez**
1. Baixe o projeto (**Code → Download ZIP**) e use **Extrair tudo**.
2. Dê dois cliques em **INICIAR.bat**. Ele instala o que faltar.
3. Quando pedir, crie uma **conta demo** no MetaTrader 5 (**Arquivo → Abrir uma conta → MetaQuotes**).
4. O painel abre no navegador.

**Nos outros dias:** dê dois cliques em **INICIAR.bat**. Ele abre o MetaTrader 5 se estiver fechado.

**No painel, aba de análise:** escolha a regra e o tempo, veja os sinais e o teste, e calcule o lote no quadro "Tamanho da operação".

**Para operar na demo:** aba **Operar (demo)**, confirme cada proposta ou ligue o automático. Há cartões com o resultado em aberto e um **modo treino**, separado do teste, só para ver o robô entrando e saindo. [Passo a passo](docs/GUIA.md).

**Pelo celular (opcional):** Tailscale nos dois aparelhos, depois é só ler o QR code do painel.

**Para ajustar** capital, risco, stop e alvo: edite o `config.js` no Bloco de Notas, salve e aperte F5.

Detalhes e problemas comuns: **[Guia completo](docs/GUIA.md)**. Critérios de risco e aprovação: **[Regras](docs/REGRAS.md)**. Quem decide, como mudar e o que fazer em problemas: **[Governança](docs/GOVERNANCA.md)**.

## Habilidades para o Claude
Opcional: o painel funciona sem isso. Quem usar o Claude Code pode abrir esta pasta e pedir em português.

| Habilidade | Peça assim | O que ele faz |
|---|---|---|
| `ajustar-painel` | "Muda o risco para 0,3%" | Altera o `config.js` ou a tela e explica o efeito |
| `testar-estrategia` | "Testa esta regra: compra quando..." | Escreve a regra, testa no histórico e diz se passa nos critérios |

Para testar regras é preciso ter o [Node.js](https://nodejs.org) instalado e os preços já baixados pelo `INICIAR.bat`.

## Próximas evoluções
Ideias, sem prazo. A ordem pode mudar conforme o uso.

**Próximos passos**
- Ajustar telas e textos depois do primeiro uso real.
- Novas ideias de entrada e de saída.
- Mostrar no painel o resultado da avaliação no histórico completo.

**Depois**
- Comparar as operações da demo com o que o histórico previa.
- Incluir swap e spread real no teste.
- Testar as regras nos outros pares pela tela, e ouro.

**Mais adiante**
- Aviso no celular quando surgir um sinal.
- Ações e cripto.

Uma regra só deixa de ser "estudo" se cumprir os critérios de [Regras](docs/REGRAS.md), incluindo 3 meses em conta demo.

## Arquivos
| Onde | O que é |
|---|---|
| `INICIAR.bat` | instala, atualiza os preços e abre o painel |
| `ABRIR.html` | o painel |
| `config.js` | seus ajustes |
| `app/` | a tela |
| `robo.py` | o robô: serve o painel e envia ordens na demo |
| `estrategias.py` | as três regras para o robô |
| `atualizar.py` | baixa os preços |
| `acesso.py` | senha e acesso pelo celular |
| `dados/` | preços baixados (não vão para o GitHub) |
| `docs/` | guia, regras e governança |
| `.claude/skills/` | habilidades para o Claude |
