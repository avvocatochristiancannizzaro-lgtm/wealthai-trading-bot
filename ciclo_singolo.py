import json
import os
from datetime import datetime
import analista
import esecutore
import tesoriere
import config

FILE_STORICO_ORDINI = "storico_compravendite.json"


def registra_compravendite_su_file(piano: dict):
    """Salva le decisioni e le operazioni eseguite nello storico JSON."""
    storico = []
    if os.path.exists(FILE_STORICO_ORDINI):
        try:
            with open(FILE_STORICO_ORDINI, "r", encoding="utf-8") as f:
                storico = json.load(f)
        except Exception:
            storico = []

    ora_str = datetime.now().strftime("%d/%m %H:%M:%S")
    for op in piano.get("operazioni", []):
        storico.insert(0, {
            "Data/Ora": ora_str,
            "Moneta": op["simbolo"].replace("/EUR", "").replace("/USDT", ""),
            "Azione": op["azione"],
            "Prezzo (€)": op["prezzo_attuale"],
            "Sicurezza": f"{op['fiducia']}%",
            "Spiegazione": op.get("spiegazione_semplice", "")
        })

    try:
        with open(FILE_STORICO_ORDINI, "w", encoding="utf-8") as f:
            json.dump(storico[:200], f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[AVVISO] Impossibile salvare lo storico ordini: {e}")


def esegui_ciclo_singolo():
    ora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("=====================================================")
    print("💎 WEALTHAI • CICLO CLOUD GITHUB ACTIONS (KRAKEN)")
    print(f"Avviato alle: {ora} | Timeframe: {config.TIMEFRAME}")
    print("=====================================================")

    portafoglio_attuale = esecutore.ottieni_portafoglio_attivo()
    simboli = getattr(config, "WATCHLIST_CRYPTO", config.CRYPTO_PRINCIPALI)

    piano = analista.analizza_tutto_e_decidi(
        simboli,
        portafoglio_attuale,
        config.TIMEFRAME
    )
    print(f"[ANALISTA] {piano['riassunto_mercato']}")
    for op in piano.get("operazioni", []):
        print(
            f"   • {op['simbolo']}: {op['azione']} "
            f"(Prezzo: €{op['prezzo_attuale']:,.2f} | Fiducia: {op['fiducia']}%)"
        )

    esiti = esecutore.esegui_piano_completo(piano)
    for esito in esiti:
        print(f"[ESECUTORE] {esito}")

    registra_compravendite_su_file(piano)
    tesoriere.controlla_e_accantona()
    print("✅ Ciclo completato con successo.")


if __name__ == "__main__":
    esegui_ciclo_singolo()
