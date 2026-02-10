# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NewsScout is an AI-powered news aggregator that uses Claude's tool-use capability to search and summarize news via NewsAPI.org. It implements an agentic loop where Claude autonomously decides when to call tools, processes results, and synthesizes conversational responses. Currently supports CLI and LiveKit voice interfaces.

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
tools/     → Atomic external-facing functions (e.g., search_news_api)
skills/    → High-level workflows combining tools (e.g., ArticleAnalyzer)
interfaces/→ Channel adapters (CLI, voice via LiveKit)
config/    → Settings and env var management
plans/     → Numbered implementation plans for complex features
main.py    → Single unified CLI entry point (Typer, two subcommands: search + voice)
```

### Agentic loop (agent/agent.py)

`NewsAgent` sends messages to Claude with a `search_news_api` tool definition, then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). System prompt and tool definitions use `cache_control: {"type": "ephemeral"}` for prompt caching. Default model: `claude-haiku-4-5-20251001`.

### Tools vs Skills

- **Tools** (`tools/`): Atomic, single-responsibility functions that interact with external APIs. The agent calls these directly via tool-use.
- **Skills** (`skills/`): Higher-level workflows that orchestrate tools and Claude calls. Example: `ArticleAnalyzer` takes an article and returns a structured `ArticleAnalysis` (Pydantic model with summary, sentiment, topics). Default model: `claude-haiku-4-5-20251001`.

### Voice interface (interfaces/voice/)

LiveKit-based real-time voice agent using a **dual-agent pattern**: the LiveKit `Agent` handles the voice session (STT/LLM/TTS), while `NewsAgent` serves as the backend "brain" for news search via a `@function_tool`. The voice `@function_tool` wraps the synchronous `NewsAgent.fetch_news()` with `asyncio.to_thread()` to bridge sync→async.

Audio pipeline configured in `plugins.py`: Deepgram Nova-2 (STT, English) → Claude Sonnet 4.5 (LLM) → Deepgram Aura Asteria (TTS, English), with Silero VAD. The `voice` Typer command passes extra args (e.g., `dev`, `start`) through to `livekit_cli.run_app()`.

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

## Development Protocol

1. **Plan first**: Before implementing complex features, check for a plan in `plans/`. Plans are organized as numbered directories with an overview file and sequential step files. Current WIP: `plans/Telegram-Intelligence/` (Telegram bot with dual Fast/Slow lane architecture).
2. **Strict adherence**: Execute only what is in the active plan file.
3. **Package management**: Always use `uv add/run/sync`. Never use `pip` directly.
4. **No linter/formatter configured**: The project does not use ruff, black, or any formatter. Do not assume one exists.

## Environment

Requires Python >=3.12. API keys loaded from `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY` — required
- `NEWS_API_KEY` — required for real searches
- `DEEPGRAM_API_KEY` — required for voice interface
- `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` — required for voice interface
- `TELEGRAM_BOT_TOKEN` — for upcoming Telegram interface
- `ANTHROPIC_MODEL` — default in `config/settings.py` is `claude-3-5-sonnet-20240620`, but **not used by agent code**; models are hardcoded per-component (`claude-haiku-4-5-20251001` for agent/skills, `claude-sonnet-4-5-20250929` for voice LLM)
- `VOICE_LANGUAGE` — default `it`, but voice plugins currently hardcode English

## Code Style

- Inline comments: Italian
- Variable names and docstrings: English
- Keep logic simple, modular, and traceable
