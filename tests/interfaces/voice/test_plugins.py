"""
Test per la defensive init dei plugin (interfaces/voice/plugins.py).

Verifica:
- Successo: la factory restituisce l'istanza del plugin
- Fallimento: la factory solleva RuntimeError con messaggio appropriato
- Modello LLM: get_llm() usa il modello corretto (claude-sonnet-4-5-20250929)
"""
import pytest
from unittest.mock import patch, MagicMock

from interfaces.voice.plugins import get_stt, get_llm, get_tts, get_vad


# --- STT ---

def test_get_stt_returns_instance_on_success():
    """get_stt() deve restituire l'istanza creata da deepgram.STT."""
    with patch("interfaces.voice.plugins.deepgram.STT") as mock_cls:
        mock_cls.return_value = MagicMock()
        result = get_stt()
        assert result is mock_cls.return_value


def test_get_stt_raises_runtime_error_on_failure():
    """Se deepgram.STT lancia un'eccezione, get_stt() deve sollevare RuntimeError."""
    with patch("interfaces.voice.plugins.deepgram.STT", side_effect=Exception("API key invalid")):
        with pytest.raises(RuntimeError) as exc_info:
            get_stt()
        assert "Failed to initialize Deepgram STT" in str(exc_info.value)


# --- LLM ---

def test_get_llm_returns_instance_on_success():
    """get_llm() deve restituire l'istanza creata da anthropic.LLM."""
    with patch("interfaces.voice.plugins.anthropic.LLM") as mock_cls:
        mock_cls.return_value = MagicMock()
        result = get_llm()
        assert result is mock_cls.return_value


def test_get_llm_uses_correct_model():
    """get_llm() deve usare il modello Sonnet corretto per la voce."""
    with patch("interfaces.voice.plugins.anthropic.LLM") as mock_cls:
        get_llm()
        call_kwargs = mock_cls.call_args[1]
        assert call_kwargs["model"] == "claude-sonnet-4-5-20250929"


def test_get_llm_raises_runtime_error_on_failure():
    """Se anthropic.LLM lancia un'eccezione, get_llm() deve sollevare RuntimeError."""
    with patch("interfaces.voice.plugins.anthropic.LLM", side_effect=Exception("Auth error")):
        with pytest.raises(RuntimeError) as exc_info:
            get_llm()
        assert "Failed to initialize Anthropic LLM" in str(exc_info.value)


# --- TTS ---

def test_get_tts_returns_instance_on_success():
    """get_tts() deve restituire l'istanza creata da deepgram.TTS."""
    with patch("interfaces.voice.plugins.deepgram.TTS") as mock_cls:
        mock_cls.return_value = MagicMock()
        result = get_tts()
        assert result is mock_cls.return_value


def test_get_tts_raises_runtime_error_on_failure():
    """Se deepgram.TTS lancia un'eccezione, get_tts() deve sollevare RuntimeError."""
    with patch("interfaces.voice.plugins.deepgram.TTS", side_effect=Exception("TTS unavailable")):
        with pytest.raises(RuntimeError) as exc_info:
            get_tts()
        assert "Failed to initialize Deepgram TTS" in str(exc_info.value)


# --- VAD ---

def test_get_vad_returns_instance_on_success():
    """get_vad() deve restituire l'istanza creata da silero.VAD.load()."""
    with patch("interfaces.voice.plugins.silero.VAD.load") as mock_load:
        mock_load.return_value = MagicMock()
        result = get_vad()
        assert result is mock_load.return_value


def test_get_vad_raises_runtime_error_on_failure():
    """Se silero.VAD.load() lancia un'eccezione, get_vad() deve sollevare RuntimeError."""
    with patch("interfaces.voice.plugins.silero.VAD.load", side_effect=Exception("Model not found")):
        with pytest.raises(RuntimeError) as exc_info:
            get_vad()
        assert "Failed to initialize Silero VAD" in str(exc_info.value)
