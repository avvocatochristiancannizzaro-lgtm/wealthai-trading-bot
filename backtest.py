import ccxt
import pandas as pd
import pandas_ta as ta

FEE_KRAKEN = 0.0026  # Stima 0.26% per lato


def esegui_backtest(simbolo: str = "BTC/EUR", limite: int = 720):
    ex = ccxt.kraken({"enableRateLimit": True})
    ohlcv = ex.fetch_ohlcv(simbolo, timeframe="1h", limit=limite)
    df = pd.DataFrame(ohlcv, columns=["ts", "open", "high", "low", "close", "volume"])
    df["RSI"] = ta.rsi(df["close"], length=14)
    df["SMA20"] = ta.sma(df["close"], length=20)
    df["EMA50"] = ta.ema(df["close"], length=50)
    df.dropna(inplace=True)

    capitale = 100.0
    in_posizione = False
    qta = 0.0
    ingresso = 0.0
    trade_chiusi = 0
    vincenti = 0

    for _, row in df.iterrows():
        p = float(row["close"])
        rsi = float(row["RSI"])
        sma20 = float(row["SMA20"])
        ema50 = float(row["EMA50"])

        if not in_posizione:
            if p > ema50 and ((rsi < 34) or (p > sma20 and 50 <= rsi <= 60)):
                qta = (capitale * (1 - FEE_KRAKEN)) / p
                ingresso = p
                in_posizione = True
        else:
            var_pct = (p - ingresso) / ingresso * 100
            if rsi > 72 or var_pct <= -2.5 or var_pct >= 4.0:
                capitale = qta * p * (1 - FEE_KRAKEN)
                trade_chiusi += 1
                if p > ingresso:
                    vincenti += 1
                in_posizione = False

    if in_posizione:
        capitale = qta * float(df.iloc[-1]["close"]) * (1 - FEE_KRAKEN)

    hold_pct = (float(df.iloc[-1]["close"]) - float(df.iloc[0]["close"])) / float(df.iloc[0]["close"]) * 100
    bot_pct = capitale - 100.0
    wr = (vincenti / trade_chiusi * 100) if trade_chiusi > 0 else 0.0

    print(f"=== BACKTEST {simbolo} ({len(df)} candele 1h) ===")
    print(f"Bot (netto fee): {bot_pct:+.2f}% | Buy & Hold: {hold_pct:+.2f}%")
    print(f"Trade chiusi: {trade_chiusi} | Win Rate: {wr:.1f}%")


if __name__ == "__main__":
    for s in ["BTC/EUR", "ETH/EUR", "SOL/EUR", "XRP/EUR"]:
        esegui_backtest(s)
