import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
KRAKEN_API_KEY = os.getenv("KRAKEN_API_KEY")
KRAKEN_SECRET_KEY = os.getenv("KRAKEN_SECRET_KEY")
USA_TESTNET = False  # Kraken opera in reale con il tuo saldo

# Watchlist ampliata su Kraken in EUR (8 coppie liquide)
WATCHLIST_CRYPTO = [
    "BTC/EUR",   # Bitcoin
    "ETH/EUR",   # Ethereum
    "SOL/EUR",   # Solana
    "XRP/EUR",   # Ripple
    "ADA/EUR",   # Cardano
    "LINK/EUR",  # Chainlink
    "DOT/EUR",   # Polkadot
    "AVAX/EUR",  # Avalanche
]
CRYPTO_PRINCIPALI = WATCHLIST_CRYPTO

SIMBOLO = "BTC/EUR"
TIMEFRAME = "1h"
VALUTA_QUOTE = "EUR"

# Parametri calibrati sul capitale attuale (~76,28 EUR)
CAPITALE_OPERATIVO_EUR = 76.0
STOP_EMERGENZA_EUR = 60.0         # Kill-Switch: ferma tutto se il capitale totale scende sotto 60 EUR
SOGLIA_TESORIERE_EUR = 85.0       # Registra un profitto appena superi gli 85 EUR liquidi
QUOTA_PER_OPERAZIONE = 0.25       # Investe max il 25% (~19 EUR) per singola operazione
INTERVALLO_CONTROLLO_SEC = 180    # 1 controllo ogni 3 minuti
MAX_CHIAMATE_AI_GIORNO = 240
