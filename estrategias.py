"""As três regras para o robô. Mesma lógica de app/estrategias.js (a tela)."""

REGRAS = ("Preço cruza a média de 50", "Média de 50 a favor da 200 diária", "Rompe máxima/mínima de ontem")


def media(v, n):
    soma, out = 0.0, []
    for i, x in enumerate(v):
        soma += x
        if i >= n:
            soma -= v[i - n]
        out.append(soma / n if i >= n - 1 else None)
    return out


def atr(c, n):
    tr = [k["h"] - k["l"] if i == 0 else
          max(k["h"] - k["l"], abs(k["h"] - c[i - 1]["c"]), abs(k["l"] - c[i - 1]["c"]))
          for i, k in enumerate(c)]
    return media(tr, n)


def agrupar(c, horas):
    grupos = {}
    for k in c:
        data, hora = k["d"][:10], int(k["d"][11:13])
        chave = data if horas >= 24 else f"{data} {hora // horas * horas:02d}:00"
        g = grupos.get(chave)
        if g is None:
            grupos[chave] = {**k, "d": chave}
        else:
            g["h"], g["l"], g["c"] = max(g["h"], k["h"]), min(g["l"], k["l"]), k["c"]
    return list(grupos.values())


def fechados(horas, h):
    """Só candles que já terminaram."""
    c = agrupar(horas, h)
    if h > 1 and int(horas[-1]["d"][11:13]) % h != h - 1:
        c.pop()
    return c


def contexto(horas, c):
    """Para cada candle: máxima/mínima do dia ANTERIOR e o lado permitido pela média 200 diária."""
    dias = agrupar(horas, 24)
    m200 = media([k["c"] for k in dias], 200)
    pos = {k["d"]: i for i, k in enumerate(dias)}
    out = []
    for k in c:
        i = pos[k["d"][:10]] - 1
        if i < 0:
            out.append(None)
            continue
        a = dias[i]
        lado = 0 if m200[i] is None else (1 if a["c"] > m200[i] else -1)
        out.append({"max": a["h"], "min": a["l"], "lado": lado})
    return out


def media50(c):
    f = [k["c"] for k in c]
    m = media(f, 50)
    out = [0] * len(f)
    for i in range(50, len(f)):
        if f[i - 1] <= m[i - 1] and f[i] > m[i]:
            out[i] = 1
        elif f[i - 1] >= m[i - 1] and f[i] < m[i]:
            out[i] = -1
    return out


def rompimento(c, ctx):
    out = [0] * len(c)
    for i in range(1, len(c)):
        x, k, ant = ctx[i], c[i], c[i - 1]["c"]
        if not x:
            continue
        s = 1 if k["c"] > x["max"] and ant <= x["max"] else -1 if k["c"] < x["min"] and ant >= x["min"] else 0
        out[i] = s if s == x["lado"] else 0
    return out


def sinais_atuais(horas, cfg):
    """Sinais do último candle FECHADO de cada regra em cada tempo."""
    out = []
    for h, tempo in ((1, "1h"), (4, "4h"), (24, "diário")):
        c = fechados(horas, h)
        if len(c) < 50:
            continue
        ctx = contexto(horas, c)
        a = atr(c, int(cfg["periodoATR"]))[-1]
        cruzou = media50(c)
        filtrado = cruzou[-1] if ctx[-1] and cruzou[-1] == ctx[-1]["lado"] else 0
        for regra, lado in zip(REGRAS, (cruzou[-1], filtrado, rompimento(c, ctx)[-1])):
            if not lado or not a:
                continue
            entrada, risco = c[-1]["c"], a * cfg["stopEmATR"]
            out.append({"regra": regra, "tempo": tempo, "lado": lado, "quando": c[-1]["d"], "entrada": entrada,
                        "stop": entrada - lado * risco, "alvo": entrada + lado * risco * cfg["alvoEmR"]})
    return out
