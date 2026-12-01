import json
import os
import time
from datetime import datetime
import analista
import esecutore
import tesoriere
import config

FILE_STORICO_ORDINI = "storico_compravendite.json"


def registra_compravendite_su_file(piano: dict):
    """Salva le decisioni e le operazioni eseguite nello stesso registro letto dalla dashboard."""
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
            "Moneta": op["simbolo"].replace("/USDT", ""),
            "Azione": op["azione"],
            "Prezzo ($)": op["prezzo_attuale"],
            "Sicurezza": f"{op['fiducia']}%",
            "Spiegazione": op["spiegazione_semplice"]
        })

    try:
        with open(FILE_STORICO_ORDINI, "w", encoding="utf-8") as f:
            json.dump(storico[:200], f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[AVVISO] Impossibile salvare lo storico ordini: {e}")


def avvia_sistema():
    modalita = "TESTNET (PROVA)" if config.USA_TESTNET else "CONTO REALE"
    print("=====================================================")
    print(f"💎 WEALTHAI • MOTORE H24 MULTI-AGENTE ({modalita})")
    print(f"Asset monitorati: {', '.join(config.CRYPTO_PRINCIPALI)}")
    print(f"Timeframe: {config.TIMEFRAME} | Intervallo: {config.INTERVALLO_CONTROLLO_SEC} sec")
    print("=====================================================\n")

    # Registra subito il punto di partenza del patrimonio all'avvio
    try:
        snap_iniziale = tesoriere.registra_snapshot_patrimonio()
        print(f"[AVVIO] Patrimonio iniziale rilevato: ${snap_iniziale['patrimonio_totale']:,.2f}\n")
    except Exception as e:
        print(f"[AVVIO] Nota lettura iniziale saldo: {e}\n")

    while True:
        try:
            ora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"--- 🔄 Ciclo di analisi avviato alle {ora} ---")

            # 1. Legge il portafoglio attuale su Binance
            portafoglio_attuale = esecutore.ottieni_portafoglio_attivo()

            # 2. L'Analista scansiona le 4 crypto principali con 1 sola chiamata AI
            piano = analista.analizza_tutto_e_decidi(
                config.CRYPTO_PRINCIPALI,
                portafoglio_attuale,
                config.TIMEFRAME
            )
            print(f"[ANALISTA] {piano['riassunto_mercato']}")
            for op in piano.get("operazioni", []):
                print(
                    f"   • {op['simbolo']}: {op['azione']} "
                    f"(Prezzo: ${op['prezzo_attuale']:,.2f} | Fiducia: {op['fiducia']}%)"
                )

            # 3. L'Esecutore invia eventuali ordini con protezione OCO
            esiti = esecutore.esegui_piano_completo(piano)
            for esito in esiti:
                print(f"[ESECUTORE] {esito}")

            # 4. Aggiorna il registro compravendite condiviso con la dashboard
            registra_compravendite_su_file(piano)

            # 5. Il Tesoriere salva il punto per il grafico P&L e controlla i profitti
            tesoriere.controlla_e_accantona()

        except Exception as e:
            print(f"[ERRORE DI SISTEMA] {e}")

        print(f"⏳ Prossimo controllo tra {config.INTERVALLO_CONTROLLO_SEC} secondi...\n")
        time.sleep(config.INTERVALLO_CONTROLLO_SEC)


if __name__ == "__main__":
    avvia_sistema()