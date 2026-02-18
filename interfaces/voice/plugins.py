import logging

from livekit.plugins import deepgram, anthropic, silero
from shared.config import settings

logger = logging.getLogger(__name__)


def get_stt():
    """Deepgram STT (Nova-2) - English"""
    try:
        return deepgram.STT(
            model="nova-2",
            language="en",
            smart_format=True,
            api_key=settings.deepgram_api_key,
        )
    except Exception as e:
        logger.error("Failed to initialize Deepgram STT", extra={"error": str(e)})
        raise RuntimeError(f"Failed to initialize Deepgram STT: {e}") from e


def get_llm():
    """Anthropic Claude - voice LLM"""
    try:
        return anthropic.LLM(
            model="claude-sonnet-4-5-20250929",
            temperature=0.7,
            max_tokens=150,
            api_key=settings.anthropic_api_key,
        )
    except Exception as e:
        logger.error("Failed to initialize Anthropic LLM", extra={"error": str(e)})
        raise RuntimeError(f"Failed to initialize Anthropic LLM: {e}") from e


def get_tts():
    """Deepgram TTS (Aura Asteria) - English"""
    try:
        return deepgram.TTS(model="aura-asteria-en", api_key=settings.deepgram_api_key)
    except Exception as e:
        logger.error("Failed to initialize Deepgram TTS", extra={"error": str(e)})
        raise RuntimeError(f"Failed to initialize Deepgram TTS: {e}") from e


def get_vad():
    """Silero VAD - voice activity detection"""
    try:
        return silero.VAD.load()
    except Exception as e:
        logger.error("Failed to initialize Silero VAD", extra={"error": str(e)})
        raise RuntimeError(f"Failed to initialize Silero VAD: {e}") from e