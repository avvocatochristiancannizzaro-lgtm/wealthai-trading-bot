import json
import os
from datetime import datetime
from google import genai
import config

FILE_STORICO_ORDINI = "storico_compravendite.json"
FILE_STORICO_PATRIMONIO = "storico_patrimonio.json"
FILE_REPORT_AI = "report_analisi_ai.json"
FEE_KRAKEN_PCT = 0.0026


def _carica_json(percorso: str) -> list:
    if os.path.exists(percorso):
        try:
            with open(percorso, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def genera_report_automatico():
    ordini = _carica_json(FILE_STORICO_ORDINI)
    patrimonio = _carica_json(FILE_STORICO_PATRIMONIO)

    if not ordini and not patrimonio:
        print("[REVISORE] Dati insufficienti per generare il report.")
        return

    # 1. Statistiche sintetiche patrimonio
    ultimo_p = patrimonio[-1] if patrimonio else {}
    primo_p = patrimonio[0] if patrimonio else {}
    pat_attuale = ultimo_p.get("patrimonio_totale", 0.0)
    pnl_eur = ultimo_p.get("pnl_eur", 0.0)
    pnl_pct = ultimo_p.get("pnl_pct", 0.0)
    btc_hold = ultimo_p.get("benchmark_btc_eur", 0.0)

    # 2. Conteggio azioni recenti (ultimi 100 record)
    recenti = ordini[:100]
    n_compra = sum(1 for r in recenti if str(r.get("Azione", "")).upper() == "COMPRA")
    n_vendi = sum(1 for r in recenti if str(r.get("Azione", "")).upper() == "VENDI")
    n_attendi = sum(1 for r in recenti if str(r.get("Azione", "")).upper() == "ATTENDI")

    riepilogo_dati = f"""
    Data report: {datetime.now().strftime('%d/%m/%Y %H:%M')}
    Snapshot patrimonio raccolti: {len(patrimonio)} (dal {primo_p.get('timestamp', 'N/D')} al {ultimo_p.get('timestamp', 'N/D')})
    Patrimonio attuale: €{pat_attuale:.2f}
    P&L rispetto al riferimento: {pnl_eur:+.2f}€ ({pnl_pct:+.2f}%)
    Benchmark Buy & Hold BTC: €{btc_hold:.2f}
    Ultime {len(recenti)} decisioni Analista -> COMPRA: {n_compra}, VENDI: {n_vendi}, ATTENDI: {n_attendi}
    Operazioni attive recenti: {[r for r in recenti if str(r.get('Azione', '')).upper() in ('COMPRA', 'VENDI')][:10]}
    """

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    prompt = f"""
    Sei il revisore quantitativo senior del bot WealthAI (Kraken EUR, timeframe 1h).
    Analizza questi dati reali aggiornati e scrivi un breve report in italiano chiaro per il proprietario:
    1. **Stato generale:** sta guadagnando, tenendo o sottoperformando BTC?
    2. **Disciplina del bot:** il rapporto tra COMPRA, VENDI e ATTENDI è sano?
    3. **Consiglio pratico:** lascia tutto così o c'è un parametro da rivedere? (Massimo 6-8 righe totali, tono diretto e concreto).

    Dati reali:
    {riepilogo_dati}
    """

    risposta = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
    )

    report = {
        "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "patrimonio_eur": pat_attuale,
        "pnl_eur": pnl_eur,
        "pnl_pct": pnl_pct,
        "benchmark_btc_eur": btc_hold,
        "testo_analisi": risposta.text.strip(),
    }

    with open(FILE_REPORT_AI, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("[REVISORE] Report AI automatico salvato in report_analisi_ai.json")


if __name__ == "__main__":
    genera_report_automatico()
