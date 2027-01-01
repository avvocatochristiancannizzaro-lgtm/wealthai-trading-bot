import json
import os
from collections import defaultdict

FILE_STORICO_ORDINI = "storico_compravendite.json"
FILE_STORICO_PATRIMONIO = "storico_patrimonio.json"
FEE_KRAKEN_PCT = 0.0026  # Stima commissione taker Kraken (0.26% per lato)


def calcola_statistiche_trade():
    if not os.path.exists(FILE_STORICO_ORDINI):
        print("File storico_compravendite.json non trovato.")
        return

    with open(FILE_STORICO_ORDINI, "r", encoding="utf-8") as f:
        dati = json.load(f)

    # Ordina dal più vecchio al più recente
    ordini = list(reversed(dati))
    posizioni_aperte = {}  # moneta -> prezzo_ingresso
    risultati_per_moneta = defaultdict(list)

    for r in ordini:
        moneta = str(r.get("Moneta", "")).strip()
        azione = str(r.get("Azione", "")).strip().upper()
        prezzo = float(r.get("Prezzo (€)", 0.0) or 0.0)
        if not moneta or prezzo <= 0:
            continue

        if azione == "COMPRA" and moneta not in posizioni_aperte:
            posizioni_aperte[moneta] = prezzo
        elif azione == "VENDI" and moneta in posizioni_aperte:
            ingresso = posizioni_aperte.pop(moneta)
            var_lorda = (prezzo - ingresso) / ingresso
            var_netta_pct = (var_lorda - (2 * FEE_KRAKEN_PCT)) * 100
            risultati_per_moneta[moneta].append(var_netta_pct)

    print("=== ANALISI POST-TRADE (NETTA FEE KRAKEN) ===")
    tot_trade = 0
    tot_vincenti = 0

    for moneta, trades in risultati_per_moneta.items():
        n = len(trades)
        win = sum(1 for t in trades if t > 0)
        media = sum(trades) / n
        tot_trade += n
        tot_vincenti += win
        print(
            f"• {moneta}: {n} chiusi | Win rate: {(win / n) * 100:.1f}% | "
            f"Media netta: {media:+.2f}% | Totale: {sum(trades):+.2f}%"
        )

    if tot_trade > 0:
        print(f"\nTotale trade chiusi: {tot_trade} | Win rate globale: {(tot_vincenti / tot_trade) * 100:.1f}%")
    else:
        print("Ancora nessun ciclo completo COMPRA -> VENDI chiuso nello storico.")

    # Calcolo Max Drawdown dal patrimonio
    if os.path.exists(FILE_STORICO_PATRIMONIO):
        with open(FILE_STORICO_PATRIMONIO, "r", encoding="utf-8") as f:
            snap = json.load(f)
        valori = [float(s.get("patrimonio_totale", 0.0)) for s in snap if float(s.get("patrimonio_totale", 0.0)) > 0]
        if valori:
            picco = valori[0]
            max_dd = 0.0
            for v in valori:
                if v > picco:
                    picco = v
                dd = ((v - picco) / picco) * 100
                if dd < max_dd:
                    max_dd = dd
            print(f"Max Drawdown storico: {max_dd:.2f}%")


if __name__ == "__main__":
    calcola_statistiche_trade()
