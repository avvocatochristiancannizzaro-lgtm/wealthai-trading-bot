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


# --- PUNTO 4: FILTRO REGIME DI MERCATO (BTC 4H) ---
def btc_in_crollo(soglia_pct: float = -3.0) -> tuple[bool, float]:
    """
    Ritorna (True, var_pct) se BTC/EUR ha perso più di `soglia_pct` nelle ultime 4 ore.
    In quel caso blocca nuovi acquisti sulle altcoin.
    """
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


# --- PUNTO 3: TRAILING STOP DINAMICO ---
def registra_ingresso(simbolo: str, prezzo_ingresso: float, stop_loss_iniziale: float):
    stato = _carica_stato()
    stato[simbolo] = {
        "ingresso": float(prezzo_ingresso),
        "massimo": float(prezzo_ingresso),
        "stop_loss": float(stop_loss_iniziale),
    }
    _salva_stato(stato)


def rimuovi_posizione(simbolo: str):
    stato = _carica_stato()
    if simbolo in simbolo_in(stato):
        stato.pop(simbolo, None)
        _salva_stato(stato)


def simbolo_in(stato: dict):
    return stato.keys()


def aggiorna_e_controlla_trailing_stop(simbolo: str, prezzo_attuale: float) -> tuple[bool, float]:
    """
    Aggiorna il massimo toccato e alza lo Stop-Loss a gradini:
      - Se guadagno >= +2.0% -> SL almeno a +0.6% (copre ampiamente le fee Kraken)
      - Se guadagno >= +4.0% -> SL almeno a +2.0%
      - Oltre +4.0%          -> SL al 2.0% sotto il massimo toccato
    Ritorna (True, sl_attivo) se il prezzo ha toccato lo Stop-Loss e va venduto.
    """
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

    scattato = float(prezzo_attuale) <= sl_attivo
    return scattato, sl_attivo
