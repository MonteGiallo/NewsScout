"""Fixtures per i test del bot Telegram.

IMPORTANTE: os.environ va impostato a livello di modulo (non in una fixture)
perché interfaces/telegram/config.py valida il token al momento dell'import.
conftest.py viene caricato da pytest PRIMA dei file test nella stessa
directory, quindi il token sarà disponibile quando test_bot.py importa bot.py.
"""

import os

# Token fake per i test — setdefault non sovrascrive un valore reale da .env
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "000000000:fake-test-token")
