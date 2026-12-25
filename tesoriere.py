import json
from datetime import datetime
from esecutore import connetti_exchange
import config

FILE_CASSAFORTE = "cassaforte_profitti.json"


def controlla_e_accantona():
    exchange = connetti_exchange()
    saldo = exchange.fetch_balance()
    eur_liberi = float(saldo['free'].get('EUR', 0.0) or 0.0)

    print(f"[TESORIERE] Saldo EUR liquido attuale su Kraken: {eur_liberi:.2f} EUR")

    if eur_liberi > config.SOGLIA_TESORIERE_EUR:
        eccedenza = round(eur_liberi - config.CAPITALE_OPERATIVO_EUR, 2)
        print(f"[TESORIERE] Rilevato profitto sopra soglia! Accantonamento di {eccedenza:.2f} EUR.")

        record = {
            "data": datetime.now().isoformat(),
            "profitto_accantonato_eur": eccedenza,
            "saldo_residuo_operativo": config.CAPITALE_OPERATIVO_EUR
        }
        try:
            with open(FILE_CASSAFORTE, "r", encoding="utf-8") as f:
                storico = json.load(f)
        except FileNotFoundError:
            storico = []

        storico.append(record)
        with open(FILE_CASSAFORTE, "w", encoding="utf-8") as f:
            json.dump(storico, f, indent=4)