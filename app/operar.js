// Aba "Operar (demo)". A tela só pede; quem decide se pode é o robo.py.
(function () {
  const $ = id => document.getElementById(id);
  const token = window.ROBO_TOKEN;
  let ocupado = false;
  for (const e of Estrategias.LISTA) $('autoRegra').add(new Option(e.nome));
  $('autoRegra').add(new Option('todas'));
  $('autoRegra').value = 'todas';
  // enquanto a pessoa edita as travas, a atualização não sobrescreve
  let editando = false;
  for (const id of ['maxOperacoes', 'riscoTotal']) $(id).addEventListener('input', () => { editando = true; });

  document.querySelectorAll('[data-aba]').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('[data-aba]').forEach(x => x.classList.toggle('ativo', x === b));
    $('abaAnalise').hidden = b.dataset.aba !== 'analise';
    $('abaOperar').hidden = b.dataset.aba !== 'operar';
    if (b.dataset.aba === 'operar') atualizar(); else window.dispatchEvent(new Event('resize'));
  }));

  async function api(caminho, corpo) {
    const r = await fetch('/api/' + caminho, { method: corpo ? 'POST' : 'GET',
      headers: { 'X-Token': token }, body: corpo ? JSON.stringify(corpo) : undefined });
    // o robô foi reiniciado: a página se recarrega sozinha
    if (r.status === 403) location.reload();
    const j = await r.json();
    if (!r.ok) throw new Error(j.erro);
    return j;
  }

  function el(pai, tag, texto, classe) {
    const e = document.createElement(tag);
    if (texto !== undefined) e.textContent = texto;
    if (classe) e.className = classe;
    pai.appendChild(e);
    return e;
  }
  const dinheiro = x => 'US$ ' + x.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  let senhaPronta = false;
  // sem letras que se confundem (l, 1, o, 0)
  const gerarSenha = () => [...crypto.getRandomValues(new Uint32Array(10))]
    .map(n => 'abcdefghjkmnpqrstuvwxyz23456789'[n % 31]).join('');
  $('verSenha').onclick = () => {
    const c = $('senhaCelular'), esconder = c.type === 'text';
    c.type = esconder ? 'password' : 'text';
    $('verSenha').textContent = esconder ? 'Ver senha' : 'Esconder';
  };
  let qrAte = 0;
  function apagarQr(texto) {
    qrAte = 0;
    $('qr').textContent = '';
    $('desligarQr').hidden = true;
    $('salvarSenha').textContent = 'Gerar outro QR';
    $('infoCelular').textContent = texto;
  }
  // contagem regressiva
  setInterval(() => {
    if (!qrAte) return;
    const s = Math.ceil((qrAte - Date.now()) / 1000);
    if (s <= 0) apagarQr('O QR code venceu. Gere outro.');
    else $('infoCelular').textContent = `Leia agora: ${s} s. Com o Tailscale ligado no celular, leia e toque em "Entrar". Vale uma vez só.`;
  }, 500);
  $('desligarQr').onclick = async () => {
    try { await api('parear', { desligar: true }); apagarQr('QR code desligado.'); }
    catch (e) { $('retorno').textContent = e.message; }
  };
  $('salvarSenha').onclick = async () => {
    const c = $('senhaCelular');
    try {
      if (c.value) await api('senha', { senha: c.value });
      const r = await api('parear', { segundos: Number($('tempoQr').value) });
      $('qr').innerHTML = r.qr;  // SVG gerado pelo próprio robô, neste computador
      qrAte = Date.now() + r.segundos * 1000;
      $('desligarQr').hidden = false;
      $('salvarSenha').textContent = 'Gerar outro QR';
      c.value = ''; c.type = 'password'; $('verSenha').textContent = 'Ver senha';
      $('retorno').textContent = '';
    } catch (e) { $('retorno').textContent = e.message; }
    atualizar(true);
  };

  // Bolinha colorida + texto (a cor nunca vai sozinha)
  function status(pai, o) {
    const s = el(pai, 'span', undefined, 'status');
    el(s, 'i', undefined, 'bola ' + o.cor);
    el(s, 'span', o.status);
  }

  // Dois cliques: o primeiro arma, o segundo envia.
  function botao(pai, texto, acao) {
    const b = el(pai, 'button', texto, 'acao');
    let armado;
    b.onclick = async () => {
      if (!armado) {
        b.textContent = 'Clique de novo para confirmar';
        armado = setTimeout(() => { armado = null; b.textContent = texto; }, 5000);
        return;
      }
      clearTimeout(armado); armado = null; b.disabled = true;
      try { await acao(); $('retorno').textContent = 'Feito.'; }
      catch (e) { $('retorno').textContent = e.message; }
      atualizar(true);
    };
  }

  async function atualizar(forcar) {
    if (ocupado || $('abaOperar').hidden) return;
    if (!token) { $('estadoRobo').textContent = 'Para operar, abra o painel pelo INICIAR.bat e deixe a janela preta aberta.'; return; }
    // não redesenha enquanto a pessoa está no meio de uma confirmação
    if (!forcar && $('abaOperar').textContent.includes('Clique de novo')) return;
    ocupado = true;
    try {
      const [p, candles] = [await api('painel'), await api('precos')];
      const sinais = Estrategias.sinaisAtuais(candles, window.CONFIG).filter(s => !s.atras);
      const planos = [];
      for (const s of sinais) {
        try { planos.push([s, await api('simular', s)]); } catch (e) { planos.push([s, null, e.message]); }
      }

      const r = p.resultados, limiteDia = p.banca * p.limites.dia / 100;
      const cartoes = $('cartoes'); cartoes.textContent = '';
      // Só o que já está aberto: não é previsão de lucro. 100.000 = unidades em 1 lote de EUR/USD.
      const noNivel = nivel => p.posicoes.reduce((t, o) => t + (o[nivel] ? (o[nivel] - o.preco) * o.lado * o.lote * 100000 : 0), 0);
      const aberto = p.posicoes.reduce((t, o) => t + o.resultado, 0);
      for (const [titulo, valor, cor] of [
        ['MetaTrader', p.conectado ? 'Conectado' : 'Sem conexão', p.conectado ? 'bom' : 'ruim'],
        ['Conta', 'DEMO ' + p.conta, 'bom'],
        ['Algo Trading', p.algo ? 'Ligado' : 'Desligado', p.algo ? 'bom' : 'atencao'],
        ['Robô', p.ligado ? 'Ligado' : 'Desligado', p.ligado ? 'bom' : 'ruim'],
        ['Automático', p.auto.ligado ? 'Ligado · ' + p.auto.tempo : 'Desligado', p.auto.ligado ? 'bom' : ''],
        ['Operações abertas', `${p.posicoes.filter(o => o.robo).length} de ${p.travas.maxOperacoes}` + (p.posicoes.some(o => !o.robo && !o.treino) ? ' + manuais' : ''), ''],
        ['Em aberto agora', dinheiro(aberto), aberto < 0 ? 'ruim' : aberto > 0 ? 'bom' : ''],
        ['Se bater os alvos', dinheiro(noNivel('alvo')), ''],
        ['Se bater os stops', dinheiro(noNivel('stop')), p.posicoes.some(o => !o.stop) ? 'ruim' : ''],
        ['Resultado fechado', dinheiro(r.fechado), r.fechado < 0 ? 'ruim' : ''],
        ['Perda hoje', `${dinheiro(r.perda.dia)} de ${dinheiro(limiteDia)}`, r.perda.dia >= limiteDia ? 'ruim' : '']
      ]) {
        const c = el(cartoes, 'div', undefined, 'cartao ' + cor);
        el(c, 'small', titulo); el(c, 'b', valor);
      }
      $('estadoRobo').textContent = `Banca usada no cálculo ${dinheiro(p.banca)} · risco ${p.risco}% por operação`;

      $('celular').hidden = !p.acesso.local;  // senha só no computador
      if (!qrAte) {
        $('salvarSenha').textContent = p.acesso.senha && !$('senhaCelular').value ? 'Mostrar QR code' : 'Salvar e mostrar QR';
        if (!p.acesso.senha && !$('infoCelular').textContent) $('infoCelular').textContent = 'Primeira vez: clique em "Ver senha" e anote. Ela só é pedida se você entrar sem o QR code.';
      } else if (!p.acesso.qr_ativo && Date.now() < qrAte) {
        apagarQr('Aparelho conectado. O QR code foi usado.');
      }
      // primeira vez: já deixa uma senha forte pronta (escondida)
      if (!p.acesso.senha && !senhaPronta) { $('senhaCelular').value = gerarSenha(); senhaPronta = true; }
      if (p.acesso.senha) $('senhaCelular').placeholder = 'senha já criada';
      const com = $('comandos'); com.textContent = '';
      botao(com, p.algo ? 'Desligar Algo Trading' : 'Ligar Algo Trading', () => api('algo', { ligar: !p.algo }));
      botao(com, p.ligado ? 'Desligar robô' : 'Ligar robô', () => api('ligar', { ligado: !p.ligado }));

      if (!editando) for (const id of ['maxOperacoes', 'riscoTotal']) $(id).value = p.travas[id];
      const tb = $('travasBotao'); tb.textContent = '';
      botao(tb, 'Salvar travas', async () => {
        await api('travas', { maxOperacoes: Number($('maxOperacoes').value), riscoTotal: Number($('riscoTotal').value) });
        editando = false;
      });

      if (p.auto.ligado) { $('autoRegra').value = p.auto.regra; $('autoTempo').value = p.auto.tempo; }
      $('autoRegra').disabled = $('autoTempo').disabled = p.auto.ligado;
      const ab = $('autoBotao'); ab.textContent = '';
      botao(ab, p.auto.ligado ? 'Desligar automático' : 'Ligar automático',
        () => api('auto', { ligado: !p.auto.ligado, regra: $('autoRegra').value, tempo: $('autoTempo').value }));

      const t = p.treino, tr = $('treinoBotao'); tr.textContent = '';
      botao(tr, t.ligado ? 'Desligar treino' : 'Ligar treino', () => api('treino', { ligado: !t.ligado }));
      $('treinoPlacar').textContent = `${t.texto} Encerradas: ${t.operacoes} · ganhas: ${t.ganhos} · resultado ${dinheiro(t.resultado)}`;

      $('teste').textContent = (p.teste ? `Desde ${p.teste.inicio}. ` : 'O placar começa ao ligar o automático. ')
        + `Última conferência ${p.conferencia.quando}: ${p.conferencia.texto}`;
      const s_ = p.resumo, rc = $('resumoCiclo'); rc.textContent = '';
      for (const [titulo, valor] of [['Encerradas', String(s_.operacoes)], ['Acertos', Math.round(s_.acertos) + '%'],
        ['Resultado', dinheiro(s_.resultado)], ['Pior queda', s_.queda.toFixed(1) + '% da banca'],
        ['Fator de lucro', s_.fator === null ? '—' : s_.fator.toFixed(2)]]) {
        const c = el(rc, 'div', undefined, 'cartao');
        el(c, 'small', titulo); el(c, 'b', valor);
      }
      const dias = $('dias'); dias.textContent = '';
      for (const d of s_.dias) el(dias, 'p', `${d.dia}: ${d.operacoes} operação(ões), ${dinheiro(d.resultado)}`);
      const mud = $('mudancas'); mud.textContent = '';
      if (p.mudancas.length) el(mud, 'b', 'Mudanças durante o teste');
      for (const linha of p.mudancas) el(mud, 'p', linha);

      const prop = $('propostas'); prop.textContent = '';
      if (!planos.length) el(prop, 'p', 'Nenhum sinal no último candle fechado. A tela se atualiza sozinha.');
      for (const [s, plano, motivo] of planos) {
        const c = el(prop, 'div', undefined, 'proposta');
        el(c, 'b', `${s.lado > 0 ? 'COMPRA' : 'VENDA'} · ${s.regra} · ${s.tempo}`, s.lado > 0 ? 'sobe' : 'desce');
        el(c, 'span', ' estudo', 'selo');
        if (!plano) { el(c, 'p', motivo); continue; }
        el(c, 'p', `Entrada ${plano.preco.toFixed(5)} · stop ${plano.stop.toFixed(5)} · alvo ${plano.alvo.toFixed(5)} · ${plano.lote} lote`);
        el(c, 'p', `Se bater o stop: -${dinheiro(plano.perda)} · se bater o alvo: +${dinheiro(plano.ganho)}`);
        botao(c, 'Enviar na demo', () => api('confirmar', s));
      }

      const pos = $('abertas'); pos.textContent = '';
      if (!p.posicoes.length) el(pos, 'p', 'Nenhuma.');
      for (const o of p.posicoes) {
        const c = el(pos, 'div', undefined, 'proposta');
        status(c, o);
        el(c, 'p', `${o.lado > 0 ? 'Compra' : 'Venda'} ${o.lote} ${o.par} a ${o.preco.toFixed(5)} · stop ${o.stop ? o.stop.toFixed(5) : 'nenhum'} · alvo ${o.alvo ? o.alvo.toFixed(5) : 'nenhum'} · agora ${dinheiro(o.resultado)} · ${o.treino ? 'treino' : o.robo ? 'pelo painel' : 'feita à mão'}`);
        if (o.robo || o.treino) botao(c, 'Fechar agora', () => api('fechar', { ticket: o.ticket }));
      }

      const enc = $('encerradas'); enc.textContent = '';
      if (!p.encerradas.length) el(enc, 'p', 'Nenhuma.');
      for (const o of p.encerradas) {
        const c = el(enc, 'div', undefined, 'proposta');
        status(c, o);
        el(c, 'span', ` ${o.lado > 0 ? 'Compra' : 'Venda'} ${o.lote} ${o.par} · ${dinheiro(o.resultado)} · ${o.treino ? 'treino' : o.robo ? 'pelo painel' : 'feita à mão'}`);
      }

      const reg = $('registro'); reg.textContent = '';
      for (const linha of p.registro) el(reg, 'p', linha);
    } catch (e) {
      $('estadoRobo').textContent = e.message;
      $('propostas').textContent = '';
    } finally {
      ocupado = false;
    }
  }
  // Sem F5: a aba Operar atualiza a cada 15 s; o gráfico, quando fecha um candle novo.
  let ultimo = window.PRECOS && window.PRECOS.candles.at(-1).d;
  setInterval(atualizar, 15000);
  setInterval(async () => {
    if (!token) return;
    try {
      const candles = await api('precos');
      if (candles.at(-1).d !== ultimo) {
        ultimo = candles.at(-1).d;
        window.dispatchEvent(new CustomEvent('precos', { detail: candles }));
      }
    } catch (e) { /* robô fechado: tenta de novo na próxima */ }
  }, 30000);
})();
