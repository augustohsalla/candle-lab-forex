// Relógio das sessões, abas Mercado, Negociações e Diário. Só mostra; quem decide é o robo.py.
(function () {
  const $ = id => document.getElementById(id);
  const token = window.ROBO_TOKEN;
  const dinheiro = x => 'US$ ' + x.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const num = (x, c) => x.toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });
  const cor = x => x > 0 ? 'sobe' : x < 0 ? 'desce' : '';
  const casas = par => par.endsWith('JPY') ? 3 : 5;
  const hora = s => new Date(s * 1000).toISOString().slice(5, 16).replace(/(\d\d)-(\d\d)T/, '$2/$1 ');
  const origem = o => o.treino ? 'treino' : o.robo ? 'teste' : 'à mão';
  const COMO = { alvo: 'alvo', stop: 'stop', tempo: 'tempo', mao: 'fechada' };

  function el(pai, tag, texto, classe) {
    const e = document.createElement(tag);
    if (texto !== undefined) e.textContent = texto;
    if (classe) e.className = classe;
    pai.appendChild(e);
    return e;
  }
  function linha(tabela, celulas, th) {
    const tr = el(tabela, 'tr');
    for (const c of celulas) {
      const [texto, classe] = Array.isArray(c) ? c : [c];
      el(tr, th ? 'th' : 'td', texto, classe);
    }
    return tr;
  }
  async function api(caminho, corpo) {
    const r = await fetch('/api/' + caminho, { method: corpo ? 'POST' : 'GET',
      headers: { 'X-Token': token }, body: corpo ? JSON.stringify(corpo) : undefined });
    if (r.status === 403) location.reload();
    const j = await r.json();
    if (!r.ok) throw new Error(j.erro);
    return j;
  }

  // Sessões em horário UTC (aproximado: muda 1 h no horário de verão de cada praça).
  const SESSOES = [['Ásia (Tóquio)', 0, 9], ['Londres', 8, 17], ['Nova York', 13, 22]];
  function relogio() {
    const d = new Date(), h = d.getUTCHours() + d.getUTCMinutes() / 60, dia = d.getUTCDay();
    const fimDeSemana = dia === 6 || (dia === 5 && h >= 22) || (dia === 0 && h < 22);
    const feriado = ['0-1', '11-25'].includes(`${d.getUTCMonth()}-${d.getUTCDate()}`);
    const local = u => new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), u))
      .toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
    const r = $('relogio'); r.textContent = '';
    if (fimDeSemana || feriado) {
      el(r, 'span', feriado ? 'Feriado: mercado parado ou muito fraco' : 'Fim de semana: mercado fechado (reabre domingo à noite)', 'sessao');
      return;
    }
    for (const [nome, de, ate] of SESSOES) {
      const aberta = h >= de && h < ate;
      const s = el(r, 'span', undefined, 'sessao' + (aberta ? ' aberta' : ''));
      el(s, 'i', undefined, 'bola ' + (aberta ? 'verde' : 'cinza'));
      el(s, 'span', `${nome} ${aberta ? 'aberta até ' + local(ate) : 'abre ' + local(de)}`);
    }
  }

  // Abas: cada botão data-aba="x" mostra o bloco abaX.
  const botoes = [...document.querySelectorAll('[data-aba]')];
  const blocoDe = nome => $('aba' + nome[0].toUpperCase() + nome.slice(1));
  botoes.forEach(b => b.addEventListener('click', () => {
    botoes.forEach(x => { x.classList.toggle('ativo', x === b); blocoDe(x.dataset.aba).hidden = x !== b; });
    window.dispatchEvent(new Event('resize'));
    window.dispatchEvent(new Event('aba'));
  }));

  // Troca do par na aba Análise
  const seletor = $('par');
  window.PAR_ATUAL = 'EURUSD';
  async function escolher(par) {
    if (!token) return;
    try {
      const candles = await api('precos?par=' + par);
      window.PAR_ATUAL = seletor.value = par;
      window.dispatchEvent(new CustomEvent('par', { detail: { par, candles } }));
    } catch (e) { $('aviso').textContent = e.message; seletor.value = window.PAR_ATUAL; }
  }
  seletor.addEventListener('change', () => escolher(seletor.value));
  seletor.hidden = !token;

  async function mercado() {
    const lista = await api('mercado'), t = $('tabelaMercado'); t.textContent = '';
    linha(t, ['Par', 'Preço', 'Hoje', 'Tendência', 'Oscilou (pips)', 'Spread (pips)', 'Sinais agora'], true);
    for (const m of lista) {
      if (m.erro) { linha(t, [m.par, m.erro]); continue; }
      const tr = linha(t, [m.par, m.preco.toFixed(casas(m.par)), [num(m.variacao, 2) + '%', cor(m.variacao)],
        [m.tendencia > 0 ? '▲ alta' : m.tendencia < 0 ? '▼ baixa' : '—', cor(m.tendencia)],
        num(m.amplitude, 0), num(m.spread, 1),
        m.parado ? 'mercado parado' : m.sinais.map(s => `${s.lado > 0 ? 'compra' : 'venda'} ${s.tempo}`).join(', ') || '—']);
      tr.className = 'clicavel';
      tr.onclick = () => { escolher(m.par); botoes[0].click(); };
    }
  }

  function negociacoes(d) {
    const t = $('tabelaAbertas'); t.textContent = '';
    const total = d.abertas.reduce((a, o) => a + o.resultado, 0);
    $('totalAberto').textContent = `${d.abertas.length} aberta(s) · em aberto agora ${dinheiro(total)}`;
    linha(t, ['Status', 'Origem', 'Par', 'Lado', 'Lote', 'Entrada', 'Agora', 'Stop', 'Alvo', 'Resultado', ''], true);
    for (const o of d.abertas) {
      const tr = linha(t, ['', origem(o), o.par, [o.lado > 0 ? 'compra' : 'venda', o.lado > 0 ? 'sobe' : 'desce'],
        String(o.lote), o.preco.toFixed(casas(o.par)), o.atual.toFixed(casas(o.par)),
        o.stop ? o.stop.toFixed(casas(o.par)) : '—', o.alvo ? o.alvo.toFixed(casas(o.par)) : '—',
        [dinheiro(o.resultado), cor(o.resultado)], '']);
      el(tr.cells[0], 'i', undefined, 'bola ' + o.cor).title = o.status;
      el(tr.cells[0], 'span', ' ' + o.status);
      if (o.robo || o.treino) {
        const b = el(tr.cells[10], 'button', 'Fechar', 'claro');
        b.onclick = async () => {
          if (b.textContent !== 'Confirmar') { b.textContent = 'Confirmar'; return; }
          try { await api('fechar', { ticket: o.ticket }); } catch (e) { $('totalAberto').textContent = e.message; return; }
          atualizar(true);
        };
      }
    }
    if (!d.abertas.length) linha(t, ['Nenhuma operação aberta.']);
    const f = $('tabelaFechadas'); f.textContent = '';
    linha(f, ['Quando', 'Origem', 'Par', 'Lado', 'Lote', 'Como saiu', 'Resultado'], true);
    for (const o of d.encerradas.slice(0, 50))
      linha(f, [hora(o.quando), origem(o), o.par, o.lado > 0 ? 'compra' : 'venda', String(o.lote), COMO[o.fim] || '—',
        [dinheiro(o.resultado), cor(o.resultado)]]);
    if (!d.encerradas.length) linha(f, ['Nenhuma ainda.']);
  }

  function curva(ops) {
    const svg = $('curva'), pontos = [0];
    for (const o of [...ops].sort((a, b) => a.quando - b.quando)) pontos.push(pontos.at(-1) + o.resultado);
    const max = Math.max(...pontos), min = Math.min(...pontos), L = 600, A = 140;
    const x = i => (pontos.length > 1 ? i / (pontos.length - 1) : 0) * (L - 10) + 5;
    const y = v => A - 8 - (v - min) / (max - min || 1) * (A - 16);
    svg.innerHTML = `<line x1="0" x2="${L}" y1="${y(0)}" y2="${y(0)}" stroke="#2a3647" stroke-dasharray="4 4"/>`
      + `<polyline fill="none" stroke="${pontos.at(-1) >= 0 ? '#26d07c' : '#ff5c6c'}" stroke-width="2" points="${pontos.map((v, i) => `${x(i)},${y(v)}`).join(' ')}"/>`;
    const acertos = ops.filter(o => o.resultado > 0).length;
    $('curvaTexto').textContent = ops.length ? `${ops.length} operações · ${Math.round(acertos / ops.length * 100)}% de acerto · resultado ${dinheiro(pontos.at(-1))}`
      : 'Nenhuma operação encerrada ainda.';
  }

  function agrupado(tabela, titulo, ops, chave) {
    const g = new Map();
    for (const o of ops) {
      const x = g.get(chave(o)) || [0, 0, 0];
      g.set(chave(o), [x[0] + 1, x[1] + (o.resultado > 0), x[2] + o.resultado]);
    }
    tabela.textContent = '';
    linha(tabela, [titulo, 'Oper.', 'Ganhas', 'Resultado'], true);
    for (const [k, [n, v, r]] of [...g].sort()) linha(tabela, [k, String(n), String(v), [dinheiro(r), cor(r)]]);
  }

  function diario(d) {
    const filtro = $('filtroDiario').value;
    const ops = d.encerradas.filter(o => filtro === 'todas' || origem(o) === filtro);
    curva(ops);
    agrupado($('porPar'), 'Par', ops, o => o.par);
    agrupado($('porHora'), 'Hora de saída (MetaTrader)', ops, o => new Date(o.quando * 1000).toISOString().slice(11, 13) + 'h');
    // não redesenha enquanto a pessoa escreve uma anotação
    const t = $('tabelaNotas');
    if (t.contains(document.activeElement)) return;
    t.textContent = '';
    linha(t, ['Quando', 'Origem', 'Par', 'Resultado', 'Por que entrou / o que aprendi'], true);
    for (const o of ops.slice(0, 30)) {
      const tr = linha(t, [hora(o.quando), origem(o), o.par, [dinheiro(o.resultado), cor(o.resultado)], '']);
      const campo = el(tr.cells[4], 'input', undefined, 'nota');
      campo.value = o.nota; campo.maxLength = 300; campo.placeholder = 'escreva e aperte Enter';
      campo.onchange = async () => {
        try { await api('nota', { id: o.id, texto: campo.value }); o.nota = campo.value; campo.classList.add('salva'); }
        catch (e) { campo.classList.remove('salva'); $('curvaTexto').textContent = e.message; }
        campo.blur();
      };
    }
  }

  let ocupado = false, ultimoDiario;
  async function atualizar(forcar) {
    const aba = botoes.find(b => b.classList.contains('ativo')).dataset.aba;
    if (!['mercado', 'negociacoes', 'diario'].includes(aba) || (ocupado && !forcar)) return;
    if (!token) { $('semRobo' + aba).textContent = 'Abra o painel pelo INICIAR.bat.'; return; }
    ocupado = true;
    try {
      if (aba === 'mercado') await mercado();
      else {
        ultimoDiario = await api('diario');
        // não troca a tabela no meio de um "Confirmar"
        if (aba === 'diario') diario(ultimoDiario);
        else if (forcar || !$('tabelaAbertas').textContent.includes('Confirmar')) negociacoes(ultimoDiario);
      }
      $('semRobo' + aba).textContent = '';
    } catch (e) { $('semRobo' + aba).textContent = e.message; }
    finally { ocupado = false; }
  }
  $('filtroDiario').addEventListener('change', () => ultimoDiario && diario(ultimoDiario));
  window.addEventListener('aba', () => atualizar(true));
  setInterval(atualizar, 5000);
  relogio();
  setInterval(relogio, 30000);
})();
