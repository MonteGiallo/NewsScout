"""Configurazione ambiente per il bot Telegram.

Legge TELEGRAM_BOT_TOKEN direttamente da os.environ (dopo load_dotenv)
e valida che sia presente prima di avviare il bot.

Perché non importo da config/settings.py?
settings.py carica i valori a import-time e li "congela" come variabili
di modulo. Se un test imposta os.environ DOPO che settings.py è stato
importato, il valore resta None. Leggendo direttamente da os.environ
il config è autonomo e testabile.
"""

import os

from dotenv import load_dotenv

# Idempotente: se load_dotenv è già stato chiamato altrove, non fa danni
load_dotenv()

TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError(
        "TELEGRAM_BOT_TOKEN non trovato. "
        "Aggiungi TELEGRAM_BOT_TOKEN al file .env "
        "(vedi .env.example per il formato)."
    )
