"""Baixa o EUR/USD do MetaTrader 5 (conta DEMO) para dados/. Só lê preços: não envia ordens."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import MetaTrader5 as mt5
except ImportError:
    sys.exit("Falta instalar a biblioteca: python -m pip install MetaTrader5")

PAR = "EURUSD"
PASTA = Path(__file__).parent / "dados"


def main():
    if not mt5.initialize():
        sys.exit(f"Não consegui falar com o MetaTrader 5. Abra o programa e entre na conta demo. {mt5.last_error()}")
    try:
        conta = mt5.account_info()
        if conta is None or conta.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            sys.exit("Só uso conta DEMO. Entre em uma conta demo no MetaTrader 5.")
        if not mt5.symbol_select(PAR, True):
            sys.exit(f"Essa conta não tem o par {PAR}.")
        velas = None
        # posição 1 = pula o candle que ainda está se formando
        for quantos in (90000, 60000, 30000, 10000):
            velas = mt5.copy_rates_from_pos(PAR, mt5.TIMEFRAME_H1, 1, quantos)
            if velas is not None and len(velas):
                break
        if velas is None or len(velas) < 500:
            sys.exit("Histórico ainda curto. Abra o gráfico H1 do EURUSD, espere carregar e tente de novo.")
    finally:
        mt5.shutdown()

    linhas = []
    for v in velas:
        # o horário vem no fuso do servidor da corretora
        d = datetime.fromtimestamp(int(v["time"]), timezone.utc).strftime("%Y-%m-%d %H:%M")
        linhas.append((d, float(v["open"]), float(v["high"]), float(v["low"]), float(v["close"])))

    PASTA.mkdir(exist_ok=True)
    with open(PASTA / f"{PAR}_H1.csv", "w", encoding="utf-8") as f:
        f.write("data,abertura,maxima,minima,fechamento\n")
        f.writelines(",".join(map(str, x)) + "\n" for x in linhas)
    painel = {
        "par": PAR,
        "atualizado": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "candles": [dict(zip("dohlc", x)) for x in linhas[-12000:]],
    }
    (PASTA / "precos.js").write_text("window.PRECOS=" + json.dumps(painel) + ";", encoding="utf-8")
    print(f"{len(linhas)} candles de 1h, de {linhas[0][0]} a {linhas[-1][0]}.")


if __name__ == "__main__":
    main()
