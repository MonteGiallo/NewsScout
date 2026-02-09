from livekit.plugins import deepgram, anthropic, silero
from config.settings import DEEPGRAM_API_KEY, ANTHROPIC_API_KEY


def get_stt():
    """Deepgram STT (Nova-3) - converte voce utente in testo"""
    return deepgram.STT(
        model="nova-3",
        language="multi",
        api_key=DEEPGRAM_API_KEY,
    )


def get_llm():
    """Anthropic Claude - ragionamento e decisioni"""
    return anthropic.LLM(
        model="claude-sonnet-4-5-20250929",
        api_key=ANTHROPIC_API_KEY,
    )


def get_tts():
    """Deepgram TTS (Aura) - converte testo in voce"""
    return deepgram.TTS(
        model="aura-asteria-en",
        api_key=DEEPGRAM_API_KEY,
    )


async def get_vad():
    """Silero VAD - rileva quando l'utente sta parlando"""
    return await silero.VAD.load()
