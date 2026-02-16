from livekit.plugins import deepgram, anthropic, silero
from shared.config import settings


def get_stt():
    """Deepgram STT (Nova-2) - English"""
    return deepgram.STT(
        model="nova-2",
        language="en",
        smart_format=True,
        api_key=settings.deepgram_api_key,
    )


def get_llm():
    """Anthropic Claude - ottimizzato per risposte vocali italiane"""
    return anthropic.LLM(
        model="claude-sonnet-4-5-20250929",
        temperature=0.7,
        max_tokens=150,
        api_key=settings.anthropic_api_key,
    )


def get_tts():
    return deepgram.TTS(model="aura-asteria-en", api_key=settings.deepgram_api_key)


def get_vad():
    return silero.VAD.load()