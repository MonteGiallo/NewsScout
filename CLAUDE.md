# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NewsScout is an AI-powered news aggregator that uses Claude's tool-use capability to search and summarize news. It implements an agentic loop where Claude autonomously decides when to call tools, processes results, and synthesizes conversational responses. Supports CLI, LiveKit voice, and Telegram interfaces.

## Working Directory Constraints

**CRITICAL**: Never read, reference, or suggest files from `~/archives/`. This directory contains deprecated/archived code and should be completely ignored during development. All active development happens in the repository root.

## Commands

```bash
# Install dependencies (ALWAYS use uv, never pip)
uv sync

# Run the CLI agent (search command)
uv run main.py search "your query here"

# Run LiveKit voice agent (local dev)
uv run main.py voice dev

# Run Telegram bot (polling mode, local dev)
uv run python -m interfaces.telegram.bot

# Run tests excluding real API calls (preferred)
uv run pytest -k "not real_api"

# Run a single test file
uv run pytest tests/agent/test_agent.py

# Run a specific test
uv run pytest tests/agent/test_agent.py::test_with_mock

# Run demo scripts
uv run examples/pipeline_demo.py

# Add a new dependency
uv add package-name
```

**Warning**: `pytest` without `-k "not real_api"` runs `test_with_real_api` which consumes Anthropic + NewsAPI quota.

## Docker Deployment

```bash
# Build and run (Docker Compose v2 plugin syntax — no hyphen)
docker compose up -d

# View logs
docker compose logs -f

# Stop
docker compose down

# Rebuild after code changes
docker compose up -d --build
```

**Container details:**
- Health check endpoint: `http://localhost:8080/health`
- Persistent data stored in Docker volume `newsscout-data`
- Container paths: DB at `/data/newsscout.db`, logs at `/data/logs/`, backups at `/data/backups/`
- Default command: `uv run python -m interfaces.telegram.bot`

## Operations

Comandi operativi per il sistema a due servizi (Telegram bot + LiveKit voice worker).

```bash
# Avvio (entrambi i servizi)
docker compose up -d

# Stop (entrambi i servizi, volumi preservati)
docker compose down

# Rebuild dopo modifiche al codice
docker compose up --build -d

# Log in tempo reale di un singolo servizio
docker compose logs -f newsscout          # Telegram bot
docker compose logs -f newsscout-voice    # Voice worker

# Reset completo (ATTENZIONE: cancella il volume dati — solo in dev)
docker compose down -v && docker compose up --build -d
```

**Stato atteso a regime:**
- `newsscout-bot`: `Up`, health check su `http://localhost:8080/health`
- `newsscout-voice`: `Up`, connesso a LiveKit Cloud (log: "waiting for room assignment" è normale)
- Volume `newsscout-data` condiviso: DB, log e backup persistono tra riavvii

## Architecture (Domain-Driven Design)

```
agent/     → Core NewsAgent class (agent.py), Pydantic models (models.py), system prompts (prompts.py),
             and centralized tool registry for the Telegram Fast Lane (tools_registry.py)
tools/     → Atomic external-facing functions (search_news_api, tavily_search)
skills/    → High-level workflows combining tools (e.g., ArticleAnalyzer)
interfaces/→ Channel adapters (CLI, voice via LiveKit, Telegram via aiogram)
memory/    → SQLite persistence layer (user_store.py: users, followed topics, seen articles)
shared/    → Production infrastructure (centralized config, logging, backup, health check)
config/    → Legacy settings module (prefer shared/config.py for new code)
plans/     → Feature-based directories with numbered implementation steps (e.g., full-dockerization/00-*.md)
main.py    → Single unified CLI entry point (Typer, two subcommands: search + voice)
```

### Agentic loop (agent/agent.py)

`NewsAgent` sends messages to Claude with a `search_news_api` tool definition, then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). System prompt and tool definitions use `cache_control: {"type": "ephemeral"}` for prompt caching. Default model: `claude-haiku-4-5-20251001`.

### Tools vs Skills

- **Tools** (`tools/`): Atomic, single-responsibility functions that interact with external APIs. The agent calls these directly via tool-use.
  - `search_news_api` (sync, via NewsAPI.org) — used by `NewsAgent`
  - `tavily_search.search_news` (async, via Tavily API) — uses lazy singleton `AsyncTavilyClient`, intended for the Telegram Fast Lane
- **Tool Registry** (`agent/tools_registry.py`): Centralized dispatcher for the Telegram Fast Lane. Defines `TAVILY_TOOL_SCHEMA` (the JSON schema exposed to Claude) and `execute_tool(tool_name, tool_input)` (async dispatcher that maps tool names to real functions). Separate from the hardcoded schema in `agent/agent.py` to avoid touching the core shared with the voice interface.
- **Prompts** (`agent/prompts.py`): System prompts for Telegram lanes. `ANALYSIS_SYSTEM_PROMPT` drives the Slow Lane (Sonnet) to produce structured Markdown reports with Key Points, Deep Dive, and Implications sections.
- **Skills** (`skills/`): Higher-level workflows that orchestrate tools and Claude calls. Example: `ArticleAnalyzer` takes an article and returns a structured `ArticleAnalysis` (Pydantic model with summary, sentiment, topics). Default model: `claude-haiku-4-5-20251001`.

### Voice interface (interfaces/voice/)

LiveKit-based real-time voice agent using a **dual-agent pattern**: the LiveKit `Agent` handles the voice session (STT/LLM/TTS), while `NewsAgent` serves as the backend "brain" for news search via a `@function_tool`. The voice `@function_tool` wraps the synchronous `NewsAgent.fetch_news()` with `asyncio.to_thread()` to bridge sync→async.

Audio pipeline configured in `plugins.py`: Deepgram Nova-2 (STT, English) → Claude Sonnet 4.5 (LLM) → Deepgram Aura Asteria (TTS, English), with Silero VAD. The `voice` Typer command passes extra args (e.g., `dev`, `start`) through to `livekit_cli.run_app()`.

### Telegram interface (interfaces/telegram/)

aiogram-based async bot implementing a **dual-lane architecture**:
- **Fast Lane** (Haiku): Instant responses for conversational queries using Tavily search (<500ms)
- **Slow Lane** (Sonnet): Deep analysis via `/analyze` command using background `asyncio.create_task`

Key components:
- `bot.py`: Entry point, scheduler setup (APScheduler), graceful shutdown handlers (SIGINT/SIGTERM)
- `handlers.py`: Command handlers (`/start`, `/follow`, `/unfollow`, `/list`, `/analyze`), catch-all text handler for fast lane. Includes `split_message()` for 4096-char Telegram limit chunking.
- `notifications.py`: Proactive topic notifications with APScheduler (30min interval), deduplication via `seen_news` table
- `config.py`: Legacy module reading `TELEGRAM_BOT_TOKEN` from `os.environ` for test isolation; prefer `shared.config.settings` in production code

### Production infrastructure (shared/)

- **`config.py`**: Pydantic-based settings with `.env` validation. Single source of truth for all configuration. Use `from shared.config import settings` instead of `config/settings.py` for new code.
- **`logging_config.py`**: Rotating file logger setup (`logs/newsscout.log`, 10MB max, 5 backups). Call `setup_logging()` at app startup.
- **`backup.py`**: Automated database backup with rotation (7-day retention). Scheduled daily at 3 AM via APScheduler.
- **`health_server.py`**: HTTP health endpoint (aiohttp, port 8080). Checks scheduler, database, bot session. Returns 200/503.

**Graceful shutdown**: `bot.py` registers SIGINT/SIGTERM handlers that stop the scheduler (waits for running jobs), close bot sessions, cancel pending tasks, and stop the health server last (so monitoring systems can observe shutdown in progress).

### Mock mode

Both `NewsAgent` and `ArticleAnalyzer` support `use_mock=True`:
- **NewsAgent mock**: bypasses only the NewsAPI call (hardcoded articles), still calls Claude for the loop unless tests also mock the client.
- **ArticleAnalyzer mock**: fully mocked — no API calls, returns hardcoded `ArticleAnalysis`.

## Testing Patterns

Tests avoid real API calls using two strategies:

1. **`use_mock=True`** — Component-level mock with hardcoded returns, no network.
2. **`@patch.object(ClassName, "client", create=True)`** — Replaces `self.client` with a `MagicMock` to verify correct kwargs (system, tools, messages) are passed to the Anthropic SDK. The `create=True` flag is needed because `client` is set in `__init__`, not as a class attribute.

To mock an `end_turn` response: build a `MagicMock` with `stop_reason="end_turn"` and a `content` list containing a text block mock with `.text` and `.type="text"`.

Voice test fixtures live in `tests/conftest.py`: `mock_job_context` (simulates LiveKit JobContext) and `mock_plugins` (patches all plugin factories — STT, TTS, VAD, LLM — to avoid real API calls). Voice tests use `pytest-asyncio`.

### Root conftest gotcha

`tests/conftest.py` sets `ANTHROPIC_API_KEY`, `NEWS_API_KEY`, and `TAVILY_API_KEY` to dummy values at **module level** (not inside a fixture). This is necessary because `shared/config.py` validates all required keys on import — without these stubs, any test file that imports project modules would raise a `ValidationError` before even running.

### Telegram test gotcha

`interfaces/telegram/config.py` validates `TELEGRAM_BOT_TOKEN` at import-time and raises `ValueError` if missing. The fix: `tests/interfaces/telegram/conftest.py` sets `os.environ.setdefault("TELEGRAM_BOT_TOKEN", "000000000:fake-test-token")` at **module level** (not inside a fixture), because conftest is loaded before test files import `bot.py`.

### Tavily tool test pattern

`tools/tavily_search` uses a module-level singleton (`_client`). Tests must reset it before/after each test via an `autouse` fixture: `tavily_module._client = None`. The async client's `.search()` method is mocked with `AsyncMock`.

## Development Protocol

1. **Plan first**: Before implementing complex features, check for a plan in `plans/`. Plans are organized as feature directories (e.g., `LiveKit-Integration/`) containing numbered markdown files (`00-*.md`, `01-*.md`, etc.) to be executed sequentially.
2. **Strict adherence**: Execute only what is in the active plan file.
3. **Package management**: Always use `uv add/run/sync`. Never use `pip` directly.
4. **No linter/formatter configured**: The project does not use ruff, black, or any formatter. Do not assume one exists.
5. **Reference docs**: `GEMINI.md` contains the strategic direction and architecture decisions log.
6. **Config management**: Use `shared/config.py` for all configuration needs. Avoid `config/settings.py` in new code.

## Environment

Requires Python >=3.12. API keys loaded from `.env` (see `.env.example`). All settings are defined in `shared/config.py` (Pydantic `BaseSettings`) which validates on import.

**Required keys**: `ANTHROPIC_API_KEY`, `NEWS_API_KEY`, `TAVILY_API_KEY`, `TELEGRAM_BOT_TOKEN`

**Optional** (voice interface only): `DEEPGRAM_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`

**Optional configuration**: `DB_PATH`, `LOG_LEVEL`, `LOG_FILE`, `LOG_MAX_BYTES`, `LOG_BACKUP_COUNT`, `HEALTH_CHECK_PORT`, `SCHEDULER_INTERVAL`, `VOICE_LANGUAGE`

**Models**: Hardcoded per-component — `claude-haiku-4-5-20251001` for agent/skills, `claude-sonnet-4-5-20250929` for voice LLM. The `ANTHROPIC_MODEL` env var in `config/settings.py` is legacy and **not used by agent code**.

## Code Style

- Inline comments: Italian
- Variable names and docstrings: English
- Keep logic simple, modular, and traceable
