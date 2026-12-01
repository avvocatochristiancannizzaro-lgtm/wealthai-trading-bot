import json
import os
import time
import ccxt
import config

FILE_COOLDOWN = "cooldown_ordini.json"
SECONDI_COOLDOWN = 1800  # 30 minuti di blocco sullo stesso asset dopo un acquisto


def connetti_exchange():
    exchange = ccxt.binance({
        'apiKey': config.BINANCE_API_KEY,
        'secret': config.BINANCE_SECRET_KEY,
        'enableRateLimit': True,
        'options': {
            'defaultType': 'spot',
            'adjustForTimeDifference': True
        }
    })
    if config.USA_TESTNET:
        exchange.set_sandbox_mode(True)
    return exchange


def _in_cooldown(simbolo: str) -> bool:
    """Verifica se la moneta è stata appena acquistata negli ultimi 30 minuti."""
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
    """Salva l'orario dell'ultimo acquisto per evitare doppi ingressi ravvicinati."""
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
    """Restituisce l'elenco delle criptovalute monitorate attualmente possedute."""
    exchange = connetti_exchange()
    saldo = exchange.fetch_balance()
    simboli_monitorati = {s.split("/")[0] for s in getattr(config, "WATCHLIST_CRYPTO", [])}
    possedute = []
    for asset, qta in saldo.get('total', {}).items():
        if asset in simboli_monitorati and qta and float(qta) > 0.0001:
            possedute.append(f"{asset}/USDT")
    return possedute


def esegui_piano_completo(piano: dict) -> list[str]:
    """Esegue in sicurezza acquisti e vendite evitando doppie posizioni sullo stesso asset."""
    operazioni = piano.get("operazioni", [])
    azioni_attive = [op for op in operazioni if op["azione"] in ("COMPRA", "VENDI")]

    if not azioni_attive:
        return ["Nessun movimento necessario: il robot sta proteggendo il capitale in attesa di prezzi migliori."]

    exchange = connetti_exchange()
    exchange.load_markets()
    riepilogo = []

    for op in azioni_attive:
        simbolo = op["simbolo"]
        azione = op["azione"]
        asset_base = simbolo.split("/")[0]
        prezzo = float(op["prezzo_attuale"])

        try:
            saldo = exchange.fetch_balance()
            usdt_disponibili = float(saldo['free'].get('USDT', 0.0) or 0.0)
            asset_liberi = float(saldo['free'].get(asset_base, 0.0) or 0.0)
            asset_totali = float(saldo['total'].get(asset_base, 0.0) or 0.0)

            # Controllo di sicurezza Kill-Switch
            if usdt_disponibili + (asset_totali * prezzo) < config.STOP_EMERGENZA_USDT:
                riepilogo.append("🛑 BLOCCO DI SICUREZZA: Capitale sotto la soglia minima.")
                break

            if azione == "COMPRA":
                # 1. Controllo ordini OCO/Limit già aperti su Binance
                ordini_aperti = exchange.fetch_open_orders(simbolo)
                if len(ordini_aperti) > 0:
                    riepilogo.append(f"⏳ {asset_base}: Posizione già protetta con ordine attivo su Binance. Acquisto saltato.")
                    continue

                # 2. Controllo se possiedi già una quota significativa di questa moneta (> 15 $)
                if asset_totali * prezzo > 15:
                    riepilogo.append(f"🛡️ {asset_base}: Moneta già presente in portafoglio (${asset_totali * prezzo:.2f}). Doppio acquisto bloccato.")
                    continue

                # 3. Controllo cooldown di 30 minuti
                if _in_cooldown(simbolo):
                    riepilogo.append(f"⏱️ {asset_base}: In pausa di sicurezza post-acquisto (cooldown 30 min).")
                    continue

                budget = min(usdt_disponibili, config.CAPITALE_OPERATIVO_USDT * 0.20)
                if budget < 12:
                    riepilogo.append(f"⚠️ {asset_base}: Liquidità insufficiente per un nuovo acquisto.")
                    continue

                qta = float(exchange.amount_to_precision(simbolo, budget / prezzo))
                exchange.create_market_buy_order(simbolo, qta)
                _registra_cooldown(simbolo)

                tp = float(exchange.price_to_precision(simbolo, op["take_profit"]))
                sl = float(exchange.price_to_precision(simbolo, op["stop_loss"]))
                sl_lim = float(exchange.price_to_precision(simbolo, op["stop_loss"] * 0.998))

                try:
                    exchange.private_post_order_oco({
                        'symbol': exchange.market_id(simbolo),
                        'side': 'SELL',
                        'quantity': exchange.amount_to_precision(simbolo, qta),
                        'price': tp,
                        'stopPrice': sl,
                        'stopLimitPrice': sl_lim,
                        'stopLimitTimeInForce': 'GTC'
                    })
                    riepilogo.append(f"✅ COMPRATO {asset_base} (~{budget:.0f} $) con protezione OCO attiva (TP: {tp} | SL: {sl}).")
                except Exception as e_oco:
                    riepilogo.append(f"✅ COMPRATO {asset_base} (~{budget:.0f} $), nota protezione OCO: {e_oco}")

            elif azione == "VENDI":
                # Se la moneta è già bloccata in un ordine OCO, non serve venderla manualmente
                if asset_liberi * prezzo < 12:
                    riepilogo.append(f"ℹ️ {asset_base}: Nessuna quota libera da vendere (già gestita dagli ordini automatici).")
                    continue
                qta = float(exchange.amount_to_precision(simbolo, asset_liberi))
                exchange.create_market_sell_order(simbolo, qta)
                riepilogo.append(f"💰 VENDUTO {asset_base} per incassare il risultato.")

        except Exception as e:
            riepilogo.append(f"❌ Errore su {asset_base}: {e}")

    return riepilogo if riepilogo else ["Nessun ordine inviato in questo ciclo."]