import json
import os
import ccxt

FILE_STATO_POSIZIONI = "stato_posizioni.json"


def _carica_stato() -> dict:
    if os.path.exists(FILE_STATO_POSIZIONI):
        try:
            with open(FILE_STATO_POSIZIONI, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _salva_stato(stato: dict):
    with open(FILE_STATO_POSIZIONI, "w", encoding="utf-8") as f:
        json.dump(stato, f, indent=2)


def btc_in_crollo(soglia_pct: float = -3.0) -> tuple[bool, float]:
    try:
        ex = ccxt.kraken({"enableRateLimit": True})
        ohlcv = ex.fetch_ohlcv("BTC/EUR", timeframe="1h", limit=5)
        if len(ohlcv) < 5:
            return False, 0.0
        prezzo_4h_fa = float(ohlcv[0][4])
        prezzo_ora = float(ohlcv[-1][4])
        var_pct = ((prezzo_ora - prezzo_4h_fa) / prezzo_4h_fa) * 100
        return var_pct <= soglia_pct, round(var_pct, 2)
    except Exception:
        return False, 0.0


def registra_ingresso(simbolo: str, prezzo_ingresso: float, stop_loss_iniziale: float):
    stato = _carica_stato()
    stato[simbolo] = {
        "ingresso": float(prezzo_ingresso),
        "massimo": float(prezzo_ingresso),
        "stop_loss": float(stop_loss_iniziale),
        "parziale_eseguito": False,
    }
    _salva_stato(stato)


def segna_scale_out_eseguito(simbolo: str):
    stato = _carica_stato()
    if simbolo in stato:
        stato[simbolo]["parziale_eseguito"] = True
        # Porta lo Stop-Loss almeno a +0.6% (in pari al netto delle fee Kraken)
        ingresso = float(stato[simbolo]["ingresso"])
        stato[simbolo]["stop_loss"] = round(max(float(stato[simbolo]["stop_loss"]), ingresso * 1.006), 6)
        _salva_stato(stato)


def deve_fare_scale_out(simbolo: str, prezzo_attuale: float, soglia_pct: float = 2.5) -> bool:
    stato = _carica_stato()
    pos = stato.get(simbolo)
    if not pos or pos.get("parziale_eseguito", False):
        return False
    ingresso = float(pos["ingresso"])
    guadagno_pct = ((float(prezzo_attuale) - ingresso) / ingresso) * 100
    return guadagno_pct >= soglia_pct


def rimuovi_posizione(simbolo: str):
    stato = _carica_stato()
    if simbolo in stato:
        stato.pop(simbolo, None)
        _salva_stato(stato)


def aggiorna_e_controlla_trailing_stop(simbolo: str, prezzo_attuale: float) -> tuple[bool, float]:
    stato = _carica_stato()
    if simbolo not in stato:
        return False, 0.0

    pos = stato[simbolo]
    ingresso = float(pos["ingresso"])
    massimo = max(float(pos["massimo"]), float(prezzo_attuale))
    sl_attivo = float(pos["stop_loss"])
    guadagno_max_pct = ((massimo - ingresso) / ingresso) * 100

    if guadagno_max_pct >= 4.0:
        nuovo_sl = max(ingresso * 1.02, massimo * 0.98)
    elif guadagno_max_pct >= 2.0:
        nuovo_sl = ingresso * 1.006
    else:
        nuovo_sl = sl_attivo

    if nuovo_sl > sl_attivo:
        sl_attivo = nuovo_sl

    pos["massimo"] = massimo
    pos["stop_loss"] = round(sl_attivo, 6)
    stato[simbolo] = pos
    _salva_stato(stato)

    return float(prezzo_attuale) <= sl_attivo, sl_attivo
