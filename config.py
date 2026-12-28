import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
KRAKEN_API_KEY = os.getenv("KRAKEN_API_KEY")
KRAKEN_SECRET_KEY = os.getenv("KRAKEN_SECRET_KEY")
USA_TESTNET = False  # Kraken opera in reale con il tuo saldo

# Watchlist principale su Kraken in EUR
WATCHLIST_CRYPTO = [
    "BTC/EUR",   # Bitcoin
    "ETH/EUR",   # Ethereum
    "SOL/EUR",   # Solana
    "XRP/EUR",   # Ripple
]
CRYPTO_PRINCIPALI = WATCHLIST_CRYPTO

SIMBOLO = "BTC/EUR"
TIMEFRAME = "1h"
VALUTA_QUOTE = "EUR"

# Parametri calibrati sul capitale reale (~40,68 EUR)
CAPITALE_OPERATIVO_EUR = 40.0
STOP_EMERGENZA_EUR = 32.0         # Kill-Switch: ferma tutto se il capitale totale scende sotto 32 EUR
SOGLIA_TESORIERE_EUR = 45.0       # Registra un profitto appena superi i 45 EUR liquidi
QUOTA_PER_OPERAZIONE = 0.50       # Investe max il 50% (~20 EUR) per singola operazione
INTERVALLO_CONTROLLO_SEC = 180    # 1 controllo ogni 3 minuti
MAX_CHIAMATE_AI_GIORNO = 240
