"""Robô em modo confirmação: serve o painel em 127.0.0.1 e envia ordens SÓ em conta DEMO,
uma por vez, depois que a pessoa confirma na tela. As travas ficam aqui, não no navegador."""
import json
import math
import re
import secrets
import sys
import threading
import time
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from acesso import PAGINA_PAR, PAGINA_SENHA, PORTA_CELULAR, Acesso, qr_svg

from estrategias import REGRAS, agrupar, media, sinais_atuais

RAIZ = Path(__file__).parent
PORTA = 8765
PAR = "EURUSD"            # o teste automático opera só este
PARES = (PAR, "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD")  # tela, mercado e treino
MAGICO = 505050           # marca as ordens do robô
PIP = 0.0001
# Modo treino: opera muito só para exercitar o robô. Marca própria, fora do placar e das travas do teste.
TREINO = 505051
TREINO_LOTE, TREINO_PIPS, TREINO_MINUTOS, TREINO_POR_DIA = 0.01, 5, 15, 200
TREINO_ABERTAS = 5       # ao mesmo tempo, uma por par
TREINO_POR_MOEDA = 3     # no máximo 3 apostas no mesmo sentido numa moeda
TREINO_SPREAD = 3.0      # pips
RISCO_MAXIMO = 0.5        # % da banca por operação
LIMITES = {"dia": 1.5, "semana": 3.0, "total": 10.0}   # % da banca
SPREAD_MAXIMO = 2.0       # pips
# travas ajustáveis na tela: (padrão, mínimo, máximo)
TRAVAS = {"maxOperacoes": (3, 1, 10), "riscoTotal": (1.5, 0.5, 3.0)}
TEMPOS = {"1h": 1, "4h": 4, "diário": 24}
FILTROS_TEMPO = {"1h e 4h": ("1h", "4h"), "todos": tuple(TEMPOS), **{t: (t,) for t in TEMPOS}}
INTERVALO = 30            # segundos entre conferências do modo automático


class Recusa(Exception):
    pass


def quando_utc(segundos):
    return datetime.fromtimestamp(int(segundos), timezone.utc)


def atalho_algo_trading(pasta_mt5):
    """Aperta Ctrl+E na janela do MetaTrader (a biblioteca não tem comando para o Algo Trading).
    Só envia as teclas se a janela do MetaTrader estiver mesmo na frente."""
    import ctypes
    import os
    import time
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    alvo = os.path.normcase(os.path.join(pasta_mt5, "terminal64.exe"))
    janelas = []

    def ver(h, _):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        processo = k.OpenProcess(0x1000, False, pid.value)
        if processo and u.IsWindowVisible(h):
            nome, n = ctypes.create_unicode_buffer(600), wintypes.DWORD(600)
            classe = ctypes.create_unicode_buffer(100)
            u.GetClassNameW(h, classe, 100)
            if (k.QueryFullProcessImageNameW(processo, 0, nome, ctypes.byref(n))
                    and os.path.normcase(nome.value) == alvo and classe.value.startswith("MetaQuotes::")):
                janelas.append(h)
        if processo:
            k.CloseHandle(processo)
        return True

    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(ver), 0)
    if not janelas:
        return
    h = janelas[0]
    tecla = lambda vk, solta=False: u.keybd_event(vk, 0, 2 if solta else 0, 0)
    u.ShowWindow(h, 9)
    tecla(0x12); tecla(0x12, True)  # Alt: o Windows só deixa trocar de janela depois de uma tecla
    u.SetForegroundWindow(h)
    time.sleep(0.4)
    if u.GetForegroundWindow() != h:
        return
    tecla(0x11); tecla(0x45); tecla(0x45, True); tecla(0x11, True)
    time.sleep(1.0)


def status_aberta(lado, preco, atual, stop):
    """Cor e texto conforme o quanto do caminho até o stop (ou a favor) a operação já andou."""
    if not stop:
        return "vermelho", "Sem stop"
    andou = lado * (atual - preco) / (abs(preco - stop) or PIP)
    if lado * (stop - preco) >= 0:
        return "verde", "Stop já protege a entrada"
    if andou <= -0.75:
        return "vermelho", "Perto do stop"
    if andou <= -0.4:
        return "laranja", "Atenção"
    if andou < 0.2:
        return "amarelo", "Perto da entrada"
    return "verde", "A favor"


def exposicao(posicoes):
    """Quantas apostas líquidas em cada moeda: comprar EURUSD é +EUR e -USD."""
    total = {}
    for par, lado in posicoes:
        total[par[:3]] = total.get(par[:3], 0) + lado
        total[par[3:]] = total.get(par[3:], 0) - lado
    return total


class Robo:
    def __init__(self, mt5, raiz=RAIZ, atalho=atalho_algo_trading):
        self.atalho = atalho
        self.conferencia = {"quando": "", "texto": "Automático desligado."}
        self.ultimo_tick = None
        self.mt5 = mt5
        self.raiz = Path(raiz)
        self.arquivo = self.raiz / "dados" / "robo.json"
        try:
            self.estado = json.loads(self.arquivo.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self.estado = {"ligado": True, "enviados": [], "registro": []}
        # fica gravado: se o computador reiniciar, o teste continua ao abrir o robô de novo
        self.auto = self.estado.get("auto", {"ligado": False, "regra": "todas", "tempo": "1h e 4h"})

    def salvar(self):
        self.arquivo.parent.mkdir(exist_ok=True)
        self.arquivo.write_text(json.dumps(self.estado, ensure_ascii=False, indent=1), encoding="utf-8")

    def anotar(self, texto):
        self.estado["registro"] = (self.estado["registro"] + [f"{datetime.now():%d/%m %H:%M} {texto}"])[-200:]
        self.salvar()

    def config(self):
        texto = (self.raiz / "config.js").read_text(encoding="utf-8")
        valores = {k: float(v) for k, v in re.findall(r"^\s*(\w+):\s*([\d.]+)", texto, re.M)}
        valores["riscoPorTrade"] = min(valores["riscoPorTrade"], RISCO_MAXIMO)
        return valores

    def conta_demo(self):
        conta = self.mt5.account_info()
        if conta is None:
            raise Recusa("MetaTrader desconectado. Abra o programa e entre na conta demo.")
        if conta.trade_mode != self.mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise Recusa("BLOQUEADO: esta não é uma conta demo.")
        return conta

    def candles(self, par=PAR, quantos=12000):
        if par not in PARES:
            raise Recusa("Par desconhecido.")
        velas = self.mt5.copy_rates_from_pos(par, self.mt5.TIMEFRAME_H1, 1, quantos)
        if velas is None or not len(velas):
            raise Recusa("Sem preços do MetaTrader.")
        return [{"d": quando_utc(v["time"]).strftime("%Y-%m-%d %H:%M"), "o": float(v["open"]),
                 "h": float(v["high"]), "l": float(v["low"]), "c": float(v["close"])} for v in velas]

    def ultimo_fechado(self, candles, horas):
        chaves = []
        for k in candles[-200:]:
            data, hora = k["d"][:10], int(k["d"][11:13])
            chave = data if horas == 24 else f"{data} {hora // horas * horas:02d}:00"
            if not chaves or chaves[-1] != chave:
                chaves.append(chave)
        if horas > 1 and int(candles[-1]["d"][11:13]) % horas != horas - 1:
            chaves.pop()
        return chaves[-1]

    def posicoes(self, marca=MAGICO):
        return [p for p in (self.mt5.positions_get(symbol=PAR) or []) if p.magic == marca]

    def travas(self):
        salvas = self.estado.get("travas", {})
        return {nome: salvas.get(nome, padrao) for nome, (padrao, _, _) in TRAVAS.items()}

    def ajustar_travas(self, pedido):
        novas = {}
        for nome, (_, minimo, maximo) in TRAVAS.items():
            valor = pedido.get(nome)
            if not isinstance(valor, (int, float)) or not minimo <= valor <= maximo:
                raise Recusa(f"{nome}: use um número de {minimo} a {maximo}.")
            novas[nome] = int(valor) if nome == "maxOperacoes" else float(valor)
        self.estado["travas"] = novas
        self.mudanca(f"Travas: até {novas['maxOperacoes']} operações, risco somado {novas['riscoTotal']}%")
        return {}

    def risco_aberto(self):
        """Quanto se perde se todas as operações do robô baterem no stop (a partir da entrada)."""
        total = 0.0
        for p in self.posicoes():
            if not p.sl:
                raise Recusa("Há uma operação do robô sem stop. Coloque o stop ou feche antes.")
            no_stop = self.mt5.order_calc_profit(p.type, PAR, p.volume, p.price_open, p.sl)
            if no_stop is None:
                raise Recusa("Não consegui calcular o risco aberto.")
            total += max(0.0, -no_stop)
        return total

    def resultados(self):
        """Perda no dia, na semana e desde o pico, somando só as operações do robô (em dinheiro)."""
        tick = self.mt5.symbol_info_tick(PAR)
        agora = quando_utc(tick.time)
        negocios = self.mt5.history_deals_get(datetime(2020, 1, 1), agora + timedelta(days=2)) or []
        minhas = {d.position_id for d in negocios if d.magic == MAGICO}
        meus = sorted((d for d in negocios if d.position_id in minhas), key=lambda d: d.time)
        aberto = sum(p.profit + p.swap for p in self.posicoes())
        dia = agora.date()
        semana = dia - timedelta(days=dia.weekday())
        soma = pico = no_dia = na_semana = 0.0
        for d in meus:
            valor = d.profit + d.swap + d.commission
            soma += valor
            pico = max(pico, soma)
            if quando_utc(d.time).date() >= semana:
                na_semana += valor
            if quando_utc(d.time).date() == dia:
                no_dia += valor
        return {"fechado": soma, "aberto": aberto,
                "perda": {"dia": max(0, -(no_dia + aberto)), "semana": max(0, -(na_semana + aberto)),
                          "total": max(0, pico - (soma + aberto))}}

    def montar(self, pedido):
        """Confere todas as travas e devolve a ordem pronta. Qualquer problema vira Recusa."""
        mt5 = self.mt5
        if not self.estado["ligado"]:
            raise Recusa("Robô desligado.")
        conta = self.conta_demo()
        terminal = mt5.terminal_info()
        if not terminal.connected:
            raise Recusa("MetaTrader sem conexão.")
        regra, tempo, quando = pedido.get("regra"), pedido.get("tempo"), pedido.get("quando")
        lado = pedido.get("lado")
        if regra not in REGRAS or tempo not in TEMPOS or lado not in (1, -1):
            raise Recusa("Pedido inválido.")
        if quando != self.ultimo_fechado(self.candles(), TEMPOS[tempo]):
            raise Recusa("Sinal velho: já fechou outro candle.")
        chave = f"{regra}|{tempo}|{quando}"
        if chave in self.estado["enviados"]:
            raise Recusa("Este sinal já foi enviado.")
        travas, minhas = self.travas(), self.posicoes()
        if len(minhas) >= travas["maxOperacoes"]:
            raise Recusa(f"Máximo de {travas['maxOperacoes']} operações abertas.")
        origem = self.estado.get("abertas", {})
        if any(origem.get(str(p.ticket)) == f"{regra}|{tempo}" for p in minhas):
            raise Recusa("Essa regra e tempo já têm uma operação aberta.")
        contrario = mt5.ORDER_TYPE_SELL if lado > 0 else mt5.ORDER_TYPE_BUY
        if any(p.type == contrario and p.magic != TREINO for p in (mt5.positions_get(symbol=PAR) or [])):
            raise Recusa("Há uma operação aberta no sentido contrário.")
        cfg = self.config()
        banca, risco_pct = cfg["capital"], cfg["riscoPorTrade"]
        perdas = self.resultados()["perda"]
        for nome, limite in LIMITES.items():
            if perdas[nome] >= banca * limite / 100:
                raise Recusa(f"Limite de perda ({nome}: {limite}%) atingido.")

        info, tick = mt5.symbol_info(PAR), mt5.symbol_info_tick(PAR)
        preco = tick.ask if lado > 0 else tick.bid
        spread = (tick.ask - tick.bid) / PIP
        if spread > SPREAD_MAXIMO:
            raise Recusa(f"Spread alto agora ({spread:.1f} pips).")
        stop, alvo, ref = float(pedido["stop"]), float(pedido["alvo"]), float(pedido["entrada"])
        if not all(map(math.isfinite, (stop, alvo, ref))):
            raise Recusa("Pedido inválido.")
        if not (lado * (preco - stop) > 0 and lado * (alvo - preco) > 0 and lado * (ref - stop) > 0):
            raise Recusa("O preço já passou do stop ou do alvo.")
        if not 5 * PIP <= abs(preco - stop) <= 500 * PIP:
            raise Recusa("Distância do stop fora do aceitável.")
        if abs(preco - ref) > 0.25 * abs(ref - stop):
            raise Recusa("O preço se afastou demais do sinal.")

        tipo = mt5.ORDER_TYPE_BUY if lado > 0 else mt5.ORDER_TYPE_SELL
        perda_lote = mt5.order_calc_profit(tipo, PAR, 1.0, preco, stop)
        ganho_lote = mt5.order_calc_profit(tipo, PAR, 1.0, preco, alvo)
        if not perda_lote or perda_lote >= 0:
            raise Recusa("Não consegui calcular o risco.")
        risco = min(banca, conta.equity) * risco_pct / 100
        # sempre arredonda para BAIXO: nunca arriscar mais que o definido
        passos = math.floor(risco / -perda_lote / info.volume_step + 1e-9)
        lote = round(passos * info.volume_step, 2)
        if lote < info.volume_min:
            raise Recusa(f"Com essa banca o lote mínimo arriscaria mais que {risco_pct}%. Não envio.")
        lote = min(lote, info.volume_max)
        somado = self.risco_aberto() - perda_lote * lote
        if somado > banca * travas["riscoTotal"] / 100 + 0.005:
            raise Recusa(f"O risco somado passaria de {travas['riscoTotal']}% da banca.")
        enchimento = (mt5.ORDER_FILLING_FOK if info.filling_mode & 1 else
                      mt5.ORDER_FILLING_IOC if info.filling_mode & 2 else mt5.ORDER_FILLING_RETURN)
        ordem = {"action": mt5.TRADE_ACTION_DEAL, "symbol": PAR, "volume": lote, "type": tipo,
                 "price": preco, "sl": round(stop, info.digits), "tp": round(alvo, info.digits),
                 "deviation": 10, "magic": MAGICO, "comment": "candle-lab",
                 "type_time": mt5.ORDER_TIME_GTC, "type_filling": enchimento}
        resumo = {"preco": preco, "stop": ordem["sl"], "alvo": ordem["tp"], "lote": lote,
                  "perda": round(-perda_lote * lote, 2), "ganho": round(ganho_lote * lote, 2)}
        return chave, ordem, resumo

    def algo(self, ligar):
        self.conta_demo()
        if bool(self.mt5.terminal_info().trade_allowed) != ligar:
            self.atalho(self.mt5.terminal_info().path)
            if bool(self.mt5.terminal_info().trade_allowed) != ligar:
                raise Recusa("Não consegui pelo painel. No MetaTrader, clique em 'Algo Trading' (Ctrl+E).")
            self.anotar("Algo Trading LIGADO" if ligar else "Algo Trading desligado")
        return {}

    def automatico(self, pedido):
        regra, tempo, ligado = pedido.get("regra"), pedido.get("tempo"), bool(pedido.get("ligado"))
        if regra not in (*REGRAS, "todas") or tempo not in FILTROS_TEMPO:
            raise Recusa("Pedido inválido.")
        if ligado:
            self.conta_demo()
            if not self.estado["ligado"]:
                raise Recusa("Ligue o robô antes.")
        self.auto = self.estado["auto"] = {"ligado": ligado, "regra": regra, "tempo": tempo}
        if ligado:
            self.comecar_teste()
        self.conferencia = {"quando": "", "texto": "Aguardando a primeira conferência." if ligado else "Automático desligado."}
        self.anotar(f"Automático {'LIGADO' if ligado else 'desligado'}: {regra}, {tempo}")
        return {}

    def conferir(self):
        """Modo automático: roda sozinho, sem precisar da página aberta."""
        if not self.auto["ligado"]:
            return
        agora = f"{datetime.now():%d/%m %H:%M:%S}"

        def dizer(texto):
            self.conferencia = {"quando": agora, "texto": texto}

        self.conta_demo()
        if not self.mt5.terminal_info().trade_allowed:
            return dizer("Parado: o Algo Trading está desligado no MetaTrader.")
        tick = self.mt5.symbol_info_tick(PAR)
        anterior, self.ultimo_tick = self.ultimo_tick, (tick.time, tick.bid, tick.ask)
        if anterior is None or anterior == self.ultimo_tick:
            return dizer("Esperando o preço se mexer (mercado fechado ou robô recém-aberto).")
        cfg = self.config()
        sinais = [s for s in sinais_atuais(self.candles(), cfg)
                  if self.auto["regra"] in ("todas", s["regra"]) and s["tempo"] in FILTROS_TEMPO[self.auto["tempo"]]]
        motivos = []
        for s in sinais:
            try:
                self.confirmar({**s, "auto": True})
            except Recusa as e:
                motivos.append(f"{s['tempo']} {s['regra']}: {e}")
        dizer(" | ".join(motivos) if motivos else "Ordem enviada." if sinais else "Sem sinal novo.")

    def ligar_treino(self, ligado):
        if ligado:
            self.conta_demo()
            if not self.estado["ligado"]:
                raise Recusa("Ligue o robô antes.")
        antes = self.estado.get("treino", {})
        self.estado["treino"] = {**antes, "ligado": ligado, "texto": "Aguardando o próximo candle." if ligado else "Desligado."}
        self.anotar(f"Modo treino {'LIGADO' if ligado else 'desligado'}")
        return {}

    def treino_abertas(self):
        return [p for p in (self.mt5.positions_get() or []) if p.magic == TREINO]

    def treinar(self):
        """Segue o último candle de 1 min de cada par: stop e alvo curtos, só para exercitar o robô."""
        t = self.estado.get("treino")
        if not t or not t.get("ligado") or not self.estado["ligado"]:
            return
        mt5 = self.mt5
        self.conta_demo()
        if not mt5.terminal_info().trade_allowed:
            t["texto"] = "Parado: Algo Trading desligado."
            return
        abertas, avisos = [], []
        for p in self.treino_abertas():
            par = getattr(p, "symbol", PAR)
            abertas.append((par, 1 if p.type == mt5.ORDER_TYPE_BUY else -1))
            if mt5.symbol_info_tick(par).time - p.time >= TREINO_MINUTOS * 60:
                try:
                    self.fechar(p.ticket, "no tempo (treino)")
                    abertas.pop()
                except Recusa:
                    avisos.append(f"{par} parado: fecho quando voltar")
        candles = t.setdefault("candles", {})
        enviadas = 0
        for par in PARES:
            if len(abertas) >= TREINO_ABERTAS:
                avisos.append(f"{TREINO_ABERTAS} abertas (o máximo)")
                break
            tick, info = mt5.symbol_info_tick(par), mt5.symbol_info(par)
            vela = mt5.copy_rates_from_pos(par, mt5.TIMEFRAME_M1, 1, 1)
            if tick is None or info is None or vela is None or not len(vela) or any(a == par for a, _ in abertas):
                continue
            v, quando = vela[0], int(vela[0]["time"])
            lado = 1 if v["close"] > v["open"] else -1 if v["close"] < v["open"] else 0
            # candle já usado, velho (mercado parado) ou sem direção: espera
            if quando == candles.get(par) or tick.time - quando > 3 * 60 or not lado:
                continue
            dia = quando_utc(tick.time).strftime("%Y-%m-%d")
            if t.get("dia") != dia:
                t["dia"], t["hoje"] = dia, 0
            if t["hoje"] >= TREINO_POR_DIA:
                avisos.append(f"limite de {TREINO_POR_DIA} por dia")
                break
            pip = 0.01 if par.endswith("JPY") else PIP
            if (tick.ask - tick.bid) / pip > TREINO_SPREAD:
                continue
            if any(abs(exposicao(abertas + [(par, lado)]).get(m, 0)) > TREINO_POR_MOEDA for m in (par[:3], par[3:])):
                continue
            preco = tick.ask if lado > 0 else tick.bid
            distancia = TREINO_PIPS * pip
            candles[par] = quando
            self.salvar()
            r = mt5.order_send({
                "action": mt5.TRADE_ACTION_DEAL, "symbol": par, "volume": TREINO_LOTE,
                "type": mt5.ORDER_TYPE_BUY if lado > 0 else mt5.ORDER_TYPE_SELL, "price": preco,
                "sl": round(preco - lado * distancia, info.digits), "tp": round(preco + lado * distancia, info.digits),
                "deviation": 10, "magic": TREINO, "comment": "treino", "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_FOK if info.filling_mode & 1 else
                mt5.ORDER_FILLING_IOC if info.filling_mode & 2 else mt5.ORDER_FILLING_RETURN})
            if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
                avisos.append(f"{par} recusado: {mt5.last_error() if r is None else r.comment}")
                continue
            abertas.append((par, lado))
            enviadas += 1
            t["hoje"] += 1
            # o spread é o custo de entrar: o que se perderia fechando na mesma hora
            custo = mt5.order_calc_profit(mt5.ORDER_TYPE_BUY, par, TREINO_LOTE, tick.ask, tick.bid)
            t["spread"] = t.get("spread", 0) + abs(custo or 0)
            t["medidas"] = t.get("medidas", 0) + 1
            self.anotar(f"TREINO {'compra' if lado > 0 else 'venda'} {par} {TREINO_LOTE} a {r.price}")
        t["texto"] = (" · ".join(avisos) if avisos else f"{enviadas} enviada(s) agora." if enviadas
                      else "Aguardando o próximo candle de 1 min.")

    def placar_treino(self):
        ops = [o for o in self.encerradas(None) if o["treino"]]
        return {**{"ligado": False, "texto": "Desligado."}, **self.estado.get("treino", {}),
                "operacoes": len(ops), "ganhos": sum(o["resultado"] > 0 for o in ops),
                "resultado": sum(o["resultado"] for o in ops),
                "fim": {f: sum(o["fim"] == f for o in ops) for f in ("alvo", "stop", "tempo", "mao")}}

    def comecar_teste(self):
        """Um teste só: o placar conta desde a primeira vez que o automático foi ligado."""
        if "teste" not in self.estado:
            self.estado["teste"] = {"desde": self.mt5.symbol_info_tick(PAR).time, "inicio": f"{datetime.now():%d/%m/%Y}"}
            self.anotar("Teste começou")

    def mudanca(self, texto):
        """Mudanças ficam datadas, sem zerar o placar."""
        if "teste" in self.estado:
            self.estado.setdefault("mudancas", []).append(f"{datetime.now():%d/%m/%Y} {texto}")
        self.anotar(texto)

    def conferir_ajustes(self):
        atual, antes = self.config(), self.estado.get("config")
        if atual != antes:
            self.estado["config"] = atual
            for nome in atual:
                if antes and antes.get(nome) != atual[nome]:
                    self.mudanca(f"config.js: {nome} de {antes.get(nome)} para {atual[nome]}")
            self.salvar()

    def resumo(self):
        """Números do teste, só com as operações do robô já encerradas."""
        desde = self.estado.get("teste", {}).get("desde")
        ops = [] if desde is None else sorted(
            (o for o in self.encerradas(None) if o["robo"] and o["quando"] >= desde), key=lambda o: o["quando"])
        ganho = sum(o["resultado"] for o in ops if o["resultado"] > 0)
        perda = -sum(o["resultado"] for o in ops if o["resultado"] < 0)
        soma = pico = queda = 0.0
        dias = {}
        for o in ops:
            soma += o["resultado"]
            pico = max(pico, soma)
            queda = max(queda, pico - soma)
            d = dias.setdefault(quando_utc(o["quando"]).strftime("%d/%m"), [0, 0.0])
            d[0] += 1
            d[1] += o["resultado"]
        return {"operacoes": len(ops), "acertos": 100 * sum(o["resultado"] > 0 for o in ops) / len(ops) if ops else 0,
                "resultado": soma, "queda": 100 * queda / self.config()["capital"],
                "fator": ganho / perda if perda else None,
                "dias": [{"dia": d, "operacoes": n, "resultado": v} for d, (n, v) in list(dias.items())[::-1][:14]]}

    def confirmar(self, pedido):
        if pedido.get("auto") and not (self.auto["ligado"] and self.auto["regra"] in ("todas", pedido.get("regra"))
                                       and pedido.get("tempo") in FILTROS_TEMPO[self.auto["tempo"]]):
            raise Recusa("Automático desligado para esta regra.")
        chave, ordem, resumo = self.montar(pedido)
        if not self.mt5.terminal_info().trade_allowed:
            raise Recusa("Ligue o botão 'Algo Trading' no MetaTrader.")
        self.conta_demo()  # confere de novo no último instante
        # marca antes de enviar: se algo falhar no meio, não repete
        self.estado["enviados"] = (self.estado["enviados"] + [chave])[-500:]
        self.salvar()
        r = self.mt5.order_send(ordem)
        if r is None or r.retcode != self.mt5.TRADE_RETCODE_DONE:
            motivo = self.mt5.last_error() if r is None else f"{r.retcode} {r.comment}"
            self.anotar(f"RECUSADA pela corretora: {chave} ({motivo})")
            raise Recusa(f"A ordem não foi aceita: {motivo}")
        self.estado.setdefault("abertas", {})[str(r.order)] = f"{pedido['regra']}|{pedido['tempo']}"
        self.anotar(f"ENVIADA{' (automático)' if pedido.get('auto') else ''} {'compra' if pedido['lado'] > 0 else 'venda'} {resumo['lote']} a {r.price}: {chave}")
        return resumo

    def fechar(self, ticket, motivo="a pedido"):
        self.conta_demo()
        mt5 = self.mt5
        for p in self.posicoes() + self.treino_abertas():
            if p.ticket != ticket:
                continue
            compra = p.type == mt5.ORDER_TYPE_BUY
            par = getattr(p, "symbol", PAR)
            tick, info = mt5.symbol_info_tick(par), mt5.symbol_info(par)
            r = mt5.order_send({
                "action": mt5.TRADE_ACTION_DEAL, "symbol": par, "volume": p.volume, "position": p.ticket,
                "type": mt5.ORDER_TYPE_SELL if compra else mt5.ORDER_TYPE_BUY,
                "price": tick.bid if compra else tick.ask, "deviation": 20, "magic": p.magic,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_FOK if info.filling_mode & 1 else
                mt5.ORDER_FILLING_IOC if info.filling_mode & 2 else mt5.ORDER_FILLING_RETURN})
            if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
                raise Recusa("Não consegui fechar. Feche pelo MetaTrader.")
            self.anotar(f"FECHADA {motivo}: posição {ticket}")
            return
        raise Recusa("Posição não encontrada.")

    def abertas(self):
        out = []
        for p in self.mt5.positions_get() or []:  # todas, inclusive as feitas à mão
            lado = 1 if p.type == self.mt5.ORDER_TYPE_BUY else -1
            cor, texto = status_aberta(lado, p.price_open, p.price_current, p.sl)
            def no_nivel(preco, p=p):
                v = self.mt5.order_calc_profit(p.type, p.symbol, p.volume, p.price_open, preco) if preco else None
                return v or 0.0
            out.append({"noAlvo": no_nivel(p.tp), "noStop": no_nivel(p.sl), "atual": p.price_current,
                        "ticket": p.ticket, "par": p.symbol, "lado": lado, "lote": p.volume,
                        "preco": p.price_open, "stop": p.sl, "alvo": p.tp, "resultado": p.profit,
                        "robo": p.magic == MAGICO, "treino": p.magic == TREINO, "cor": cor, "status": texto})
        return out

    def como_fechou(self, ds):
        motivo = getattr(ds[-1], "reason", None)
        if motivo == getattr(self.mt5, "DEAL_REASON_SL", 4):
            return "stop"
        if motivo == getattr(self.mt5, "DEAL_REASON_TP", 5):
            return "alvo"
        return "tempo" if ds[-1].time - ds[0].time >= TREINO_MINUTOS * 60 else "mao"

    def encerradas(self, limite=15):
        tick = self.mt5.symbol_info_tick(PAR)
        negocios = self.mt5.history_deals_get(datetime(2020, 1, 1), quando_utc(tick.time) + timedelta(days=2)) or []
        abertas = {p.ticket for p in self.mt5.positions_get() or []}
        grupos = {}
        for d in negocios:
            if d.position_id and d.position_id not in abertas:
                grupos.setdefault(d.position_id, []).append(d)
        out = []
        for ds in grupos.values():
            ds.sort(key=lambda d: d.time)
            valor = sum(d.profit + d.swap + d.commission for d in ds)
            cor, texto = (("verde", "Ganho") if valor > 0 else
                          ("vermelho", "Perda") if valor < 0 else ("amarelo", "Zero a zero"))
            out.append({"id": ds[0].position_id, "par": ds[0].symbol, "lado": 1 if ds[0].type == self.mt5.ORDER_TYPE_BUY else -1,
                        "lote": ds[0].volume, "resultado": valor, "quando": ds[-1].time,
                        "robo": ds[0].magic == MAGICO, "treino": ds[0].magic == TREINO, "fim": self.como_fechou(ds), "cor": cor, "status": texto})
        return sorted(out, key=lambda o: o["quando"], reverse=True)[:limite]

    def mercado(self):
        """Resumo dos pares. Guardado por 30 s para não pesar."""
        if time.monotonic() - getattr(self, "_mercado_em", -99) < 30:
            return self._mercado
        cfg, out = self.config(), []
        for par in PARES:
            try:
                c = self.candles(par, 6000)
                tick = self.mt5.symbol_info_tick(par)
                dias = agrupar(c, 24)
                m200 = media([d["c"] for d in dias], 200)
                # o último dia agrupado é o de hoje: compara com o anterior, já fechado
                ontem, hoje = dias[-2], dias[-1]
                pip = 0.01 if par.endswith("JPY") else PIP
                out.append({"par": par, "preco": tick.bid, "variacao": (tick.bid / ontem["c"] - 1) * 100,
                            "tendencia": 0 if m200[-2] is None else 1 if ontem["c"] > m200[-2] else -1,
                            "spread": (tick.ask - tick.bid) / pip, "amplitude": (hoje["h"] - hoje["l"]) / pip,
                            "parado": int(tick.time - (datetime.fromisoformat(c[-1]["d"]).replace(tzinfo=timezone.utc)
                                                       .timestamp() + 3600)) > 3600,
                            "sinais": [{"regra": s["regra"], "tempo": s["tempo"], "lado": s["lado"]}
                                       for s in sinais_atuais(c, cfg)]})
            except Exception as e:
                out.append({"par": par, "erro": str(e)})
        self._mercado, self._mercado_em = out, time.monotonic()
        return out

    def diario(self):
        """Tudo para as abas Negociações e Diário."""
        notas = self.estado.get("notas", {})
        ops = self.encerradas(None)
        for o in ops:
            o["nota"] = notas.get(str(o["id"]), "")
        return {"abertas": self.abertas(), "encerradas": ops}

    def anotar_operacao(self, ident, texto):
        if not isinstance(ident, int) or not isinstance(texto, str):
            raise Recusa("Pedido inválido.")
        notas = self.estado.setdefault("notas", {})
        notas[str(ident)] = texto.strip()[:300]
        self.salvar()
        return {}

    def painel(self):
        conta = self.conta_demo()
        self.conferir_ajustes()
        cfg = self.config()
        banca, risco = cfg["capital"], cfg["riscoPorTrade"]
        return {"ligado": self.estado["ligado"], "auto": self.auto, "travas": self.travas(),
                "conectado": bool(self.mt5.terminal_info().connected), "conta": conta.login,
                "saldo": conta.equity, "banca": banca, "risco": risco, "limites": LIMITES,
                "algo": bool(self.mt5.terminal_info().trade_allowed),
                "resultados": self.resultados(), "registro": self.estado["registro"][::-1][:30],
                "treino": self.placar_treino(), "posicoes": self.abertas(), "encerradas": self.encerradas(),
                "conferencia": self.conferencia, "teste": self.estado.get("teste"), "resumo": self.resumo(),
                "mudancas": self.estado.get("mudancas", [])[::-1][:20]}


ARQUIVOS = {"/config.js", "/app/estilo.css", "/app/motor.js", "/app/estrategias.js", "/app/tela.js",
            "/app/operar.js", "/app/mais.js", "/dados/precos.js"}
TIPOS = {".js": "text/javascript", ".css": "text/css", ".html": "text/html"}


def manter_acordado(sim):
    """Com o automático ligado, impede o Windows de dormir (a tela ainda pode apagar)."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if sim else 0x80000000)


def servidor(robo, porta=PORTA, acesso=None, celular=False, trava=None, token=None):
    """celular=True é a porta usada pelo Tailscale: tudo ali exige senha."""
    acesso = acesso or Acesso(robo.raiz)
    trava = trava or threading.Lock()  # uma coisa de cada vez no MetaTrader
    token = token or secrets.token_urlsafe(32)
    hosts = {f"127.0.0.1:{porta}", f"localhost:{porta}"}

    class Pedido(BaseHTTPRequestHandler):
        timeout = 10  # conexão parada não pode segurar o robô

        def host_ok(self):
            host = self.headers.get("Host", "")
            return host.endswith(".ts.net") if celular else host in hosts

        def pagina_senha(self, aviso="", codigo=200):
            self.responder(codigo, PAGINA_SENHA.replace("__AVISO__", aviso).encode(), "text/html")

        def abrir_sessao(self, sessao):
            self.send_response(303)
            self.send_header("Set-Cookie", f"sessao={sessao}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=604800")
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *a):
            pass

        def responder(self, codigo, corpo, tipo="application/json"):
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(dados)

        def api(self, acao):
            # outra página aberta no navegador não conhece o código, então não consegue mandar ordem
            if not secrets.compare_digest(self.headers.get("X-Token", ""), token):
                return self.responder(403, {"erro": "Recarregue a página."})
            try:
                with trava:
                    resposta = acao()
                self.responder(200, resposta)
            except Recusa as e:
                self.responder(409, {"erro": str(e)})
            except Exception as e:
                self.responder(500, {"erro": f"Erro no robô: {e}"})

        def painel(self):
            dados = robo.painel()
            dados["acesso"] = {"local": not celular, "senha": acesso.dados() is not None,
                               "endereco": acesso.endereco,
                               "qr_ativo": acesso.par_ativo()}
            return dados

        def do_GET(self):
            if not self.host_ok():
                return self.responder(403, {"erro": "host"})
            caminho = self.path.split("?")[0]
            if celular and caminho == "/parear":
                codigo = parse_qs(self.path.partition("?")[2]).get("c", [""])[0]
                if not re.fullmatch(r"[\w-]{10,60}", codigo):
                    return self.pagina_senha()
                return self.responder(200, PAGINA_PAR.replace("__CODIGO__", codigo).encode(), "text/html")
            if celular and not acesso.valida(self.headers.get("Cookie")):
                if caminho.startswith("/api/"):
                    return self.responder(403, {"erro": "Entre de novo."})
                return self.pagina_senha()
            if caminho == "/api/painel":
                return self.api(self.painel)
            if caminho == "/api/precos":
                par = parse_qs(self.path.partition("?")[2]).get("par", [PAR])[0]
                return self.api(lambda: robo.candles(par))
            if caminho == "/api/mercado":
                return self.api(robo.mercado)
            if caminho == "/api/diario":
                return self.api(robo.diario)
            if caminho == "/dados/precos.js":
                try:
                    dados = {"par": PAR, "atualizado": f"{datetime.now():%d/%m/%Y %H:%M}", "candles": robo.candles()}
                    return self.responder(200, ("window.PRECOS=" + json.dumps(dados) + ";").encode(), "text/javascript")
                except Recusa:
                    pass  # sem MetaTrader: usa o arquivo gravado
            if caminho in ("/", "/ABRIR.html"):
                html = (robo.raiz / "ABRIR.html").read_text(encoding="utf-8")
                html = html.replace("<head>", f'<head><script>window.ROBO_TOKEN="{token}"</script>', 1)
                return self.responder(200, html.encode(), "text/html")
            arquivo = robo.raiz / caminho.lstrip("/")
            if caminho in ARQUIVOS and arquivo.is_file():
                return self.responder(200, arquivo.read_bytes(), TIPOS[arquivo.suffix])
            self.responder(404, {"erro": "não encontrado"})

        def do_POST(self):
            if not self.host_ok():
                return self.responder(403, {"erro": "host"})
            if celular and self.path in ("/entrar", "/parear"):
                tamanho = min(int(self.headers.get("Content-Length", 0)), 500)
                campos = parse_qs(self.rfile.read(tamanho).decode(errors="ignore"))
                if self.path == "/parear":
                    sessao, motivo = acesso.parear(campos.get("c", [""])[0]), "QR code vencido. Gere outro no computador."
                else:
                    sessao, motivo = acesso.entrar(campos.get("senha", [""])[0])
                return self.abrir_sessao(sessao) if sessao else self.pagina_senha(motivo, 401)
            if celular and not acesso.valida(self.headers.get("Cookie")):
                return self.responder(403, {"erro": "Entre de novo."})
            try:
                corpo = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 5000)) or b"{}")
            except ValueError:
                return self.responder(400, {"erro": "pedido inválido"})

            def ligar():
                robo.estado["ligado"] = bool(corpo.get("ligado"))
                if not robo.estado["ligado"]:
                    robo.auto["ligado"] = False
                    robo.estado["auto"] = robo.auto
                    if robo.estado.get("treino"):
                        robo.estado["treino"]["ligado"] = False
                robo.anotar("Robô ligado" if robo.estado["ligado"] else "Robô DESLIGADO")
                return {}

            def senha():
                try:
                    acesso.definir_senha(corpo.get("senha"))
                except ValueError as e:
                    raise Recusa(str(e))
                robo.anotar("Senha do celular alterada")
                aviso = acesso.ligar_tailscale()
                if aviso:
                    raise Recusa("Senha salva. " + aviso)
                return {}

            acoes = {"/api/simular": lambda: robo.montar(corpo)[2],
                     "/api/confirmar": lambda: robo.confirmar(corpo),
                     "/api/fechar": lambda: robo.fechar(corpo.get("ticket")) or {},
                     "/api/ligar": ligar,
                     "/api/algo": lambda: robo.algo(bool(corpo.get("ligar"))),
                     "/api/auto": lambda: robo.automatico(corpo),
                     "/api/treino": lambda: robo.ligar_treino(bool(corpo.get("ligado"))),
                     "/api/travas": lambda: robo.ajustar_travas(corpo),
                     "/api/nota": lambda: robo.anotar_operacao(corpo.get("id"), corpo.get("texto"))}
            def parear():
                if corpo.get("desligar"):
                    acesso.par = None
                    return {}
                segundos = corpo.get("segundos", 60)
                if segundos not in (30, 60, 300):
                    raise Recusa("Tempo inválido.")
                if acesso.dados() is None:
                    raise Recusa("Salve uma senha primeiro.")
                aviso = "" if acesso.endereco else acesso.ligar_tailscale()
                if aviso:
                    raise Recusa(aviso)
                qr = qr_svg(f"{acesso.endereco}/parear?c={acesso.novo_par(segundos)}")
                if not qr:
                    raise Recusa(f"Sem o QR code (falta a biblioteca segno). Abra {acesso.endereco} no celular.")
                return {"qr": qr, "segundos": segundos}

            if not celular:  # senha e QR só no próprio computador
                acoes["/api/senha"] = senha
                acoes["/api/parear"] = parear
            if self.path not in acoes:
                return self.responder(404, {"erro": "não encontrado"})
            self.api(acoes[self.path])

    class Servidor(HTTPServer):
        allow_reuse_address = False  # no Windows, evita dois robôs na mesma porta
        proxima = 0.0

        # chamado pelo próprio servidor a cada meio segundo, na mesma linha de execução dos pedidos
        def service_actions(self):
            if time.monotonic() < self.proxima:
                return
            self.proxima = time.monotonic() + INTERVALO
            if celular:
                return  # só a porta principal roda o automático
            manter_acordado(robo.auto["ligado"] or bool(robo.estado.get("treino", {}).get("ligado")))
            try:
                with trava:
                    robo.conferir()
            except Recusa as e:
                robo.conferencia = {"quando": f"{datetime.now():%d/%m %H:%M}", "texto": str(e)}
                robo.mt5.initialize()  # tenta reconectar se o MetaTrader foi reaberto
            except Exception as e:
                robo.conferencia = {"quando": f"{datetime.now():%d/%m %H:%M}", "texto": f"Erro: {e}"}
            try:  # separado: erro no treino não atrapalha o teste
                with trava:
                    robo.treinar()
            except Exception as e:
                robo.estado.get("treino", {})["texto"] = f"Erro: {e}"

    return Servidor(("127.0.0.1", porta), Pedido), token


def main():
    import MetaTrader5 as mt5
    if not mt5.initialize() or not mt5.symbol_select(PAR, True):
        sys.exit(f"Não consegui falar com o MetaTrader 5. {mt5.last_error()}")
    endereco = f"http://127.0.0.1:{PORTA}/"
    for par in PARES:
        mt5.symbol_select(par, True)
    robo = Robo(mt5)
    acesso, trava = Acesso(robo.raiz), threading.Lock()
    try:
        http, token = servidor(robo, PORTA, acesso, trava=trava)
        movel, _ = servidor(robo, PORTA_CELULAR, acesso, celular=True, trava=trava, token=token)
    except OSError:
        webbrowser.open(endereco)
        print("O painel já está rodando em outra janela.")
        return
    print(f"Painel em {endereco}\nO robô roda nesta janela, com ou sem a página aberta. Para encerrar, feche-a.")
    threading.Thread(target=movel.serve_forever, daemon=True).start()
    if acesso.dados():
        print(acesso.ligar_tailscale() or f"No celular: {acesso.endereco}")
    webbrowser.open(endereco)
    try:
        http.serve_forever()
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
