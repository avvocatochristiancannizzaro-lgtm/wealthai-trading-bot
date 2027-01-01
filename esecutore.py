import json
import os
import time
import ccxt
import config
import protezioni

FILE_COOLDOWN = "cooldown_ordini.json"
SECONDI_COOLDOWN = 1800


def connetti_exchange():
    return ccxt.kraken({
        'apiKey': config.KRAKEN_API_KEY,
        'secret': config.KRAKEN_SECRET_KEY,
        'enableRateLimit': True,
    })


def _in_cooldown(simbolo: str) -> bool:
    if not os.path.exists(FILE_COOLDOWN):
        return False
    try:
        with open(FILE_COOLDOWN, "r", encoding="utf-8") as f:
            dati = json.load(f)
        return (time.time() - float(dati.get(simbolo, 0))) < SECONDI_COOLDOWN
    except Exception:
        return False


def _registra_cooldown(simbolo: str):
    dati = {}
    if os.path.exists(FILE_COOLDOWN):
        try:
            with open(FILE_COOLDOWN, "r", encoding="utf-8") as f:
                dati = json.load(f)
        except Exception:
            dati = {}
    dati[simbolo] = time.time()
    try:
        with open(FILE_COOLDOWN, "w", encoding="utf-8") as f:
            json.dump(dati, f, indent=2)
    except Exception:
        pass


def _invia_ordine_limit_o_market(exchange, simbolo: str, lato: str, qta: float, prezzo_rif: float):
    """Tenta un ordine Limit al miglior bid/ask per risparmiare fee maker su Kraken; fallback a market."""
    try:
        ob = exchange.fetch_order_book(simbolo, limit=5)
        if lato == "buy" and ob.get("bids"):
            prezzo_limit = float(exchange.price_to_precision(simbolo, ob["bids"][0][0]))
            return exchange.create_limit_buy_order(simbolo, qta, prezzo_limit), f"LIMIT @{prezzo_limit}"
        if lato == "sell" and ob.get("asks"):
            prezzo_limit = float(exchange.price_to_precision(simbolo, ob["asks"][0][0]))
            return exchange.create_limit_sell_order(simbolo, qta, prezzo_limit), f"LIMIT @{prezzo_limit}"
    except Exception:
        pass
    if lato == "buy":
        return exchange.create_market_buy_order(simbolo, qta), f"MARKET ~@{prezzo_rif}"
    return exchange.create_market_sell_order(simbolo, qta), f"MARKET ~@{prezzo_rif}"


def ottieni_portafoglio_attivo() -> list:
    exchange = connetti_exchange()
    saldo = exchange.fetch_balance()
    simboli_monitorati = {s.split("/")[0] for s in getattr(config, "WATCHLIST_CRYPTO", [])}
    return [
        f"{asset}/EUR"
        for asset, qta in saldo.get('total', {}).items()
        if asset in simboli_monitorati and qta and float(qta) > 0.0001
    ]


def _calcola_patrimonio_totale_eur(exchange, saldo) -> float:
    totale = float(saldo['total'].get('EUR', 0.0) or 0.0)
    for simb in getattr(config, "WATCHLIST_CRYPTO", []):
        asset = simb.split("/")[0]
        qta = float(saldo['total'].get(asset, 0.0) or 0.0)
        if qta > 0.00001:
            try:
                totale += qta * float(exchange.fetch_ticker(simb)['last'])
            except Exception:
                pass
    return totale


def esegui_piano_completo(piano: dict) -> list[str]:
    operazioni = piano.get("operazioni", [])
    exchange = connetti_exchange()
    exchange.load_markets()
    riepilogo = []

    try:
        saldo_iniziale = exchange.fetch_balance()
        patrimonio_totale = _calcola_patrimonio_totale_eur(exchange, saldo_iniziale)
        if patrimonio_totale < config.STOP_EMERGENZA_EUR:
            return [f"🛑 BLOCCO DI SICUREZZA: Capitale (€{patrimonio_totale:.2f}) sotto {config.STOP_EMERGENZA_EUR:.0f} EUR."]
    except Exception as e:
        return [f"⚠️ Impossibile verificare il patrimonio totale: {e}"]

    # --- PUNTO 3: CONTROLLO SCALE-OUT PARZIALE (50% a +2.5%) SU TUTTE LE POSIZIONI APERTE ---
    for op in operazioni:
        simbolo = op["simbolo"]
        asset_base = simbolo.split("/")[0]
        prezzo = float(op["prezzo_attuale"])
        if protezioni.deve_fare_scale_out(simbolo, prezzo, soglia_pct=2.5):
            try:
                saldo = exchange.fetch_balance()
                asset_liberi = float(saldo['free'].get(asset_base, 0.0) or 0.0)
                qta_meta = float(exchange.amount_to_precision(simbolo, asset_liberi * 0.50))
                if qta_meta * prezzo >= 5:
                    _, tipo = _invia_ordine_limit_o_market(exchange, simbolo, "sell", qta_meta, prezzo)
                    protezioni.segna_scale_out_eseguito(simbolo)
                    riepilogo.append(f"🎯 SCALE-OUT 50% {asset_base} ({tipo}): profitto parziale incassato, SL in pari.")
            except Exception as e_so:
                riepilogo.append(f"⚠️ Nota Scale-Out {asset_base}: {e_so}")

    azioni_attive = [op for op in operazioni if op["azione"] in ("COMPRA", "VENDI")]
    if not azioni_attive:
        return riepilogo if riepilogo else ["Nessun movimento necessario: protezione capitale attiva."]

    in_crollo, var_btc_4h = protezioni.btc_in_crollo(soglia_pct=-3.0)
    if in_crollo:
        riepilogo.append(f"🛡️ MODALITÀ DIFENSIVA: BTC {var_btc_4h:+.2f}% in 4h — nuovi acquisti altcoin sospesi.")

    for op in azioni_attive:
        simbolo = op["simbolo"]
        azione = op["azione"]
        asset_base = simbolo.split("/")[0]
        prezzo = float(op["prezzo_attuale"])
        atr_pct = float(op.get("atr_pct", 1.5) or 1.5)

        try:
            saldo = exchange.fetch_balance()
            eur_disponibili = float(saldo['free'].get('EUR', 0.0) or 0.0)
            asset_liberi = float(saldo['free'].get(asset_base, 0.0) or 0.0)
            asset_totali = float(saldo['total'].get(asset_base, 0.0) or 0.0)

            if azione == "COMPRA":
                if in_crollo and asset_base != "BTC":
                    riepilogo.append(f"🛡️ {asset_base}: Acquisto bloccato per crollo BTC ({var_btc_4h:+.2f}% in 4h).")
                    continue
                if len(exchange.fetch_open_orders(simbolo)) > 0:
                    riepilogo.append(f"⏳ {asset_base}: Ordine già attivo su Kraken.")
                    continue
                if asset_totali * prezzo > 8:
                    riepilogo.append(f"🛡️ {asset_base}: Moneta già in portafoglio.")
                    continue
                if _in_cooldown(simbolo):
                    riepilogo.append(f"⏱️ {asset_base}: Cooldown 30 min attivo.")
                    continue

                # --- PUNTO 2: POSITION SIZING DINAMICO CON ATR ---
                quota_base = getattr(config, "QUOTA_PER_OPERAZIONE", 0.25)
                # Riduce la quota se la volatilità ATR supera il 2%, mantenendola tra 50% e 100% della quota base
                fattore_vol = min(1.0, max(0.5, 2.0 / max(atr_pct, 0.5)))
                budget = min(eur_disponibili, config.CAPITALE_OPERATIVO_EUR * quota_base * fattore_vol)
                if budget < 5:
                    riepilogo.append(f"⚠️ {asset_base}: Liquidità EUR insufficiente (€{eur_disponibili:.2f}).")
                    continue

                qta = float(exchange.amount_to_precision(simbolo, budget / prezzo))
                _, tipo = _invia_ordine_limit_o_market(exchange, simbolo, "buy", qta, prezzo)
                _registra_cooldown(simbolo)

                sl = float(exchange.price_to_precision(simbolo, op["stop_loss"]))
                protezioni.registra_ingresso(simbolo, prezzo, sl)
                try:
                    exchange.create_order(simbolo, 'stop-loss', 'sell', qta, None, {'stopPrice': sl})
                    riepilogo.append(f"✅ COMPRATO {asset_base} (~€{budget:.2f}, {tipo}, ATR {atr_pct:.1f}%) SL €{sl}.")
                except Exception as e_sl:
                    riepilogo.append(f"✅ COMPRATO {asset_base} (~€{budget:.2f}, {tipo}), nota SL: {e_sl}")

            elif azione == "VENDI":
                if asset_liberi * prezzo < 5:
                    riepilogo.append(f"ℹ️ {asset_base}: Nessuna quota libera da vendere.")
                    continue
                for ord_ap in exchange.fetch_open_orders(simbolo):
                    try:
                        exchange.cancel_order(ord_ap['id'], simbolo)
                    except Exception:
                        pass
                qta = float(exchange.amount_to_precision(simbolo, asset_liberi))
                _, tipo = _invia_ordine_limit_o_market(exchange, simbolo, "sell", qta, prezzo)
                protezioni.rimuovi_posizione(simbolo)
                riepilogo.append(f"💰 VENDUTO {asset_base} (~€{qta * prezzo:.2f}, {tipo}).")

        except Exception as e:
            riepilogo.append(f"❌ Errore su {asset_base}: {e}")

    return riepilogo if riepilogo else ["Nessun ordine inviato in questo ciclo."]
