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
config/    → Settings and env var management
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

### Voice interface (interfaces/voice/)

LiveKit-based real-time voice agent using a **dual-agent pattern**: the LiveKit `Agent` handles the voice session (STT/LLM/TTS), while `NewsAgent` serves as the backend "brain" for news search via a `@function_tool`. The voice `@function_tool` wraps the synchronous `NewsAgent.fetch_news()` with `asyncio.to_thread()` to bridge sync→async.

Audio pipeline configured in `plugins.py`: Deepgram Nova-2 (STT, English) → Claude Sonnet 4.5 (LLM) → Deepgram Aura Asteria (TTS, English), with Silero VAD. The `voice` Typer command passes extra args (e.g., `dev`, `start`) through to `livekit_cli.run_app()`.

### Telegram interface (interfaces/telegram/)

aiogram-based async bot implementing a **dual-lane architecture**:
- **Fast Lane** (Haiku): Instant responses for conversational queries using Tavily search (<500ms)
- **Slow Lane** (Sonnet): Deep analysis via `/analyze` command using background `asyncio.create_task`

**Current implementation** (steps 01-07 complete):
1. Bot setup with aiogram 3.x and command handlers (`/start`, `/follow`, `/unfollow`, `/list`, `/analyze`)
2. Tavily search integration for real-time news
3. NewsAgent integration with Haiku fast lane (catch-all text handler)
4. Sonnet slow lane with typing indicator and background analysis
5. SQLite memory via `memory/user_store.py` (users, followed_topics, seen_news tables)
6. Proactive notifications with APScheduler: periodic checks (30min interval) for followed topics, deduplication via seen_news
7. End-to-end integration tests with mocked APIs

**Config pattern**: `interfaces/telegram/config.py` reads `TELEGRAM_BOT_TOKEN` directly from `os.environ` instead of importing from `config/settings.py`. This is intentional — `settings.py` freezes values at import-time, making it impossible to override in tests that set `os.environ` after import. The Telegram config is self-contained and testable.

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

1. **Plan first**: Before implementing complex features, check for a plan in `plans/`. Plans are organized as numbered directories with an overview file and sequential step files. Current focus: `plans/Hardening MVP/` (config management, logging, graceful shutdown, backup strategy, health check).
2. **Strict adherence**: Execute only what is in the active plan file.
3. **Package management**: Always use `uv add/run/sync`. Never use `pip` directly.
4. **No linter/formatter configured**: The project does not use ruff, black, or any formatter. Do not assume one exists.
5. **Reference docs**: `GEMINI.md` contains the strategic direction and architecture decisions log.

## Environment

Requires Python >=3.12. API keys loaded from `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY` — required
- `NEWS_API_KEY` — required for real searches (NewsAPI.org)
- `TAVILY_API_KEY` — required for Tavily real-time search (free tier: 1000 searches/month)
- `DEEPGRAM_API_KEY` — required for voice interface
- `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` — required for voice interface
- `TELEGRAM_BOT_TOKEN` — required for Telegram bot (get from @BotFather)
- `OPENAI_API_KEY` — used by livekit-plugins-openai
- `ANTHROPIC_MODEL` — default in `config/settings.py` is `claude-3-5-sonnet-20240620`, but **not used by agent code**; models are hardcoded per-component (`claude-haiku-4-5-20251001` for agent/skills, `claude-sonnet-4-5-20250929` for voice LLM)
- `VOICE_LANGUAGE` — default `it`; supported values: it, en, es, fr, de (configured in `.env`, used by voice plugins)

## Code Style

- Inline comments: Italian
- Variable names and docstrings: English
- Keep logic simple, modular, and traceable
