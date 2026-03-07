# NewsScout

![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

An AI-powered news agent that uses Claude's tool-use capability to autonomously search, synthesize, and deliver personalized news. Available via CLI, Telegram bot, and real-time voice interface.

## Features

- **Agentic loop** — Claude autonomously decides when to call search tools, processes results, and synthesizes conversational responses (up to 5 iterations)
- **Multi-interface** — CLI for quick queries, Telegram bot for ongoing interaction, LiveKit voice for real-time conversation
- **Dual-lane Telegram** — instant responses via Haiku + Tavily (Fast Lane), deep analysis via Sonnet (Slow Lane)
- **Proactive notifications** — Telegram bot monitors followed topics and notifies on new articles (every 30 min)
- **SQLite persistence** — stores users, followed topics, and seen articles to avoid duplicates
- **Production-ready** — rotating logs, automated DB backups, HTTP health check endpoint, graceful shutdown

## Architecture

```mermaid
flowchart TD
    CLI["CLI<br/>main.py search"]
    TG[Telegram Bot]
    VC["Voice<br/>LiveKit"]

    CLI --> NA
    TG --> FL
    TG --> SL
    VC --> STT

    FL["Fast Lane<br/>Haiku + Tavily · &lt;500ms"] --> TAV
    SL["Slow Lane<br/>Sonnet · /analyze"] --> NA

    STT["Deepgram STT"] --> vLLM["Claude Sonnet"] --> TTS["Deepgram TTS"]
    vLLM -->|function tool| NA

    subgraph core[AI Core]
        NA["NewsAgent<br/>agentic loop"]
        CA["Claude Haiku<br/>Anthropic SDK"]
        NA --> CA
    end

    CA -->|tool calls| NAPI[NewsAPI]
    CA -->|tool calls| TAV[Tavily]
```

**Agentic loop** (`agent/agent.py`): `NewsAgent` sends messages to Claude with tool definitions and loops until `end_turn` (max 5 iterations). Supports buffered (`fetch_news`) and streaming (`fetch_news_stream`) variants. System prompt and tool definitions use `cache_control: ephemeral` for prompt caching.

**Voice** (`interfaces/voice/`): Dual-agent pattern — LiveKit's `Agent` handles the audio session (STT → Sonnet LLM → TTS), while `NewsAgent` acts as the backend brain, exposed via a `@function_tool` and bridged with `asyncio.to_thread()`.

**Telegram lanes** (`interfaces/telegram/`): Fast Lane returns results in <500ms using Haiku + Tavily directly; Slow Lane runs deep Sonnet analysis as a background `asyncio.create_task` via `/analyze`.

## Tech Stack

| Layer | Technology |
|---|---|
| AI Engine | Anthropic SDK (Claude Haiku / Sonnet) |
| Voice | LiveKit Agents + Deepgram STT/TTS + Silero VAD |
| Telegram | aiogram |
| News Sources | NewsAPI, Tavily |
| Persistence | SQLite |
| Config | Pydantic Settings |
| Package Manager | uv |
| Infrastructure | aiohttp, APScheduler |

## Quick Start

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your API keys in .env
```

**Required keys:** `ANTHROPIC_API_KEY`, `NEWS_API_KEY`, `TAVILY_API_KEY`, `TELEGRAM_BOT_TOKEN`

**Voice-only keys:** `DEEPGRAM_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`

### 3. Run

```bash
# CLI — one-shot query
uv run main.py search "AI regulation in Europe"

# Telegram bot (polling mode)
uv run python -m interfaces.telegram.bot

# Voice agent (local dev via LiveKit)
uv run main.py voice dev
```

## Docker

The recommended way to run the Telegram bot in production.

```bash
docker compose up -d
```

Health check: `http://localhost:8080/health`

Data is persisted in the `newsscout-data` Docker volume (DB, logs, backups).

## Project Structure

```
agent/        → NewsAgent core, agentic loop, Pydantic models, tool registry
tools/        → Atomic API wrappers (NewsAPI, Tavily)
skills/       → Higher-level workflows (e.g., ArticleAnalyzer)
interfaces/   → Channel adapters: CLI, Telegram (aiogram), Voice (LiveKit)
memory/       → SQLite persistence layer (users, topics, seen articles)
shared/       → Cross-cutting infrastructure: config, logging, backup, health check
main.py       → Unified CLI entry point (Typer: search | voice)
```

## Development

```bash
# Run tests (excluding real API calls)
uv run pytest -k "not real_api"

# Run a single test file
uv run pytest tests/agent/test_agent.py

# Add a dependency
uv add package-name
```

> **Note:** `pytest` without `-k "not real_api"` will hit live Anthropic + NewsAPI endpoints and consume quota.

---

## Development Notes

This project was developed with AI-assisted coding (Claude by Anthropic) for pair programming, code review, and test generation. All code has been reviewed, tested, and is maintained by the author.
