# metadata
- **Task ID:** 01-livekit-integration-04
- **Date:** 2026-02-10
- **Author:** AI Planning
- **Dependencies:** Step 03 completato, worker funzionante

# Context
Agent risponde in lingua sbagliata e con accento marcato. Deepgram TTS ha voci multilingua di alta qualità, ma richiede configurazione esplicita.

# Goal
Configurare voice agent per italiano, voce naturale, istruzioni ottimizzate per audio.

# Key Files
- `interfaces/voice/plugins.py` - TTS configuration
- `interfaces/voice/worker.py` - Agent instructions
- `config/settings.py` - Add VOICE_LANGUAGE setting

# Step-by-Step Instructions

## 1. Update TTS Configuration (`plugins.py`)

Deepgram Aura supporta voci italiane multilingua:
````python
def get_tts():
    """Deepgram TTS with Italian voice"""
    return deepgram.TTS(
        model="aura-asteria-it",  # Italian voice
        language="it",             # Force Italian output
        encoding="linear16",       # High quality
        sample_rate=24000,         # Clear audio
        api_key=settings.DEEPGRAM_API_KEY
    )
````

**Alternative voices da testare:**
- `aura-asteria-it` - Female, warm
- `aura-luna-it` - Female, professional  
- `aura-stella-it` - Female, energetic

Scegli in base a test audio.

## 2. Update STT Configuration (`plugins.py`)

Force Italian transcription:
````python
def get_stt():
    """Deepgram STT forced to Italian"""
    return deepgram.STT(
        model="nova-3",
        language="it",  # Changed from "multi"
        smart_format=True,  # Punctuation & capitalization
        api_key=settings.DEEPGRAM_API_KEY
    )
````

## 3. Update LLM Configuration (`plugins.py`)

Force Italian responses:
````python
def get_llm():
    """Anthropic Claude for Italian voice reasoning"""
    return anthropic.LLM(
        model="claude-sonnet-4-5-20250929",
        temperature=0.7,  # Slightly creative for natural voice
        max_tokens=150,   # Limit response length (voice)
        api_key=settings.ANTHROPIC_API_KEY
    )
````

## 4. Optimize Agent Instructions (`worker.py`)

Voice-specific instructions:
````python
agent = Agent(
    instructions=(
        "Sei un assistente vocale italiano per notizie. "
        "Regole critiche per l'audio:\n"
        "- Risposte BREVI (max 2-3 frasi)\n"
        "- NO URL mai (l'utente ascolta, non legge)\n"
        "- Usa linguaggio parlato naturale\n"
        "- Se trovi articoli, riassumi i punti chiave\n"
        "- Chiedi conferma prima di cercare ('Cerco notizie su X, corretto?')"
    ),
    tools=[search_and_analyze_news]
)
````

## 5. Add Configuration Setting (optional)

In `config/settings.py`, aggiungi:
````python
VOICE_LANGUAGE = os.getenv("VOICE_LANGUAGE", "it")
````

In `.env.example`:
````bash
VOICE_LANGUAGE=it  # Supported: it, en, es, fr, de
````

Usa in plugins:
````python
language=settings.VOICE_LANGUAGE
````

# Verification

## Manual Testing via Playground

1. Restart worker:
````bash
uv run main.py voice dev
````

2. Join room in Playground

3. Test phrases:
- "Ciao, come stai?" → Should respond in Italian
- "Cercami notizie sull'intelligenza artificiale" → Should search & summarize briefly
- "Dimmi di più" → Should elaborate without URLs

**Success Criteria:**
- ✅ Responds in fluent Italian
- ✅ Natural voice (no robotic accent)
- ✅ Concise responses (under 30 seconds audio)
- ✅ No URLs mentioned

## Voice Quality Comparison

Create test file `tests/manual/voice_quality_test.md`:
````markdown
# Voice Quality Tests

## Test 1: Italian Recognition
Input: "Buongiorno, mi puoi aiutare?"
Expected: Italian response, no language confusion

## Test 2: News Search
Input: "Cercami le ultime notizie sulla Formula 1"
Expected: Brief summary, 2-3 key points, no URLs

## Test 3: Follow-up
Input: "Dimmi di più sul primo articolo"
Expected: Graceful handling (not yet supported) or brief expansion
````

# Critical Rules
- Test EACH voice option (aura-asteria-it, aura-luna-it, aura-stella-it)
- Keep responses under 150 tokens (≈30 sec audio)
- Never output URLs in voice (user can't copy them)
- Force language in ALL components (STT, LLM, TTS)