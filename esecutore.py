import json
import os
import time
import ccxt
import config
import protezioni

FILE_COOLDOWN = "cooldown_ordini.json"
SECONDI_COOLDOWN = 1800  # 30 minuti di blocco sullo stesso asset dopo un acquisto


def connetti_exchange():
    exchange = ccxt.kraken({
        'apiKey': config.KRAKEN_API_KEY,
        'secret': config.KRAKEN_SECRET_KEY,
        'enableRateLimit': True,
    })
    return exchange


def _in_cooldown(simbolo: str) -> bool:
    if not os.path.exists(FILE_COOLDOWN):
        return False
    try:
        with open(FILE_COOLDOWN, "r", encoding="utf-8") as f:
            dati = json.load(f)
        ultimo_ts = float(dati.get(simbolo, 0))
        return (time.time() - ultimo_ts) < SECONDI_COOLDOWN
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


def ottieni_portafoglio_attivo() -> list:
    exchange = connetti_exchange()
    saldo = exchange.fetch_balance()
    simboli_monitorati = {s.split("/")[0] for s in getattr(config, "WATCHLIST_CRYPTO", [])}
    possedute = []
    for asset, qta in saldo.get('total', {}).items():
        if asset in simboli_monitorati and qta and float(qta) > 0.0001:
            possedute.append(f"{asset}/EUR")
    return possedute


def _calcola_patrimonio_totale_eur(exchange, saldo) -> float:
    totale = float(saldo['total'].get('EUR', 0.0) or 0.0)
    for simb in getattr(config, "WATCHLIST_CRYPTO", []):
        asset = simb.split("/")[0]
        qta = float(saldo['total'].get(asset, 0.0) or 0.0)
        if qta > 0.00001:
            try:
                ticker = exchange.fetch_ticker(simb)
                totale += qta * float(ticker['last'])
            except Exception:
                pass
    return totale


def esegui_piano_completo(piano: dict) -> list[str]:
    operazioni = piano.get("operazioni", [])
    azioni_attive = [op for op in operazioni if op["azione"] in ("COMPRA", "VENDI")]

    if not azioni_attive:
        return ["Nessun movimento necessario: il robot sta proteggendo il capitale in attesa di prezzi migliori."]

    exchange = connetti_exchange()
    exchange.load_markets()
    riepilogo = []

    try:
        saldo_iniziale = exchange.fetch_balance()
        patrimonio_totale = _calcola_patrimonio_totale_eur(exchange, saldo_iniziale)
        if patrimonio_totale < config.STOP_EMERGENZA_EUR:
            return [f"🛑 BLOCCO DI SICUREZZA: Capitale totale (€{patrimonio_totale:.2f}) sotto la soglia minima di {config.STOP_EMERGENZA_EUR:.0f} EUR."]
    except Exception as e:
        return [f"⚠️ Impossibile verificare il patrimonio totale: {e}"]

    # --- PUNTO 4: FILTRO REGIME DI MERCATO (BTC 4H) ---
    in_crollo, var_btc_4h = protezioni.btc_in_crollo(soglia_pct=-3.0)
    if in_crollo:
        riepilogo.append(f"🛡️ MODALITÀ DIFENSIVA: BTC {var_btc_4h:+.2f}% in 4h — nuovi acquisti altcoin sospesi.")

    for op in azioni_attive:
        simbolo = op["simbolo"]
        azione = op["azione"]
        asset_base = simbolo.split("/")[0]
        prezzo = float(op["prezzo_attuale"])

        try:
            saldo = exchange.fetch_balance()
            eur_disponibili = float(saldo['free'].get('EUR', 0.0) or 0.0)
            asset_liberi = float(saldo['free'].get(asset_base, 0.0) or 0.0)
            asset_totali = float(saldo['total'].get(asset_base, 0.0) or 0.0)

            if azione == "COMPRA":
                # Blocco acquisti altcoin se BTC è in forte calo nelle ultime 4 ore
                if in_crollo and asset_base != "BTC":
                    riepilogo.append(f"🛡️ {asset_base}: Acquisto bloccato per crollo BTC ({var_btc_4h:+.2f}% in 4h).")
                    continue

                ordini_aperti = exchange.fetch_open_orders(simbolo)
                if len(ordini_aperti) > 0:
                    riepilogo.append(f"⏳ {asset_base}: Posizione già protetta con ordine attivo su Kraken.")
                    continue

                if asset_totali * prezzo > 8:
                    riepilogo.append(f"🛡️ {asset_base}: Moneta già in portafoglio (€{asset_totali * prezzo:.2f}). Doppio acquisto bloccato.")
                    continue

                if _in_cooldown(simbolo):
                    riepilogo.append(f"⏱️ {asset_base}: In pausa di sicurezza post-acquisto (cooldown 30 min).")
                    continue

                budget = min(eur_disponibili, config.CAPITALE_OPERATIVO_EUR * getattr(config, "QUOTA_PER_OPERAZIONE", 0.25))
                if budget < 5:
                    riepilogo.append(f"⚠️ {asset_base}: Liquidità EUR insufficiente (€{eur_disponibili:.2f}) per un nuovo acquisto.")
                    continue

                qta = float(exchange.amount_to_precision(simbolo, budget / prezzo))
                exchange.create_market_buy_order(simbolo, qta)
                _registra_cooldown(simbolo)

                sl = float(exchange.price_to_precision(simbolo, op["stop_loss"]))
                # Registra la posizione per il Trailing Stop dinamico
                protezioni.registra_ingresso(simbolo, prezzo, sl)

                try:
                    exchange.create_order(simbolo, 'stop-loss', 'sell', qta, None, {'stopPrice': sl})
                    riepilogo.append(f"✅ COMPRATO {asset_base} (~€{budget:.2f}) con Stop-Loss attivo a €{sl}.")
                except Exception as e_sl:
                    riepilogo.append(f"✅ COMPRATO {asset_base} (~€{budget:.2f}), nota Stop-Loss: {e_sl}")

            elif azione == "VENDI":
                if asset_liberi * prezzo < 5:
                    riepilogo.append(f"ℹ️ {asset_base}: Nessuna quota libera sufficiente da vendere.")
                    continue

                for ord_ap in exchange.fetch_open_orders(simbolo):
                    try:
                        exchange.cancel_order(ord_ap['id'], simbolo)
                    except Exception:
                        pass

                qta = float(exchange.amount_to_precision(simbolo, asset_liberi))
                exchange.create_market_sell_order(simbolo, qta)
                # Rimuove la posizione dal registro del Trailing Stop
                protezioni.rimuovi_posizione(simbolo)
                riepilogo.append(f"💰 VENDUTO {asset_base} (~€{qta * prezzo:.2f}) per incassare il risultato.")

        except Exception as e:
            riepilogo.append(f"❌ Errore su {asset_base}: {e}")

    return riepilogo if riepilogo else ["Nessun ordine inviato in questo ciclo."]
