// Cálculos. Sem tela aqui, para poder testar separado.
(function (raiz) {
  function media(v, n) {
    let s = 0;
    return v.map((x, i) => {
      s += x; if (i >= n) s -= v[i - n];
      return i >= n - 1 ? s / n : null;
    });
  }

  function atr(c, n) {
    const tr = c.map((k, i) => i === 0 ? k.h - k.l
      : Math.max(k.h - k.l, Math.abs(k.h - c[i - 1].c), Math.abs(k.l - c[i - 1].c)));
    return media(tr, n);
  }

  // Tamanho da posição: quanto comprar para perder só "risco%" se bater o stop.
  function tamanhoPosicao(capital, riscoPct, entrada, stop, conversao = 1) {
    const dist = Math.abs(entrada - stop) * conversao;
    if (!(dist > 0) || !(capital > 0) || !(riscoPct > 0)) return 0;
    return (capital * riscoPct / 100) / dist;
  }

  // Cruzamento de médias. Entra na ABERTURA do candle seguinte ao sinal
  // (senão o teste "vê o futuro"). Se stop e alvo cabem no mesmo candle, conta o stop.
  // sinais (opcional): 1 compra, -1 venda, decidido no fechamento do candle. Sem ele, usa as médias.
  function backtest(c, cfg, sinais) {
    const fech = c.map(k => k.c);
    const r = media(fech, cfg.mediaRapida), l = media(fech, cfg.mediaLenta);
    const a = atr(c, cfg.periodoATR);
    // cfg.saida: vazio = stop e alvo fixos | 'movel' = stop acompanha o preço | 'media' = sai ao fechar contra a média de 50
    const m50 = cfg.saida === 'media' ? media(fech, 50) : null;
    const semAlvo = cfg.saida === 'movel' || cfg.saida === 'media';
    const trades = [];
    let pos = null;
    for (let i = 1; i < c.length; i++) {
      const k = c[i], j = i - 1;
      if (!pos && a[j] > 0 && (sinais ? sinais[j] : j > 0 && l[j - 1] !== null)) {
        const cima = sinais ? sinais[j] > 0 : r[j - 1] <= l[j - 1] && r[j] > l[j];
        const baixo = sinais ? sinais[j] < 0 : r[j - 1] >= l[j - 1] && r[j] < l[j];
        if (cima || baixo) {
          const lado = cima ? 1 : -1, risco = a[j] * cfg.stopEmATR;
          pos = { lado, i, entrada: k.o, risco,
                  stop: k.o - lado * risco, alvo: semAlvo ? null : k.o + lado * risco * cfg.alvoEmR };
        }
      }
      if (pos) {
        const { lado, stop, alvo } = pos;
        let saida = null;
        const temAlvo = alvo !== null;
        // saída pela média decidida no candle anterior; ou gap além do stop/alvo: sai na abertura
        if (pos.sairNaAbertura || lado * (k.o - stop) <= 0 || (temAlvo && lado * (k.o - alvo) >= 0)) saida = k.o;
        else if (lado > 0 ? k.l <= stop : k.h >= stop) saida = stop;
        else if (temAlvo && (lado > 0 ? k.h >= alvo : k.l <= alvo)) saida = alvo;
        // ajustes feitos no fechamento, valem só a partir do candle seguinte
        if (saida === null && cfg.saida === 'movel') {
          const novo = k.c - lado * pos.risco;
          if (lado * (novo - pos.stop) > 0) pos.stop = novo;
        }
        if (saida === null && m50 && m50[i] !== null && lado * (k.c - m50[i]) < 0) pos.sairNaAbertura = true;
        if (saida !== null) {
          const R = (lado * (saida - pos.entrada) - cfg.custoPorTrade) / pos.risco;
          trades.push({ ...pos, fim: i, saida, R });
          pos = null;
        }
      }
    }
    let saldo = cfg.capital, pico = saldo, queda = 0, ganho = 0, perda = 0, vit = 0;
    for (const t of trades) {
      saldo *= 1 + t.R * cfg.riscoPorTrade / 100;
      pico = Math.max(pico, saldo);
      queda = Math.max(queda, (pico - saldo) / pico * 100);
      if (t.R > 0) { ganho += t.R; vit++; } else perda -= t.R;
    }
    return { trades, rapida: r, lenta: l, saldo, quedaMax: queda,
             acerto: trades.length ? vit / trades.length * 100 : 0,
             fatorLucro: perda ? ganho / perda : null };
  }

  // HistData vem no horário de Nova York. Somando 7h, o dia do forex (17h a 17h) vira um dia só.
  function deHistData(t) {
    const m = t.match(/^(\d{4})(\d{2})(\d{2}) (\d{2})(\d{2})\d{2}$/);
    return m && new Date(Date.UTC(+m[1], m[2] - 1, +m[3], +m[4] + 7, +m[5]))
      .toISOString().slice(0, 16).replace('T', ' ');
  }

  // CSV: data,abertura,maxima,minima,fechamento (com ou sem cabeçalho)
  function lerCSV(texto) {
    const out = [];
    for (const linha of texto.split(/\r?\n/)) {
      if (!linha.trim()) continue;
      const p = linha.split(linha.includes(';') ? ';' : linha.includes('\t') ? '\t' : ',')
        .map(x => x.trim().replace(/"/g, ''));
      // exportação do MetaTrader traz data e hora em colunas separadas
      const temHora = /^\d{1,2}:\d{2}/.test(p[1] || '');
      const base = temHora ? 2 : 1;
      const [o, h, l, c] = p.slice(base, base + 4).map(x => Number(x.replace(',', '.')));
      if ([o, h, l, c].every(x => x > 0) && h >= Math.max(o, c) && l <= Math.min(o, c))
        out.push({ d: deHistData(p[0]) || (temHora ? p[0] + ' ' + p[1] : p[0]), o, h, l, c });
    }
    const chave = d => d.replace(/^(\d{2})[\/.](\d{2})[\/.](\d{4})/, '$3-$2-$1').replace(/\./g, '-');
    return out.sort((x, y) => chave(x.d).localeCompare(chave(y.d)));
  }

  // Junta candles de 1 hora em candles maiores (4 = 4 horas, 24 = diário).
  function agrupar(c, horas) {
    const grupos = new Map();
    for (const k of c) {
      const m = k.d.match(/^(\d{4}[-.]\d{2}[-.]\d{2}|\d{2}[\/.]\d{2}[\/.]\d{4})[ T]+(\d{1,2}):/);
      if (!m) return null;
      const bloco = Math.floor(+m[2] / horas) * horas;
      const chave = horas >= 24 ? m[1] : m[1] + ' ' + String(bloco).padStart(2, '0') + ':00';
      const g = grupos.get(chave);
      if (!g) grupos.set(chave, { ...k, d: chave });
      else { g.h = Math.max(g.h, k.h); g.l = Math.min(g.l, k.l); g.c = k.c; }
    }
    return [...grupos.values()];
  }

  // Dados INVENTADOS, só para a tela não abrir vazia.
  function exemplo(n = 3000, semente = 7) {
    let s = semente;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    let p = 1.08, tend = 0;
    return Array.from({ length: n }, (_, i) => {
      if (i % 40 === 0) tend = (rnd() - 0.5) * 0.0004;
      const o = p, c = o + tend + (rnd() - 0.5) * 0.002;
      p = c;
      return { d: new Date(Date.UTC(2026, 0, 1, i)).toISOString().slice(0, 16).replace('T', ' '), o, c,
               h: Math.max(o, c) + rnd() * 0.0008, l: Math.min(o, c) - rnd() * 0.0008 };
    });
  }

  const api = { media, atr, tamanhoPosicao, backtest, lerCSV, exemplo, agrupar };
  if (typeof module !== 'undefined') module.exports = api; else raiz.Motor = api;
})(typeof window !== 'undefined' ? window : globalThis);
