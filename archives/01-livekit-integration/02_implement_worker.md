# metadata

- **Task ID:** 01-livekit-integration-02
- **Date:** 2026-02-09
- **Author:** Gemini

# Context

- **Link to Parent:** [01_setup_infrastructure.md](./01_setup_infrastructure.md)

# Architecture Notes

**NewsAgent Incompatibility:**
`agent/agent.py` implementa `NewsAgent` usando Anthropic SDK direttamente con loop agentico custom. NON è compatibile con `livekit.agents.Agent` interface.

**Solution:** Adapter Pattern
- Wrappare `NewsAgent.fetch_news()` come LiveKit `@function_tool`
- LiveKit Agent chiama il tool → NewsAgent esegue ricerca → risultati tornano al voice pipeline

# Assumptions
- Step 01 completato (dependencies installate, files creati)
- `agent/agent.py` esiste ed esporta classe `NewsAgent`
- `config/settings.py` contiene variabili per LIVEKIT_URL, DEEPGRAM_API_KEY, ANTHROPIC_API_KEY

# Goal

- Implement the core logic for the LiveKit voice worker in `worker.py`, connecting it to the `NewsAgent`.

# Key Files

- `interfaces/voice/worker.py`
- `interfaces/voice/plugins.py`
- `agent/agent.py`
- `config/settings.py`

# Step-by-Step Instructions

## 1. Configure AI Plugins (`plugins.py`)

Crea funzioni che inizializzano STT, LLM, TTS, VAD usando credenziali da `settings.py`:
```python
from livekit.plugins import deepgram, anthropic, silero
from config.settings import settings

def get_stt():
    """Deepgram STT (Nova-3)"""
    return deepgram.STT(
        model="nova-3",
        language="multi",
        api_key=settings.DEEPGRAM_API_KEY
    )

def get_llm():
    """Anthropic Claude for voice reasoning"""
    return anthropic.LLM(
        model="claude-3-5-sonnet-20241022",
        api_key=settings.ANTHROPIC_API_KEY
    )

def get_tts():
    """Deepgram TTS (Aura)"""
    return deepgram.TTS(
        model="aura-asteria-en",
        api_key=settings.DEEPGRAM_API_KEY
    )

async def get_vad():
    """Silero Voice Activity Detection"""
    return await silero.VAD.load()
```

**Regole:**
- API keys da `settings`, mai hardcoded
- Ogni funzione ritorna plugin configurato

---

## 2. Create NewsAgent Adapter (`worker.py`)

LiveKit Agent richiede `@function_tool` per capabilities. NewsAgent usa API diversa → serve adapter.
```python
from livekit.agents import (
    Agent,
    AgentSession,
    AgentServer,
    JobContext,
    RunContext,
    cli,
    function_tool
)
from agent.agent import NewsAgent
from config.settings import settings
from .plugins import get_stt, get_llm, get_tts, get_vad

# Initialize NewsAgent brain
news_agent_brain = NewsAgent(api_key=settings.ANTHROPIC_API_KEY)

@function_tool
async def search_and_analyze_news(
    ctx: RunContext,
    query: str,
    max_results: int = 5
) -> str:
    """
    Search for news and provide analysis.
    
    Args:
        query: News topic to search (e.g., 'AI regulation')
        max_results: Maximum articles to analyze
    """
    result = news_agent_brain.fetch_news(
        user_query=query,
        model="claude-haiku-4-5-20251001"
    )
    
    return result["summary"]

server = AgentServer()

@server.rtc_session()
async def entrypoint(ctx: JobContext):
    """Voice session entrypoint"""
    await ctx.connect()
    
    vad = await get_vad()
    
    session = AgentSession(
        stt=get_stt(),
        llm=get_llm(),
        tts=get_tts(),
        vad=vad,
    )
    
    # Agent con news search capability
    agent = Agent(
        instructions=(
            "You are a news assistant. When users ask about news topics, "
            "use the search_and_analyze_news tool to find and analyze articles."
        ),
        tools=[search_and_analyze_news]
    )
    
    await session.start(agent=agent, room=ctx.room)

async def start_worker():
    """Public interface per CLI"""
    await cli.run_app(
        worker_options=server.create_worker_options()
    )
```

**Pattern spiegato:**
1. `@function_tool` wrappa `NewsAgent.fetch_news()`
2. LiveKit Agent riceve tool come capability
3. User parla → STT → LLM decide se chiamare tool → NewsAgent esegue → TTS risponde

---

## 3. Verification

**Import test:**
```bash
uv run python -c "from interfaces.voice.worker import start_worker; print('✅')"
```

**Console mode test:**
```bash
uv run python -m interfaces.voice.worker console
# Digita: "What's the latest on AI regulation?"
# Aspettati: Agent chiama search_and_analyze_news, ritorna summary
```

**Unit test (`tests/interfaces/test_worker.py`):**
```python
import pytest
from interfaces.voice.plugins import get_stt, get_llm, get_tts, get_vad

@pytest.mark.asyncio
async def test_plugins_init():
    stt = get_stt()
    llm = get_llm()
    tts = get_tts()
    vad = await get_vad()
    assert all([stt, llm, tts, vad])
```

# Verification

A dedicated test file for the worker should be created (e.g., `tests/interfaces/test_worker.py`). The test should verify:
```bash
# Example verification command (test to be created)
uv run pytest tests/interfaces/test_worker.py
```
The test should mock the LiveKit server and confirm that the `VoicePipelineAgent` is correctly initialized with the `NewsAgent` and all plugins.

# Interface Contract

## `plugins.py` exports:
```python
def get_stt() -> deepgram.STT
def get_llm() -> anthropic.LLM  
def get_tts() -> deepgram.TTS
def get_vad() -> silero.VAD
```

## `worker.py` exports:
```python
class VoiceWorker:
    async def start() -> None
```

# Critical Rules

- The `NewsAgent` MUST be integrated into the `VoicePipelineAgent` to ensure the voice assistant has access to all its tools and skills.
- All API keys and secrets must be loaded from the settings, not hardcoded.