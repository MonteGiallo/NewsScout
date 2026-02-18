"""
Filler phrase management for voice pipeline.

Inject short filler phrases while slow tool calls execute to mask latency.
Random selection with last-used tracking to avoid repeating the same phrase twice.
"""
import random

# Frasi filler per lingua: brevi, naturali, da pronunciare in ~1 secondo
FILLER_PHRASES: dict[str, list[str]] = {
    "en": [
        "Let me search for that...",
        "One moment...",
        "Checking the latest news...",
        "Looking into it...",
    ],
    "it": [
        "Cerco le ultime notizie...",
        "Un momento...",
        "Sto analizzando...",
        "Fammi controllare...",
    ],
}

# Tracciamo l'ultima frase usata per lingua per evitare ripetizioni consecutive
_last_filler: dict[str, str] = {}


def get_filler(language: str = "en") -> str:
    """Return a random filler phrase, avoiding the last used one.

    Args:
        language: ISO 639-1 language code ("en" or "it"). Falls back to "en".

    Returns:
        A filler phrase string suitable for text-to-speech injection.
    """
    phrases = FILLER_PHRASES.get(language, FILLER_PHRASES["en"])
    last = _last_filler.get(language)

    # Escludi l'ultima frase usata; se rimane una sola opzione, usala comunque
    candidates = [p for p in phrases if p != last] or phrases

    chosen = random.choice(candidates)
    _last_filler[language] = chosen
    return chosen
