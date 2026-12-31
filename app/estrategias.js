// As três regras em estudo. Cada uma devolve um sinal por candle: 1 compra, -1 venda, 0 nada.
// O sinal usa só o que já fechou.
(function (raiz) {
  const M = typeof module !== 'undefined' ? require('./motor.js') : raiz.Motor;
  const dia = d => d.slice(0, 10);
  const cruza = (f, i, nivel, antes) => f[i - 1] <= antes && f[i] > nivel ? 1
    : f[i - 1] >= antes && f[i] < nivel ? -1 : 0;

  // Para cada candle: o dia ANTERIOR (máxima, mínima) e a direção permitida pela média 200 diária.
  function contexto(c) {
    // candles diários já vêm sem hora
    const dias = c[0].d.length === 10 ? c : M.agrupar(c, 24);
    if (!dias) return null;
    const m200 = M.media(dias.map(k => k.c), 200);
    const pos = new Map(dias.map((k, i) => [dia(k.d), i]));
    return c.map(k => {
      const i = pos.get(dia(k.d)) - 1;
      if (i < 0) return null;
      const a = dias[i];
      return { max: a.h, min: a.l, lado: m200[i] === null ? 0 : a.c > m200[i] ? 1 : -1 };
    });
  }

  function media50(c) {
    const f = c.map(k => k.c), m = M.media(f, 50);
    return f.map((_, i) => i < 50 ? 0 : cruza(f, i, m[i], m[i - 1]));
  }

  const soAFavor = (sinais, ctx) => sinais.map((s, i) => ctx[i] && s === ctx[i].lado ? s : 0);

  function rompimento(c, ctx) {
    return c.map((k, i) => {
      const x = ctx[i];
      if (!x || i === 0) return 0;
      const ant = c[i - 1].c;
      // só o primeiro fechamento além do nível de ontem
      const s = k.c > x.max && ant <= x.max ? 1 : k.c < x.min && ant >= x.min ? -1 : 0;
      return s === x.lado ? s : 0;
    });
  }

  const LISTA = [
    { id: 'media50', nome: 'Preço cruza a média de 50', sinais: c => media50(c), filtro: false },
    { id: 'media50f', nome: 'Média de 50 a favor da 200 diária', sinais: (c, x) => soAFavor(media50(c), x), filtro: true },
    { id: 'rompimento', nome: 'Rompe máxima/mínima de ontem', sinais: rompimento, filtro: true }
  ];

  // Só candles que já terminaram: um 4h ou diário pela metade daria sinal que ainda pode sumir.
  function fechados(horas, h) {
    const c = M.agrupar(horas, h);
    if (c && h > 1 && +horas[horas.length - 1].d.slice(11, 13) % h !== h - 1) c.pop();
    return c;
  }

  // Último sinal de cada regra em cada tempo.
  function sinaisAtuais(horas, cfg) {
    const out = [];
    for (const [h, tempo] of [[1, '1h'], [4, '4h'], [24, 'diário']]) {
      const c = fechados(horas, h);
      if (!c || c.length < 50) continue;
      const ctx = contexto(c), atr = M.atr(c, cfg.periodoATR);
      for (const e of LISTA) {
        const s = e.sinais(c, ctx);
        let i = s.length - 1;
        while (i >= 0 && !s[i]) i--;
        if (i < 0 || !(atr[i] > 0)) continue;
        const entrada = c[i].c, risco = atr[i] * cfg.stopEmATR;
        out.push({ regra: e.nome, tempo, lado: s[i], quando: c[i].d, atras: c.length - 1 - i,
                   entrada, stop: entrada - s[i] * risco, alvo: entrada + s[i] * risco * cfg.alvoEmR });
      }
    }
    return out;
  }

  // Onde a regra entra bem melhor que sorteio? Mesmo nº de sinais, mesma saída, mesmo custo.
  function contraAcaso(c, cfg, sinais, validos, lados, meu, sorteios = 500, semente = 11) {
    let s = semente;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    const n = validos.filter(i => sinais[i]).length;
    const mediaR = t => t.length ? t.reduce((a, x) => a + x.R, 0) / t.length : 0;
    let piores = 0;
    for (let k = 0; k < sorteios; k++) {
      const falso = new Array(c.length).fill(0);
      for (let q = 0; q < n; q++) {
        const i = validos[Math.floor(rnd() * validos.length)];
        falso[i] = lados(i) || (rnd() < 0.5 ? 1 : -1);
      }
      if (mediaR(M.backtest(c, cfg, falso).trades) < mediaR(meu)) piores++;
    }
    return piores / sorteios * 100;
  }

  // parte: 'estudo' = primeiros 70% | 'prova' = últimos 30%
  function avaliar(c, cfg, estrategia, parte, sorteios) {
    const ctx = contexto(c);
    const corte = Math.floor(c.length * 0.7);
    const [de, ate] = parte === 'prova' ? [corte, c.length] : [0, corte];
    const sinais = estrategia.sinais(c, ctx).map((s, i) => i >= de && i < ate ? s : 0);
    // o último candle do trecho não vaza operação para o trecho seguinte
    const trecho = c.slice(0, ate), r = M.backtest(trecho, cfg, sinais);
    const validos = [];
    for (let i = Math.max(de, 50); i < ate - 1; i++)
      if (!estrategia.filtro || (ctx[i] && ctx[i].lado)) validos.push(i);
    const lados = i => estrategia.filtro ? ctx[i].lado : 0;
    const acaso = r.trades.length ? contraAcaso(trecho, cfg, sinais, validos, lados, r.trades, sorteios) : 0;
    const resultado = (r.saldo / cfg.capital - 1) * 100;
    const aprovada = r.trades.length >= 100 && r.fatorLucro > 1.3 && r.quedaMax < 10 && acaso >= 95;
    return { operacoes: r.trades.length, fatorLucro: r.fatorLucro, resultado,
             quedaMax: r.quedaMax, acaso, aprovada };
  }

  const api = { LISTA, contexto, avaliar, fechados, sinaisAtuais };
  if (typeof module !== 'undefined') module.exports = api; else raiz.Estrategias = api;
})(typeof window !== 'undefined' ? window : globalThis);
