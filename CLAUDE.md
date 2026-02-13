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
pytest -k "not real_api"

# Run a single test file
pytest tests/agent/test_agent.py

# Run a specific test
pytest tests/agent/test_agent.py::test_with_mock

# Run demo scripts
uv run examples/pipeline_demo.py

# Add a new dependency
uv add package-name
```

**Warning**: `pytest` without `-k "not real_api"` runs `test_with_real_api` which consumes Anthropic + NewsAPI quota.

## Architecture (Domain-Driven Design)

```
agent/     → Core NewsAgent class with agentic loop and Pydantic models
tools/     → Atomic external-facing functions (search_news_api, tavily_search)
skills/    → High-level workflows combining tools (e.g., ArticleAnalyzer)
interfaces/→ Channel adapters (CLI, voice via LiveKit, Telegram via aiogram)
memory/    → SQLite persistence layer (user_store.py: users, followed topics, seen articles)
config/    → Legacy settings module (prefer shared/config.py for new code)
shared/    → Production infrastructure (centralized config, logging, backup)
plans/     → Numbered implementation plans for complex features
main.py    → Single unified CLI entry point (Typer, two subcommands: search + voice)
```

### Agentic loop (agent/agent.py)

`NewsAgent` sends messages to Claude with a `search_news_api` tool definition, then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). System prompt and tool definitions use `cache_control: {"type": "ephemeral"}` for prompt caching. Default model: `claude-haiku-4-5-20251001`.

### Tools vs Skills

- **Tools** (`tools/`): Atomic, single-responsibility functions that interact with external APIs. The agent calls these directly via tool-use.
  - `search_news_api` (sync, via NewsAPI.org) — used by `NewsAgent`
  - `tavily_search.search_news` (async, via Tavily API) — uses lazy singleton `AsyncTavilyClient`, intended for the Telegram Fast Lane
- **Skills** (`skills/`): Higher-level workflows that orchestrate tools and Claude calls. Example: `ArticleAnalyzer` takes an article and returns a structured `ArticleAnalysis` (Pydantic model with summary, sentiment, topics). Default model: `claude-haiku-4-5-20251001`.

### Production infrastructure (shared/)

Centralized utilities for production deployment (introduced in Hardening MVP):
- **`config.py`**: Pydantic-based settings with `.env` validation. Single source of truth for all configuration (DB paths, API keys, logging, scheduler intervals, health check port). Use `from shared.config import settings` instead of `config/settings.py` for new code.
- **`logging_config.py`**: Rotating file logger setup (`logs/newsscout.log`, 10MB max, 5 backups). Call `setup_logging()` at app startup to configure both file and console handlers.
- **`backup.py`**: Automated database backup with rotation (7-day retention). Scheduled daily at 3 AM via APScheduler in the Telegram bot.
- **`health_server.py`**: HTTP health endpoint (aiohttp, port 8080). Checks scheduler, database, bot session. Returns 200/503.

**Graceful shutdown**: `interfaces/telegram/bot.py` registers SIGINT/SIGTERM handlers that stop the scheduler (waits for running jobs), close bot sessions, cancel pending tasks, and stop the health server last (so monitoring systems can observe shutdown in progress).

### Voice interface (interfaces/voice/)

LiveKit-based real-time voice agent using a **dual-agent pattern**: the LiveKit `Agent` handles the voice session (STT/LLM/TTS), while `NewsAgent` serves as the backend "brain" for news search via a `@function_tool`. The voice `@function_tool` wraps the synchronous `NewsAgent.fetch_news()` with `asyncio.to_thread()` to bridge sync→async.

Audio pipeline configured in `plugins.py`: Deepgram Nova-2 (STT, English) → Claude Sonnet 4.5 (LLM) → Deepgram Aura Asteria (TTS, English), with Silero VAD. The `voice` Typer command passes extra args (e.g., `dev`, `start`) through to `livekit_cli.run_app()`.

### Telegram interface (interfaces/telegram/)

aiogram-based async bot implementing a **dual-lane architecture**:
- **Fast Lane** (Haiku): Instant responses for conversational queries using Tavily search (<500ms)
- **Slow Lane** (Sonnet): Deep analysis via `/analyze` command using background `asyncio.create_task`

**Current implementation** (Telegram Intelligence: steps 01-07 complete, Hardening MVP: all 5 steps complete):
1. Bot setup with aiogram 3.x and command handlers (`/start`, `/follow`, `/unfollow`, `/list`, `/analyze`)
2. Tavily search integration for real-time news
3. NewsAgent integration with Haiku fast lane (catch-all text handler)
4. Sonnet slow lane with typing indicator and background analysis
5. SQLite memory via `memory/user_store.py` (users, followed_topics, seen_news tables)
6. Proactive notifications with APScheduler: periodic checks (30min interval) for followed topics, deduplication via seen_news
7. End-to-end integration tests with mocked APIs
8. Centralized config with pydantic-settings (`shared/config.py`)
9. Rotating file logging (`shared/logging_config.py`)
10. Graceful shutdown handlers (SIGINT/SIGTERM)
11. Automated daily backups (`shared/backup.py`)
12. Health check endpoint (`shared/health_server.py`) with production shutdown order

**Hardening MVP status**: All 5 steps complete. The bot exposes an HTTP `/health` endpoint on port 8080 for monitoring (scheduler, database, and bot session status checks).

**Config pattern**: The project uses `shared/config.py` (pydantic-settings based) as the primary config module. Legacy `config/settings.py` still exists but should not be used for new code. The Telegram bot imports from `shared.config import settings` which loads and validates `.env` at import time with proper error messages for missing required keys. Note: `interfaces/telegram/config.py` (distinct from `shared/config.py`) is a legacy module that reads `TELEGRAM_BOT_TOKEN` directly from `os.environ` for test isolation; prefer using `shared.config.settings` in production code.

**Message chunking**: Sonnet reports are split into 4096-char chunks (Telegram limit) using `interfaces/telegram/handlers.split_message()`.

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

### Telegram test gotcha

`interfaces/telegram/config.py` validates `TELEGRAM_BOT_TOKEN` at import-time and raises `ValueError` if missing. The fix: `tests/interfaces/telegram/conftest.py` sets `os.environ.setdefault("TELEGRAM_BOT_TOKEN", "000000000:fake-test-token")` at **module level** (not inside a fixture), because conftest is loaded before test files import `bot.py`.

### Tavily tool test pattern

`tools/tavily_search` uses a module-level singleton (`_client`). Tests must reset it before/after each test via an `autouse` fixture: `tavily_module._client = None`. The async client's `.search()` method is mocked with `AsyncMock`.

## Development Protocol

1. **Plan first**: Before implementing complex features, check for a plan in `plans/`. Plans are organized as numbered directories with an overview file and sequential step files. **Current status**: `plans/Hardening MVP/` steps 01-04 complete (config, logging, shutdown, backup), step 05 (health check endpoint) pending.
2. **Strict adherence**: Execute only what is in the active plan file.
3. **Package management**: Always use `uv add/run/sync`. Never use `pip` directly.
4. **No linter/formatter configured**: The project does not use ruff, black, or any formatter. Do not assume one exists.
5. **Reference docs**: `GEMINI.md` contains the strategic direction and architecture decisions log.
6. **Config management**: Use `shared/config.py` for all configuration needs. Avoid `config/settings.py` in new code.

## Environment

Requires Python >=3.12. API keys loaded from `.env` (see `.env.example`):

**API Keys** (required):
- `ANTHROPIC_API_KEY` — Claude API access
- `NEWS_API_KEY` — NewsAPI.org for article search
- `TAVILY_API_KEY` — Tavily real-time search (free tier: 1000/month)
- `TELEGRAM_BOT_TOKEN` — Telegram bot (from @BotFather)
- `DEEPGRAM_API_KEY` — voice interface (STT/TTS)
- `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` — voice interface
- `OPENAI_API_KEY` — used by livekit-plugins-openai

**Storage & Infrastructure** (defaults provided, override in production):
- `DB_PATH` — SQLite database location (default: `memory/newsscout.db`)
- `BACKUP_DIR` — backup directory path (default: `backups`)
- `BACKUP_RETENTION_DAYS` — days to keep backups (default: `7`)
- `SCHEDULER_INTERVAL` — notification check interval in seconds (default: `1800` = 30 min)
- `LOG_LEVEL` — logging level (default: `INFO`)
- `LOG_FILE` — log file path (default: `logs/newsscout.log`)
- `LOG_MAX_BYTES` — max log file size before rotation (default: `10485760` = 10MB)
- `LOG_BACKUP_COUNT` — number of rotated log files to keep (default: `5`)
- `HEALTH_CHECK_PORT` — HTTP health endpoint port (default: `8080`)

**Models & Language**:
- `ANTHROPIC_MODEL` — legacy setting in `config/settings.py`, **not used by agent code**; models are hardcoded per-component (`claude-haiku-4-5-20251001` for agent/skills, `claude-sonnet-4-5-20250929` for voice LLM)
- `VOICE_LANGUAGE` — voice interface language (default: `it`; supported: it, en, es, fr, de)

## Code Style

- Inline comments: Italian
- Variable names and docstrings: English
- Keep logic simple, modular, and traceable
