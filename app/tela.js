(function () {
  const $ = id => document.getElementById(id);
  const cfg = { ...window.CONFIG }, P = window.PRECOS;
  const custoEuro = cfg.custoPorTrade;
  const TEMPOS = [[1, '1 hora'], [4, '4 horas'], [24, 'Diário']];
  let base = P ? P.candles : Motor.exemplo(9000), tempo = 1, regra = Estrategias.LISTA[0];
  let nome = P ? `${P.par} · atualizado em ${P.atualizado}` : 'DADOS DE EXEMPLO (inventados)', demo = !P;
  let candles, res, media, ctx, nomeRobo = nome;
  const num = (x, c = 2) => x.toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });
  const temHora = () => base[0].d.length > 10 && Motor.agrupar(base, 1) !== null;
  const doTempo = h => (temHora() && Estrategias.fechados(base, h)) || base;

  // Roda a regra escolhida num conjunto de candles.
  function rodar(c) {
    const contexto = Estrategias.contexto(c) || c.map(() => null);
    return { ctx: contexto, res: Motor.backtest(c, cfg, regra.sinais(c, contexto)) };
  }

  function desenhar() {
    const tela = $('tela'), dpr = window.devicePixelRatio || 1;
    const W = tela.clientWidth, H = tela.clientHeight;
    tela.width = W * dpr; tela.height = H * dpr;
    const g = tela.getContext('2d'); g.scale(dpr, dpr);
    const ini = Math.max(0, candles.length - 120), vis = candles.slice(ini);
    const max = Math.max(...vis.map(k => k.h)), min = Math.min(...vis.map(k => k.l));
    const casas = max > 50 ? 2 : 5, larg = (W - 62) / vis.length;
    const y = p => 10 + (max - p) / (max - min || 1) * (H - 20);
    const x = i => (i - ini) * larg + larg / 2;
    g.font = '11px Consolas,monospace';
    for (let i = 0; i <= 4; i++) {
      const p = min + (max - min) * i / 4;
      g.fillStyle = '#1d2633'; g.fillRect(0, y(p), W - 60, 1);
      g.fillStyle = '#8b98a9'; g.fillText(p.toFixed(casas), W - 54, y(p) + 4);
    }
    vis.forEach((k, n) => {
      const cx = x(ini + n);
      g.fillStyle = k.c >= k.o ? '#26d07c' : '#ff5c6c';
      g.fillRect(cx - 0.5, y(k.h), 1, y(k.l) - y(k.h));
      g.fillRect(cx - larg * 0.35, y(Math.max(k.o, k.c)), Math.max(1, larg * 0.7), Math.max(1, Math.abs(y(k.o) - y(k.c))));
    });
    const series = regra.id === 'rompimento'
      ? [[ctx.map(c => c && c.max), '#e8b84a'], [ctx.map(c => c && c.min), '#4aa8ff']]
      : [[media, '#e8b84a']];
    for (const [serie, cor] of series) {
      g.strokeStyle = cor; g.lineWidth = 1.5; g.beginPath();
      let primeiro = true;
      for (let i = ini; i < candles.length; i++) {
        if (serie[i] === null || serie[i] < min || serie[i] > max) { primeiro = true; continue; }
        g[primeiro ? 'moveTo' : 'lineTo'](x(i), y(serie[i])); primeiro = false;
      }
      g.stroke();
    }
    g.textAlign = 'center';
    for (const t of res.trades) {
      if (t.i < ini) continue;
      g.fillStyle = '#fff';
      g.fillText(t.lado > 0 ? '▲' : '▼', x(t.i), t.lado > 0 ? y(candles[t.i].l) + 13 : y(candles[t.i].h) - 4);
    }
    $('legenda').innerHTML = (regra.id === 'rompimento'
      ? '<span class="amarelo">━ máxima de ontem</span><span class="azul">━ mínima de ontem</span>'
      : '<span class="amarelo">━ média de 50</span>') + '<span>▲ compra ▼ venda (simuladas)</span>';
  }

  function resumo() {
    const n = res.trades.length, ret = (res.saldo / cfg.capital - 1) * 100;
    const linhas = [
      ['Operações', n],
      ['Acertos', num(res.acerto, 0) + '%'],
      ['Resultado', num(ret) + '%', ret >= 0 ? 'sobe' : 'desce'],
      ['Saldo final', num(res.saldo)],
      ['Pior queda', num(res.quedaMax) + '%', 'desce'],
      ['Fator de lucro', res.fatorLucro === null ? '—' : num(res.fatorLucro)]
    ];
    $('resumo').innerHTML = linhas.map(([a, b, c]) => `<dt>${a}</dt><dd class="${c || ''}">${b}</dd>`).join('');
    const avisos = [];
    if (demo) avisos.push('Os preços na tela são inventados. Use o INICIAR.bat ou abra um CSV.');
    if (n < 100) avisos.push(`Só ${n} operações neste teste: pouco para concluir qualquer coisa.`);
    $('aviso').textContent = avisos.join(' ');
  }

  function comparar() {
    $('comparar').innerHTML = !temHora() ? '<tr><td>Precisa de um CSV de 1 hora.</td></tr>'
      : '<tr><th>Tempo</th><th>Oper.</th><th>Result.</th><th>Queda</th></tr>' + TEMPOS.map(([h, t]) => {
        const b = rodar(doTempo(h)).res, ret = (b.saldo / cfg.capital - 1) * 100;
        return `<tr><td>${t}</td><td>${b.trades.length}</td><td class="${ret >= 0 ? 'sobe' : 'desce'}">${num(ret, 1)}%</td><td>${num(b.quedaMax, 1)}%</td></tr>`;
      }).join('');
  }

  function sinais() {
    const lista = demo || !temHora() ? [] : Estrategias.sinaisAtuais(base, cfg);
    $('sinais').hidden = !lista.length;
    const p = x => x.toFixed(x > 50 ? 2 : 5);
    $('listaSinais').innerHTML = '<tr><th>Regra</th><th>Tempo</th><th>Lado</th><th>Quando</th><th>Preço</th><th>Stop</th><th>Alvo</th></tr>'
      + lista.map(s => `<tr class="${s.atras ? 'velho' : ''}"><td>${s.regra}</td><td>${s.tempo}</td>
        <td class="${s.lado > 0 ? 'sobe' : 'desce'}">${s.lado > 0 ? 'compra' : 'venda'}</td>
        <td>${s.atras ? `há ${s.atras} candles` : 'AGORA'} (${s.quando})</td>
        <td>${p(s.entrada)}</td><td>${p(s.stop)}</td><td>${p(s.alvo)}</td></tr>`).join('');
  }

  function lote() {
    const v = id => Number($(id).value);
    const q = Motor.tamanhoPosicao(v('capital'), v('risco'), v('entrada'), v('stop'), v('conversao'));
    $('lote').textContent = q ? `${num(Math.floor(q), 0)} unidades = ${num(Math.floor(q / 1000) / 100)} lote` : '—';
  }

  function preencher() {
    const k = base[base.length - 1], casas = k.c > 50 ? 2 : 5;
    const a = Motor.atr(candles, cfg.periodoATR).pop() || k.h - k.l;
    $('entrada').value = k.c.toFixed(casas);
    $('stop').value = (k.c - Number($('lado').value) * a * cfg.stopEmATR).toFixed(casas);
    lote();
  }

  function atualizar() {
    candles = doTempo(tempo);
    ({ ctx, res } = rodar(candles));
    media = Motor.media(candles.map(k => k.c), 50);
    const k = base[base.length - 1], ant = base[base.length - 2];
    const casas = k.c > 50 ? 2 : 5, var_ = (k.c / ant.c - 1) * 100;
    $('titulo').textContent = `${nome} · ${candles.length} candles`;
    $('ticker').innerHTML = `${k.c.toFixed(casas)} <span class="${var_ >= 0 ? 'sobe' : 'desce'}">${var_ >= 0 ? '▲' : '▼'} ${num(var_)}%</span>`;
    $('tempos').innerHTML = temHora()
      ? TEMPOS.map(([h, t]) => `<button data-h="${h}" class="${h === tempo ? 'ativo' : ''}">${t}</button>`).join('') : '';
    $('regras').innerHTML = Estrategias.LISTA
      .map(e => `<button data-r="${e.id}" class="${e === regra ? 'ativo' : ''}">${e.nome}</button>`).join('');
    comparar(); resumo(); desenhar(); preencher();
  }

  $('capital').value = cfg.capital;
  $('risco').value = cfg.riscoPorTrade;
  for (const id of ['capital', 'risco', 'entrada', 'stop', 'conversao']) $(id).addEventListener('input', lote);
  $('lado').addEventListener('change', preencher);
  $('tempos').addEventListener('click', e => {
    if (e.target.dataset.h) { tempo = Number(e.target.dataset.h); atualizar(); }
  });
  $('regras').addEventListener('click', e => {
    if (e.target.dataset.r) { regra = Estrategias.LISTA.find(x => x.id === e.target.dataset.r); atualizar(); }
  });
  $('arquivo').addEventListener('change', async e => {
    const f = e.target.files[0];
    if (!f) return;
    const lidos = Motor.lerCSV(await f.text());
    if (lidos.length < 30) { $('aviso').textContent = 'Não consegui ler esse arquivo. Veja dados/LEIA-ME.md.'; return; }
    base = lidos; tempo = 1; nome = f.name; demo = false; sinais(); atualizar();
  });
  window.addEventListener('resize', desenhar);
  // preços novos vindos do robô (não mexe num arquivo CSV aberto à mão)
  // outro par escolhido no alto da tela
  window.addEventListener('par', e => {
    const { par, candles: c } = e.detail;
    base = c; demo = false;
    nome = nomeRobo = `${par} · atualizado em ${new Date().toLocaleString('pt-BR')}`;
    cfg.custoPorTrade = custoEuro * (par.endsWith('JPY') ? 100 : 1);
    // lucro em dólar: pares que começam com USD são cotados em outra moeda
    $('conversao').value = par.startsWith('USD') ? (1 / c.at(-1).c).toFixed(5) : 1;
    sinais(); atualizar();
  });
  window.addEventListener('precos', e => {
    if (!P || nome !== nomeRobo || window.PAR_ATUAL !== 'EURUSD') return;
    base = e.detail;
    nome = nomeRobo = `${P.par} · atualizado em ${new Date().toLocaleString('pt-BR')}`;
    sinais(); atualizar();
  });
  sinais();
  atualizar();
})();
