# Governança

Quem decide o quê, como mudar e o que fazer quando algo dá errado.

## Papéis
| Papel | Pode |
|---|---|
| Dono do projeto | Mudar regras e travas, liberar convites no GitHub, decidir sobre conta real |
| Quem opera | Usar o painel, ajustar o `config.js` e as travas da tela, sugerir mudanças |
| Claude (opcional) | Ajustar e testar quando alguém pedir. Não envia para o GitHub nem libera conta real por conta própria |

## O que nunca muda sem decisão do dono
1. Ordens só em conta demo. Não existe botão nem ajuste para conta real: liberar exige alterar o `robo.py`.
2. Limites de perda de [REGRAS.md](REGRAS.md).
3. Critérios de aprovação de uma estratégia.
4. Acesso de fora só pelo Tailscale, com senha.

## Como mudar alguma coisa
1. Escreva o que quer mudar e por quê.
2. Se for regra de entrada ou saída, teste no histórico antes (habilidade `testar-estrategia`).
3. Se mudar uma regra, altere os dois arquivos: `app/estrategias.js` e `estrategias.py`.
4. Atualize o guia e, se preciso, este documento.
5. Envie para o GitHub com uma mensagem que diga o que mudou.

O histórico de mudanças é o próprio histórico do GitHub (**Commits**). Travas e `config.js` alterados durante um teste ficam anotados, com data, na aba **Operar (demo)**.

## Durante um teste
- Um teste por vez, com um placar só.
- Evite mudar regra no meio: ganho ou perda isolada não prova nada. Se mudar, anote a data e leia o resultado sabendo que são duas fases.
- Revise o placar em intervalos combinados, por exemplo uma vez por semana.
- Só se fala em conta real depois de cumprir todos os critérios de [REGRAS.md](REGRAS.md).

## Modo treino
- Serve para conferir o robô, nunca para aprovar regra.
- Só conta demo, placar separado, 0,01 lote e até 5 abertas e no máximo 200 operações por dia.

## Dados e segurança
| Item | Onde fica | Vai para o GitHub? |
|---|---|---|
| Senha da conta MetaTrader | Com o dono da conta | Não |
| Senha do celular (só a impressão dela) | `dados/acesso.json` | Não |
| Preços, operações e placar | `dados/` | Não |
| Seus ajustes | `config.js` | Sim, o padrão. Não anote dados pessoais nele |

O repositório é privado. Antes de enviar, confira a lista de arquivos alterados.

## Se algo der errado
| Situação | Faça |
|---|---|
| Quero parar as ordens novas | Aba **Operar (demo)** → **Desligar automático**, **Desligar treino** ou **Desligar robô** |
| O painel não responde | Desligue o **Algo Trading** no MetaTrader (Ctrl+E) e feche a janela preta |
| Quero sair de uma operação | **Fechar agora** no painel, ou feche pelo MetaTrader |
| Perdi o celular | Troque a senha no computador (derruba os acessos) e remova o aparelho no Tailscale |
| Quero encerrar o acesso pelo celular | No computador: `tailscale serve --https=443 off` |
| O computador reiniciou | Abra o MetaTrader e o `INICIAR.bat` |

Fechar a janela preta não fecha operações: stop e alvo continuam no MetaTrader.
