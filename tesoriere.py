import json
import os
from datetime import datetime
from esecutore import connetti_exchange
import config

FILE_CASSAFORTE = "cassaforte_profitti.json"
FILE_STORICO_PATRIMONIO = "storico_patrimonio.json"

# Riferimento reale aggiornato (€68,17 precedenti + €24,40 nuovo deposito)
CAPITALE_RIFERIMENTO_EUR = 92.57
# Quantità di BTC equivalente ai €92,57 (con BTC a ~€46.538,50) per un confronto "Buy & Hold" onesto
BTC_BENCHMARK_QTY = 0.001989


def registra_snapshot_patrimonio(
    capitale_riferimento_eur: float = CAPITALE_RIFERIMENTO_EUR,
    btc_benchmark_qty: float = BTC_BENCHMARK_QTY,
) -> dict:
    """Calcola il patrimonio totale su Kraken (EUR + Crypto) e lo salva in storico_patrimonio.json."""
    exchange = connetti_exchange()
    saldo = exchange.fetch_balance()

    eur_liquidi = float((saldo.get("free") or {}).get("EUR", 0.0) or 0.0)
    eur_bloccati = float((saldo.get("used") or {}).get("EUR", 0.0) or 0.0)
    eur_totali = eur_liquidi + eur_bloccati

    watchlist = getattr(
        config,
        "WATCHLIST_CRYPTO",
        getattr(config, "CRYPTO_PRINCIPALI", ["BTC/EUR", "ETH/EUR", "SOL/EUR", "XRP/EUR"]),
    )
    totale_monete = saldo.get("total") or {}

    valore_crypto_eur = 0.0
    prezzo_btc = 0.0

    for coppia in watchlist:
        simbolo_base = coppia.split("/")[0]
        qty = float(totale_monete.get(simbolo_base, 0.0) or 0.0)
        if qty > 0.00001 or simbolo_base == "BTC":
            try:
                ticker = exchange.fetch_ticker(coppia)
                prezzo = float(ticker.get("last") or 0.0)
                if simbolo_base == "BTC":
                    prezzo_btc = prezzo
                if qty > 0.00001:
                    valore_crypto_eur += qty * prezzo
            except Exception:
                pass

    patrimonio_totale = round(eur_totali + valore_crypto_eur, 2)
    pnl_eur = round(patrimonio_totale - capitale_riferimento_eur, 2)
    pnl_pct = round((pnl_eur / capitale_riferimento_eur) * 100, 2) if capitale_riferimento_eur > 0 else 0.0
    benchmark_btc_eur = round(btc_benchmark_qty * prezzo_btc, 2) if prezzo_btc > 0 else 0.0

    storico = []
    if os.path.exists(FILE_STORICO_PATRIMONIO):
        try:
            with open(FILE_STORICO_PATRIMONIO, "r", encoding="utf-8") as f:
                storico = json.load(f)
        except Exception:
            storico = []

    record = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "eur_liquidi": round(eur_liquidi, 2),
        "valore_crypto": round(valore_crypto_eur, 2),
        "patrimonio_totale": patrimonio_totale,
        "pnl_eur": pnl_eur,
        "pnl_pct": pnl_pct,
        "benchmark_btc_eur": benchmark_btc_eur,
    }

    # Evita duplicati nello stesso minuto
    if not storico or storico[-1].get("timestamp", "")[:16] != record["timestamp"][:16]:
        storico.append(record)
        storico = storico[-2000:]
        with open(FILE_STORICO_PATRIMONIO, "w", encoding="utf-8") as f:
            json.dump(storico, f, indent=2)

    return record


def controlla_e_accantona():
    record = registra_snapshot_patrimonio()
    eur_liberi = record["eur_liquidi"]

    print(
        f"[TESORIERE] Patrimonio Totale: €{record['patrimonio_totale']:.2f} "
        f"(P&L: {record['pnl_eur']:+.2f}€ / {record['pnl_pct']:+.2f}%) | "
        f"EUR liquidi: €{eur_liberi:.2f} | Benchmark BTC: €{record['benchmark_btc_eur']:.2f}"
    )

    soglia = getattr(config, "SOGLIA_TESORIERE_EUR", 100.0)
    capitale_op = getattr(config, "CAPITALE_OPERATIVO_EUR", CAPITALE_RIFERIMENTO_EUR)

    if eur_liberi > soglia:
        eccedenza = round(eur_liberi - capitale_op, 2)
        print(f"[TESORIERE] Rilevato profitto sopra soglia! Accantonamento di {eccedenza:.2f} EUR.")

        record_cassa = {
            "data": datetime.now().isoformat(),
            "profitto_accantonato_eur": eccedenza,
            "saldo_residuo_operativo": capitale_op,
        }
        try:
            with open(FILE_CASSAFORTE, "r", encoding="utf-8") as f:
                storico_cassa = json.load(f)
        except FileNotFoundError:
            storico_cassa = []

        storico_cassa.append(record_cassa)
        with open(FILE_CASSAFORTE, "w", encoding="utf-8") as f:
            json.dump(storico_cassa, f, indent=2)
