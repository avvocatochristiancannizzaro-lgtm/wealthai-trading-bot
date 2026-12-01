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


# --- CONTROLLO QUOTA GRATUITA GOOGLE AI STUDIO ---
def controlla_e_registra_quota_ai():
    """Impedisce di superare il limite giornaliero gratuito delle API di Google."""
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
            f"Limite giornaliero di sicurezza AI raggiunto ({dati['chiamate']}/{limite_giornaliero}). "
            "Il bot riprenderà automaticamente domani a mezzanotte senza costi."
        )

    dati["chiamate"] += 1
    try:
        with open(FILE_QUOTA_AI, "w", encoding="utf-8") as f:
            json.dump(dati, f)
    except Exception:
        pass


# --- SCHEMI STRUTTURATI PER L'INTELLIGENZA ARTIFICIALE ---
class OperazioneSingola(BaseModel):
    simbolo: str = Field(description="Coppia esatta es. 'BTC/USDT'")
    azione: str = Field(description="Esattamente 'COMPRA', 'VENDI' o 'ATTENDI'")
    prezzo_attuale: float = Field(description="Prezzo attuale di riferimento")
    stop_loss: float = Field(description="Prezzo di uscita di sicurezza (1.2%-1.5% sotto il prezzo)")
    take_profit: float = Field(description="Prezzo obiettivo di guadagno (1.5%-2.2% sopra il prezzo)")
    fiducia: int = Field(description="Livello di sicurezza da 1 a 100")
    spiegazione_semplice: str = Field(description="Spiegazione chiara in italiano semplice (max 2 righe)")


class PianoMercato(BaseModel):
    riassunto_mercato: str = Field(description="Panoramica chiara e sintetica del mercato attuale in italiano")
    operazioni: list[OperazioneSingola] = Field(description="Lista delle decisioni per ciascuna criptovaluta analizzata")


# --- SCARICAMENTO DATI E CALCOLO INDICATORI ---
def scarica_dati(simbolo: str, timeframe: str = None, limite: int = 100) -> pd.DataFrame:
    tf = timeframe or config.TIMEFRAME
    exchange = ccxt.binance({'enableRateLimit': True})
    if config.USA_TESTNET:
        exchange.set_sandbox_mode(True)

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


# --- SCANSIONE VELOCE SENZA CONSUMARE CHIAMATE AI ---
def scansiona_tutto_il_mercato(lista_simboli: list[str], timeframe: str = None) -> tuple[pd.DataFrame, str]:
    """Calcola prezzi, variazioni e stato tecnico localmente senza usare quota Gemini."""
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

            if rsi < 42:
                situazione = "🟢 Prezzo scontato (Opportunità)"
            elif rsi > 68:
                situazione = "🔴 Prezzo alto (Ipercomprato)"
            elif prezzo > sma:
                situazione = "📈 Trend positivo"
            else:
                situazione = "⏸️ Fase laterale"

            nome = simbolo.replace("/USDT", "")
            righe.append({
                "Coppia": simbolo,
                "Criptovaluta": nome,
                "Prezzo ($)": prezzo,
                "Andamento %": var_pct,
                "RSI": round(rsi, 1),
                "Situazione": situazione
            })
            riassunto_testuale.append(
                f"- {nome} ({simbolo}): prezzo ${prezzo:,.2f}, variazione {var_pct:+.2f}%, RSI={rsi:.1f}, stato: {situazione}"
            )
        except Exception as e:
            riassunto_testuale.append(f"- {simbolo}: errore lettura dati ({e})")

    return pd.DataFrame(righe), "\n".join(riassunto_testuale)


# --- ANALISI MULTI-ASSET CON GEMINI (PROFILO DINAMICO E REATTIVO) ---
def analizza_tutto_e_decidi(
    lista_simboli: list[str],
    portafoglio_attuale: dict,
    timeframe: str = None
) -> dict:
    tf = timeframe or config.TIMEFRAME
    # Estende l'analisi a tutta la watchlist configurata se disponibile
    simboli_da_analizzare = getattr(config, "WATCHLIST_CRYPTO", lista_simboli)
    dettagli_mercato = []

    for simbolo in simboli_da_analizzare:
        try:
            df = scarica_dati(simbolo, tf, limite=100)
            ultimo = df.iloc[-1]
            precedente = df.iloc[-2]
            bbl, bbu = _estrai_bollinger(df, ultimo)
            rsi = float(ultimo['RSI_14']) if pd.notna(ultimo['RSI_14']) else 50.0
            sma = float(ultimo['SMA_20']) if pd.notna(ultimo['SMA_20']) else float(ultimo['close'])
            var_candela = ((float(ultimo['close']) - float(precedente['close'])) / float(precedente['close'])) * 100

            dettagli_mercato.append(
                f"Asset: {simbolo} | Prezzo: {ultimo['close']:.4f} (Var ultima candela: {var_candela:+.2f}%) | "
                f"RSI(14): {rsi:.2f} | SMA(20): {sma:.4f} | BB_Inf: {bbl:.4f} | BB_Sup: {bbu:.4f}"
            )
        except Exception as e:
            dettagli_mercato.append(f"Asset: {simbolo} | Errore dati: {e}")

    controlla_e_registra_quota_ai()

    prompt = f"""
    Sei un trader quantitativo attivo e dinamico (Timeframe {tf}). Il tuo obiettivo è cogliere le buone
    opportunità di breve periodo su tutto il paniere crypto mantenendo sempre la protezione tramite Stop-Loss e Take-Profit.

    Portafoglio attuale: {json.dumps(portafoglio_attuale, ensure_ascii=False)}

    Regole operative bilanciate:
    1. Scegli 'COMPRA' quando una moneta NON è già in portafoglio e presenta una di queste due condizioni:
       - Ritracciamento/Prezzo scontato: RSI < 44 oppure prezzo vicino/sotto la banda inferiore BB_Inf con accenno di tenuta.
       - Slancio rialzista sano: prezzo sopra SMA_20 (o in risalita dall'ultima candela) con RSI compreso tra 45 e 62 (non ancora in ipercomprato).
       Non essere eccessivamente passivo: se ci sono segnali tecnici validi su 1 o 2 monete, cogli l'opportunità.
    2. Scegli 'VENDI' se la moneta è già in portafoglio e mostra ipercomprato (RSI > 68) o chiara inversione ribassista sotto SMA_20.
    3. Scegli 'ATTENDI' solo se la moneta è in ipercomprato (RSI > 64 senza averla in portafoglio) oppure completamente piatta senza direzione.
    4. Imposta sempre stop_loss tra 1.2% e 1.5% sotto il prezzo attuale, e take_profit tra 1.5% e 2.2% sopra il prezzo attuale (target rapidi adatti al timeframe {tf}).
    5. Scrivi spiegazioni chiare in italiano semplice, comprensibili anche a chi non è esperto.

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


# --- ASSISTENTE CHAT PER LA DASHBOARD ---
def chiedi_all_assistente(domanda: str, contesto_mercato: str, monete_possedute: list) -> str:
    controlla_e_registra_quota_ai()

    prompt = f"""
    Sei l'assistente finanziario personale dell'utente dentro la sua dashboard crypto.
    Rispondi in italiano chiaro, amichevole e sintetico (massimo 5-6 righe), basandoti sui dati reali forniti.
    Ricorda sempre la prudenza e non promettere mai guadagni garantiti.

    Situazione attuale delle criptovalute principali:
    {contesto_mercato}

    Monete attualmente possedute nel portafoglio Binance dell'utente:
    {json.dumps(monete_possedute, ensure_ascii=False)}

    Domanda dell'utente:
    {domanda}
    """

    risposta = client.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt,
    )
    return risposta.text.strip()


# --- COMPATIBILITÀ CON EVENTUALI SCRIPT SINGOLI ---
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