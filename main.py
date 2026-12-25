import time
from datetime import datetime
import analista
import esecutore
import tesoriere
import config


def calcola_patrimonio_eur() -> tuple[float, float, dict]:
    exchange = esecutore.connetti_exchange()
    saldo = exchange.fetch_balance()
    eur_liberi = float(saldo['free'].get('EUR', 0.0) or 0.0)
    totale_eur = eur_liberi
    dettagli = {}

    for simbolo in config.WATCHLIST_CRYPTO:
        asset = simbolo.split("/")[0]
        qta = float(saldo['total'].get(asset, 0.0) or 0.0)
        if qta > 0.00001:
            ticker = exchange.fetch_ticker(simbolo)
            prezzo = float(ticker['last'])
            valore = qta * prezzo
            totale_eur += valore
            dettagli[asset] = round(qta, 6)

    return totale_eur, eur_liberi, dettagli


def avvia():
    print("=" * 55)
    print("💎 WEALTHAI • MOTORE H24 MULTI-AGENTE (KRAKEN REALE)")
    print(f"Asset monitorati: {', '.join(config.WATCHLIST_CRYPTO)}")
    print(f"Timeframe: {config.TIMEFRAME} | Intervallo: {config.INTERVALLO_CONTROLLO_SEC} sec")
    print("=" * 55)

    try:
        patrimonio_iniziale, eur_liq, _ = calcola_patrimonio_eur()
        print(f"[AVVIO] Patrimonio iniziale rilevato: €{patrimonio_iniziale:.2f} (Liquidi: €{eur_liq:.2f})")
    except Exception as e:
        print(f"[AVVIO] Lettura saldo iniziale rimandata: {e}")

    while True:
        ora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n--- 🔄 Ciclo di analisi avviato alle {ora} ---")
        try:
            portafoglio_attuale = esecutore.ottieni_portafoglio_attivo()
            piano = analista.analizza_tutto_e_decidi(
                config.WATCHLIST_CRYPTO,
                portafoglio_attuale,
                config.TIMEFRAME
            )
            print(f"[ANALISTA] {piano['riassunto_mercato']}")
            for op in piano.get("operazioni", []):
                print(
                    f"  • {op['simbolo']}: {op['azione']} "
                    f"(Prezzo: €{op['prezzo_attuale']:,.2f} | Fiducia: {op['fiducia']}%)"
                )

            esiti = esecutore.esegui_piano_completo(piano)
            for esito in esiti:
                print(f"[ESECUTORE] {esito}")

            tesoriere.controlla_e_accantona()

            patrimonio, eur_liq, dettagli = calcola_patrimonio_eur()
            print(f"[PORTAFOGLIO] Totale stimato: €{patrimonio:.2f} | EUR liquidi: €{eur_liq:.2f} | Asset: {dettagli}")
        except Exception as e:
            print(f"[ERRORE DI SISTEMA] {e}")

        print(f"⏳ Prossimo controllo tra {config.INTERVALLO_CONTROLLO_SEC} secondi...")
        time.sleep(config.INTERVALLO_CONTROLLO_SEC)


if __name__ == "__main__":
    avvia()