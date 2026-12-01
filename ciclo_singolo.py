from datetime import datetime
import analista
import esecutore
import tesoriere
import config
from main import registra_compravendite_su_file


def esegui_ciclo_singolo():
    modalita = "TESTNET (PROVA)" if config.USA_TESTNET else "CONTO REALE"
    ora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("=====================================================")
    print(f"💎 WEALTHAI • CICLO CLOUD GITHUB ACTIONS ({modalita})")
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
            f"(Prezzo: ${op['prezzo_attuale']:,.2f} | Fiducia: {op['fiducia']}%)"
        )

    esiti = esecutore.esegui_piano_completo(piano)
    for esito in esiti:
        print(f"[ESECUTORE] {esito}")

    registra_compravendite_su_file(piano)
    tesoriere.controlla_e_accantona()
    print("✅ Ciclo completato con successo.")


if __name__ == "__main__":
    esegui_ciclo_singolo()