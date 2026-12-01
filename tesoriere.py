import json
import os
from datetime import datetime
from esecutore import connetti_exchange
import config

FILE_CASSAFORTE = "cassaforte_profitti.json"
FILE_STORICO_PATRIMONIO = "storico_patrimonio.json"


def registra_snapshot_patrimonio() -> dict:
    """Calcola il valore totale del portafoglio (USDT + Crypto) e lo salva su file."""
    exchange = connetti_exchange()
    saldo = exchange.fetch_balance()

    usdt_liquidi = float(saldo['free'].get('USDT', 0.0) or 0.0)
    usdt_bloccati = float(saldo['used'].get('USDT', 0.0) or 0.0)
    usdt_totali = usdt_liquidi + usdt_bloccati

    # Calcola il controvalore in USD di tutte le criptovalute in watchlist possedute
    valore_crypto_usd = 0.0
    totale_monete = saldo.get('total', {})

    for coppia in config.WATCHLIST_CRYPTO:
        simbolo_base = coppia.split("/")[0]
        qty = float(totale_monete.get(simbolo_base, 0.0) or 0.0)
        if qty > 0.0001:
            try:
                ticker = exchange.fetch_ticker(coppia)
                prezzo = float(ticker['last'])
                valore_crypto_usd += qty * prezzo
            except Exception:
                pass

    patrimonio_totale = round(usdt_totali + valore_crypto_usd, 2)

    # Carica lo storico esistente
    storico = []
    if os.path.exists(FILE_STORICO_PATRIMONIO):
        try:
            with open(FILE_STORICO_PATRIMONIO, "r", encoding="utf-8") as f:
                storico = json.load(f)
        except Exception:
            storico = []

    # Calcola guadagno o perdita rispetto al primo rilevamento
    capitale_iniziale_rilevato = storico[0]["patrimonio_totale"] if storico else patrimonio_totale
    pnl_usd = round(patrimonio_totale - capitale_iniziale_rilevato, 2)
    pnl_pct = round((pnl_usd / capitale_iniziale_rilevato) * 100, 2) if capitale_iniziale_rilevato > 0 else 0.0

    record = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "usdt_liquidi": round(usdt_liquidi, 2),
        "valore_crypto": round(valore_crypto_usd, 2),
        "patrimonio_totale": patrimonio_totale,
        "pnl_usd": pnl_usd,
        "pnl_pct": pnl_pct
    }

    # Evita duplicati troppo ravvicinati (meno di 30 secondi)
    if not storico or storico[-1]["timestamp"][:16] != record["timestamp"][:16]:
        storico.append(record)
        with open(FILE_STORICO_PATRIMONIO, "w", encoding="utf-8") as f:
            json.dump(storico[-2000:], f, indent=2)

    return record


def controlla_e_accantona():
    record = registra_snapshot_patrimonio()
    usdt_liberi = record["usdt_liquidi"]

    print(
        f"[TESORIERE] Patrimonio Totale: ${record['patrimonio_totale']:,.2f} "
        f"(P&L: {record['pnl_usd']:+.2f}$ / {record['pnl_pct']:+.2f}%) | USDT liquidi: ${usdt_liberi:,.2f}"
    )

    if usdt_liberi > config.SOGLIA_TESORIERE_USDT:
        eccedenza = round(usdt_liberi - config.CAPITALE_OPERATIVO_USDT, 2)
        print(f"[TESORIERE] Rilevato profitto sopra soglia! Accantonamento di {eccedenza} USDT.")

        record_cassa = {
            "data": datetime.now().isoformat(),
            "profitto_accantonato_usdt": eccedenza,
            "saldo_residuo_operativo": config.CAPITALE_OPERATIVO_USDT
        }
        try:
            with open(FILE_CASSAFORTE, "r", encoding="utf-8") as f:
                storico_cassa = json.load(f)
        except FileNotFoundError:
            storico_cassa = []

        storico_cassa.append(record_cassa)
        with open(FILE_CASSAFORTE, "w", encoding="utf-8") as f:
            json.dump(storico_cassa, f, indent=4)