import json
import os
from datetime import date
import ccxt
import pandas as pd
import pandas_ta as ta
from google import genai
from pydantic import BaseModel, Field
import config

client = genai.Client(api_key=config.GEMINI_API_KEY)
FILE_QUOTA_AI = "quota_ai_giornaliera.json"


def controlla_e_registra_quota_ai():
    oggi = str(date.today())
    limite_giornaliero = getattr(config, "MAX_CHIAMATE_AI_GIORNO", 240)
    dati = {"data": oggi, "chiamate": 0}

    if os.path.exists(FILE_QUOTA_AI):
        try:
            with open(FILE_QUOTA_AI, "r", encoding="utf-8") as f:
                salvati = json.load(f)
            if salvati.get("data") == oggi:
                dati = salvati
        except Exception:
            pass

    if dati["chiamate"] >= limite_giornaliero:
        raise RuntimeError(
            f"Limite giornaliero di sicurezza AI raggiunto ({dati['chiamate']}/{limite_giornaliero})."
        )

    dati["chiamate"] += 1
    try:
        with open(FILE_QUOTA_AI, "w", encoding="utf-8") as f:
            json.dump(dati, f)
    except Exception:
        pass


class OperazioneSingola(BaseModel):
    simbolo: str = Field(description="Coppia esatta es. 'BTC/EUR'")
    azione: str = Field(description="Esattamente 'COMPRA', 'VENDI' o 'ATTENDI'")
    prezzo_attuale: float = Field(description="Prezzo attuale di riferimento in EUR")
    stop_loss: float = Field(description="Prezzo di uscita di sicurezza (2.0%-2.5% sotto il prezzo)")
    take_profit: float = Field(description="Prezzo obiettivo di guadagno (3.5%-4.5% sopra il prezzo)")
    fiducia: int = Field(description="Livello di sicurezza da 1 a 100")
    spiegazione_semplice: str = Field(description="Spiegazione chiara in italiano semplice (max 2 righe)")


class PianoMercato(BaseModel):
    riassunto_mercato: str = Field(description="Panoramica chiara e sintetica del mercato attuale in italiano")
    operazioni: list[OperazioneSingola] = Field(description="Lista delle decisioni per ciascuna criptovaluta analizzata")


def scarica_dati(simbolo: str, timeframe: str = None, limite: int = 100) -> pd.DataFrame:
    tf = timeframe or config.TIMEFRAME
    exchange = ccxt.kraken({'enableRateLimit': True})

    ohlcv = exchange.fetch_ohlcv(simbolo, timeframe=tf, limit=limite)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    df['RSI_14'] = ta.rsi(df['close'], length=14)
    df['SMA_20'] = ta.sma(df['close'], length=20)
    bb = ta.bbands(df['close'], length=20, std=2)
    if bb is not None and not bb.empty:
        df = pd.concat([df, bb], axis=1)

    return df


def _estrai_bollinger(df: pd.DataFrame, riga: pd.Series) -> tuple[float, float]:
    col_bbl = [c for c in df.columns if c.startswith('BBL_')]
    col_bbu = [c for c in df.columns if c.startswith('BBU_')]
    bbl = float(riga[col_bbl[0]]) if col_bbl and pd.notna(riga[col_bbl[0]]) else float(riga['close'] * 0.98)
    bbu = float(riga[col_bbu[0]]) if col_bbu and pd.notna(riga[col_bbu[0]]) else float(riga['close'] * 1.02)
    return bbl, bbu


def scansiona_tutto_il_mercato(lista_simboli: list[str], timeframe: str = None) -> tuple[pd.DataFrame, str]:
    tf = timeframe or config.TIMEFRAME
    righe = []
    riassunto_testuale = []

    for simbolo in lista_simboli:
        try:
            df = scarica_dati(simbolo, tf, limite=30)
            ultimo = df.iloc[-1]
            primo = df.iloc[0]
            prezzo = float(ultimo['close'])
            var_pct = ((prezzo - float(primo['close'])) / float(primo['close'])) * 100
            rsi = float(ultimo['RSI_14']) if pd.notna(ultimo['RSI_14']) else 50.0
            sma = float(ultimo['SMA_20']) if pd.notna(ultimo['SMA_20']) else prezzo

            if rsi < 32:
                situazione = "🟢 Ipervenduto (Possibile rimbalzo)"
            elif rsi > 72:
                situazione = "🔴 Ipercomprato (Possibile uscita)"
            elif prezzo > sma:
                situazione = "📈 Sopra media (Trend positivo)"
            else:
                situazione = "⏸️ Fase laterale / debole"

            nome = simbolo.replace("/EUR", "")
            righe.append({
                "Coppia": simbolo,
                "Criptovaluta": nome,
                "Prezzo (€)": prezzo,
                "Andamento %": var_pct,
                "RSI": round(rsi, 1),
                "Situazione": situazione
            })
            riassunto_testuale.append(
                f"- {nome} ({simbolo}): prezzo €{prezzo:,.2f}, variazione {var_pct:+.2f}%, RSI={rsi:.1f}, stato: {situazione}"
            )
        except Exception as e:
            riassunto_testuale.append(f"- {simbolo}: errore lettura dati ({e})")

    return pd.DataFrame(righe), "\n".join(riassunto_testuale)


def analizza_tutto_e_decidi(
    lista_simboli: list[str],
    portafoglio_attuale: dict,
    timeframe: str = None
) -> dict:
    tf = timeframe or config.TIMEFRAME
    dettagli_mercato = []

    for simbolo in lista_simboli:
        try:
            df = scarica_dati(simbolo, tf, limite=100)
            ultimo = df.iloc[-1]
            precedente = df.iloc[-2]
            bbl, bbu = _estrai_bollinger(df, ultimo)
            rsi = float(ultimo['RSI_14']) if pd.notna(ultimo['RSI_14']) else 50.0
            sma = float(ultimo['SMA_20']) if pd.notna(ultimo['SMA_20']) else float(ultimo['close'])
            prezzo = float(ultimo['close'])
            var_candela = ((prezzo - float(precedente['close'])) / float(precedente['close'])) * 100
            dist_sma = ((prezzo - sma) / sma) * 100

            dettagli_mercato.append(
                f"Asset: {simbolo} | Prezzo: {prezzo:.4f} EUR (Var candela: {var_candela:+.2f}%) | "
                f"RSI(14): {rsi:.2f} | SMA(20): {sma:.4f} (Dist: {dist_sma:+.2f}%) | "
                f"BB_Inf: {bbl:.4f} | BB_Sup: {bbu:.4f}"
            )
        except Exception as e:
            dettagli_mercato.append(f"Asset: {simbolo} | Errore dati: {e}")

    controlla_e_registra_quota_ai()

    prompt = f"""
    Sei un gestore quantitativo estremamente disciplinato (Timeframe {tf}, mercato spot EUR su Kraken).
    La tua PRIORITÀ ASSOLUTA è PROTEGGERE IL CAPITALE ed evitare perdite dovute a commissioni,
    spread e falsi segnali. Fare poche operazioni di alta qualità è molto meglio che operare spesso.

    Portafoglio attuale: {json.dumps(portafoglio_attuale, ensure_ascii=False)}

    Regole operative rigorose:
    1. L'azione di DEFAULT è 'ATTENDI'. Se il mercato è laterale o ambiguo, NON operare.
    2. Scegli 'COMPRA' SOLO se la moneta NON è già in portafoglio E rispetta una di queste condizioni forti:
       - Ipervenduto con tenuta: RSI < 32, prezzo vicino o sotto BB_Inf, ma la candela attuale NON è in crollo (variazione >= 0%).
       - Rottura confermata: prezzo sopra SMA_20 con RSI tra 50 e 60 e candela positiva chiara (variazione > +0.3%).
       Non assegnare 'COMPRA' se la tua fiducia è inferiore a 75.
    3. Scegli 'VENDI' se la moneta è già in portafoglio E mostra chiaro ipercomprato (RSI > 72) oppure forte inversione ribassista sotto BB_Inf/SMA_20 (non vendere per piccole oscillazioni).
    4. Imposta sempre stop_loss tra 2.0% e 2.5% sotto il prezzo attuale (per evitare falsi stop dovuti al rumore) e take_profit tra 3.5% e 4.5% sopra il prezzo attuale (per coprire abbondantemente le commissioni Kraken).
    5. Scrivi spiegazioni chiare in italiano semplice (massimo 2 righe).

    Dati tecnici rilevati:
    {chr(10).join(dettagli_mercato)}
    """

    risposta = client.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": PianoMercato,
        },
    )

    piano = PianoMercato.model_validate_json(risposta.text)
    return piano.model_dump()


def chiedi_all_assistente(domanda: str, contesto_mercato: str, monete_possedute: list) -> str:
    controlla_e_registra_quota_ai()

    prompt = f"""
    Sei l'assistente finanziario personale dell'utente dentro la sua dashboard crypto (exchange Kraken, valuta EUR).
    Rispondi in italiano chiaro, amichevole e sintetico (massimo 5-6 righe), basandoti sui dati reali forniti.
    Ricorda sempre la prudenza e non promettere mai guadagni garantiti.

    Situazione attuale delle criptovalute principali:
    {contesto_mercato}

    Monete attualmente possedute nel portafoglio Kraken dell'utente:
    {json.dumps(monete_possedute, ensure_ascii=False)}

    Domanda dell'utente:
    {domanda}
    """

    risposta = client.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt,
    )
    return risposta.text.strip()


def esegui_analisi() -> dict:
    simbolo_default = getattr(config, "SIMBOLO", config.CRYPTO_PRINCIPALI[0])
    piano = analizza_tutto_e_decidi([simbolo_default], {}, config.TIMEFRAME)
    op = piano["operazioni"][0]
    return {
        "azione": op["azione"],
        "prezzo_ingresso": op["prezzo_attuale"],
        "stop_loss": op["stop_loss"],
        "take_profit": op["take_profit"],
        "confidenza": op["fiducia"],
        "motivazione": op["spiegazione_semplice"],
    }
