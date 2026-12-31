# Candle Lab Forex
Painel de forex (7 pares; o teste automático é só EUR/USD) para uma pessoa que opera mas não é técnica.

## Regras do projeto
- Textos em português simples.
- `ABRIR.html` precisa abrir com dois cliques (sem build, sem ES modules, sem fetch).
- Instalação e uso passam só pelo `INICIAR.bat`; dependência nova precisa entrar nele e em `docs/GUIA.md`.
- Ordens só pelo `robo.py`: só conta demo, dentro das travas ajustáveis na tela, confirmadas na tela ou pelo modo automático (fica ligado até a pessoa desligar), com as travas de `docs/REGRAS.md`. Conta real só com pedido explícito do dono do projeto.
- Nunca prometer retorno nem gravar senhas em texto puro. Acesso de fora só pelo Tailscale, nunca pela internet aberta.
- Não automatizar download de fonte cujos termos proíbam (Dukascopy proíbe).
- Risco e critérios de aprovação em `docs/REGRAS.md`.
- Papéis, mudanças e problemas em `docs/GOVERNANCA.md`: siga e mantenha atualizado.

## Onde fica
- `app/motor.js` cálculos, `app/estrategias.js` regras na tela (espelhadas em `estrategias.py`, usado pelo robô: mude as duas), `app/tela.js` tela, `app/mais.js` sessões, abas Mercado, Negociações e Diário, `atualizar.py` preços.
- Habilidades em `.claude/skills/`.
