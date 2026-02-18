"""
Test per il modulo filler (interfaces/voice/filler.py).

Verifica:
- Selezione per lingua (en/it)
- Fallback a inglese per lingue sconosciute
- Randomness: più chiamate producono frasi distinte
- Anti-repeat: non ripete la frase appena usata
"""
import pytest
import interfaces.voice.filler as filler_module
from interfaces.voice.filler import get_filler, FILLER_PHRASES


@pytest.fixture(autouse=True)
def reset_last_filler():
    """Resetta il tracking dell'ultima frase usata tra i test."""
    filler_module._last_filler.clear()
    yield
    filler_module._last_filler.clear()


def test_get_filler_en_returns_english_phrase():
    """get_filler("en") deve restituire una frase dalla lista inglese."""
    result = get_filler("en")
    assert result in FILLER_PHRASES["en"]


def test_get_filler_it_returns_italian_phrase():
    """get_filler("it") deve restituire una frase dalla lista italiana."""
    result = get_filler("it")
    assert result in FILLER_PHRASES["it"]


def test_get_filler_returns_nonempty_string():
    """Il risultato deve essere una stringa non vuota."""
    result = get_filler("en")
    assert isinstance(result, str)
    assert len(result) > 0


def test_get_filler_unknown_language_falls_back_to_english():
    """Una lingua sconosciuta deve fare fallback all'inglese."""
    result = get_filler("zh")
    assert result in FILLER_PHRASES["en"]


def test_get_filler_randomness():
    """10 chiamate devono produrre almeno 2 frasi distinte."""
    results = {get_filler("en") for _ in range(10)}
    assert len(results) >= 2, "10 chiamate hanno prodotto solo una frase — la randomness non funziona"


def test_get_filler_no_consecutive_repeats():
    """Chiamate consecutive non devono mai ripetere l'ultima frase usata."""
    previous = None
    for _ in range(20):
        current = get_filler("en")
        assert current != previous, f"Frase ripetuta consecutivamente: {current!r}"
        previous = current
