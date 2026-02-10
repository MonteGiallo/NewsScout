# metadata
- **Task ID:** 01-livekit-integration-07
- **Date:** 2026-02-10
- **Dependencies:** Step 06 completato
- **Goal:** Production-ready documentation

# Context
Feature funzionante e testata, ma manca documentazione per onboarding/maintenance.

# Goal
Creare README completo, architecture docs, cleanup code.

# Key Files
- `README.md` - Update with voice setup
- `docs/architecture/voice-interface.md` - NEW: Architecture doc
- `CHANGELOG.md` - Document voice feature
- `interfaces/voice/` - Code cleanup

# Step-by-Step Instructions

## 1. Update Main README

Add sezione Voice Interface:
````markdown
# NewsScout

Multimodal AI news agent with voice and chat interfaces.

## Features
- 🔍 News search via NewsAPI
- 🗣️ Voice interface (LiveKit + Deepgram)
- 💬 Chat interface (Telegram) [Coming Soon]

## Quick Start

### Voice Interface
1. Setup credentials:
```bash
cp .env.example .env
# Edit .env: add LIVEKIT_URL, DEEPGRAM_API_KEY, ANTHROPIC_API_KEY
```

2. Install dependencies:
```bash
uv sync
```

3. Start voice worker:
```bash
uv run main.py voice dev
```

4. Test in Playground:
https://agents-playground.livekit.io/

## Commands
- `uv run main.py search "query"` - CLI news search
- `uv run main.py voice dev` - Start voice worker (dev mode)
- `uv run pytest` - Run tests

## Architecture
See [docs/architecture/voice-interface.md](docs/architecture/voice-interface.md)
````

## 2. Create Architecture Doc (`docs/architecture/voice-interface.md`)
````markdown
# Voice Interface Architecture

## Overview
Voice interface uses LiveKit Agents framework with adapter pattern to integrate NewsAgent.

## Flow
````
User (Playground/Phone) 
  ↓ Audio
LiveKit Cloud (WebRTC)
  ↓ WebSocket
Voice Worker (interfaces/voice/worker.py)
  ↓ 
[Deepgram STT] → [Anthropic LLM] → [Deepgram TTS]
             ↓
        NewsAgent Brain
             ↓
        NewsAPI Search
````

## Components

### `plugins.py`
Factory functions for AI components:
- `get_stt()` - Deepgram Nova-3 STT (Italian)
- `get_llm()` - Anthropic Claude Sonnet 4.5
- `get_tts()` - Deepgram Aura TTS (Italian)
- `get_vad()` - Silero VAD

### `worker.py`
- `entrypoint()` - LiveKit session handler
- `search_and_analyze_news()` - Tool adapter for NewsAgent

**Adapter Pattern:**
NewsAgent uses Anthropic SDK directly. Worker wraps `fetch_news()` as `@function_tool` for LiveKit compatibility.

## Key Decisions

### Why Adapter Pattern?
NewsAgent has custom agentic loop incompatible with LiveKit Agent interface. Adapter preserves existing logic while enabling voice.

### Why Italian-Only?
Multimodal voice requires consistent language across STT/LLM/TTS. English support requires separate configuration.

### Why Deepgram?
- Low latency (< 300ms)
- High-quality Italian voices
- LiveKit plugin maintained

## Testing Strategy
- Unit tests: Plugin initialization, error handling
- Integration tests: Worker flow, tool calls
- Manual tests: Voice quality in Playground

## Deployment
Worker runs on LiveKit Cloud with auto-scaling. See deployment guide [TBD].

## Known Limitations
- Italian only (configurable via env)
- No multi-turn context (articles list not passed)
- No session persistence
````

## 3. Update CHANGELOG
````markdown
# Changelog

## [Unreleased]

### Added
- Voice interface using LiveKit Agents framework
  - Italian STT/TTS via Deepgram
  - LLM reasoning via Anthropic Claude
  - News search integration
- Comprehensive test suite for voice components
- Structured logging with error handling
- CLI command: `main.py voice`

### Changed
- `main.py` converted to multi-command CLI (Typer)
  - Old: `python main.py "query"`
  - New: `python main.py search "query"`

### Fixed
- VAD loading (async → sync in SDK 1.4.1)
- Typer/LiveKit argument conflict

## [0.1.0] - 2026-02-05
Initial release with NewsAgent and CLI search.
````

## 4. Code Cleanup

### Remove TODO comments
````bash
# Find and resolve TODOs
grep -r "TODO" interfaces/voice/
````

### Format code
````bash
uv run black interfaces/voice/
uv run isort interfaces/voice/
````

### Type hints audit
Ensure all functions have type hints:
````python
def get_stt() -> deepgram.STT:
    ...

async def entrypoint(ctx: JobContext) -> None:
    ...
````

## 5. Add Troubleshooting Guide

In `docs/troubleshooting.md`:
````markdown
# Troubleshooting

## Voice Worker Won't Start

**Symptom:** `TypeError: object VAD can't be used in 'await'`
**Cause:** SDK version mismatch
**Fix:** Ensure `get_vad()` is NOT async

**Symptom:** "Missing command" when running `main.py voice`
**Cause:** Typer config issue
**Fix:** Verify `context_settings` in `@app.command()`

## Agent Speaks Wrong Language

**Symptom:** Responds in English despite Italian config
**Cause:** Language not forced in all components
**Fix:** Check `language="it"` in get_stt(), get_llm(), get_tts()

## No Audio Response

**Symptom:** Agent receives text, doesn't speak
**Cause:** TTS plugin initialization failed
**Fix:** Check logs for TTS errors, verify DEEPGRAM_API_KEY
````

# Verification

## Documentation Quality Checklist
- ✅ README has quick start (< 5 min to first run)
- ✅ Architecture doc explains key decisions
- ✅ CHANGELOG lists breaking changes
- ✅ Troubleshooting covers common issues
- ✅ Code has no TODOs or dead code
- ✅ All functions have docstrings + type hints

## Onboarding Test
Ask someone unfamiliar with project to:
1. Clone repo
2. Follow README
3. Get voice agent running

Time should be < 15 minutes.

# Critical Rules
- README = quick start, not comprehensive guide
- Architecture doc = decisions, not implementation details
- Keep docs in sync with code (update both together)
- Use diagrams for complex flows
- Link to external docs (LiveKit, Deepgram) for details