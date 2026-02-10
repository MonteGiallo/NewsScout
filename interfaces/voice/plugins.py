from livekit.plugins import deepgram, anthropic, silero
from config.settings import (
    DEEPGRAM_API_KEY,
    ANTHROPIC_API_KEY,
    VOICE_LANGUAGE,
)


def get_stt():
    """Deepgram STT (Nova-2) - English"""
    return deepgram.STT(
        model="nova-2",
        language="en",
        smart_format=True,
        api_key=DEEPGRAM_API_KEY,
    )


def get_llm():
    """Anthropic Claude - ottimizzato per risposte vocali italiane"""
    return anthropic.LLM(
        model="claude-sonnet-4-5-20250929",
        temperature=0.7,    # Linguaggio naturale e vario (non robotico)
        max_tokens=150,     # ~30 secondi di audio parlato
        api_key=ANTHROPIC_API_KEY,
    )


def get_tts():
    return deepgram.TTS(model="aura-asteria-en", api_key=DEEPGRAM_API_KEY)


def get_vad():  # ✅ Sync function
    return silero.VAD.load()  # ✅ No await
