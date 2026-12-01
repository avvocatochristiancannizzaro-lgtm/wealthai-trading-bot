import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
BINANCE_API_KEY = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET_KEY = os.getenv("BINANCE_SECRET_KEY")
USA_TESTNET = os.getenv("USA_TESTNET", "True").lower() == "true"

# Asset monitorati
CRYPTO_PRINCIPALI = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"]
ALTRE_CRYPTO = ["XRP/USDT", "LINK/USDT", "ADA/USDT", "DOGE/USDT", "PAXG/USDT"]
WATCHLIST_CRYPTO = CRYPTO_PRINCIPALI + ALTRE_CRYPTO

# Parametri operativi e gestione del rischio
TIMEFRAME = "15m"
CAPITALE_OPERATIVO_USDT = 100.0
STOP_EMERGENZA_USDT = 85.0
SOGLIA_TESORIERE_USDT = 110.0

# Protezione quota gratuita Google AI Studio
INTERVALLO_CONTROLLO_SEC = 300     # 1 ciclo ogni 5 minuti (max 288 cicli in 24 ore)
MAX_CHIAMATE_AI_GIORNO = 240       # Tetto di sicurezza giornaliero (reset a mezzanotte)