# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NewsScout is an AI-powered news aggregator that uses Claude's tool-use capability to search and summarize news via NewsAPI.org. It implements an agentic loop where Claude autonomously decides when to call tools, processes results, and synthesizes conversational responses. Supports multiple interfaces: CLI, planned Telegram bot, and LiveKit voice.

## Commands

```bash
# Install dependencies (ALWAYS use uv, never pip)
uv sync

# Run the CLI agent
uv run main.py -- "your query here"

# Run all tests
pytest

# Run a single test file
pytest tests/agent/test_agent.py

# Run a specific test
pytest tests/agent/test_agent.py::TestClassName::test_method_name

# Run demo scripts
uv run examples/pipeline_demo.py

# Add a new dependency
uv add package-name
```

## Architecture (Domain-Driven Design)

```
agent/     → Core NewsAgent class with agentic loop and Pydantic models
tools/     → Atomic external-facing functions (e.g., search_news_api)
skills/    → High-level workflows combining tools (e.g., ArticleAnalyzer)
interfaces/→ Channel adapters (CLI, voice via LiveKit)
config/    → Settings and env var management
context/   → Meta-documentation (development guides, strategic docs)
plans/     → Numbered implementation plans for complex features
main.py    → Single unified CLI entry point (Typer)
```

### Agentic loop (agent/agent.py)

`NewsAgent` sends messages to Claude with a `search_news_api` tool definition, then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). System prompt and tool definitions use `cache_control: {"type": "ephemeral"}` for prompt caching.

### Tools vs Skills

- **Tools** (`tools/`): Atomic, single-responsibility functions that interact with external APIs. The agent calls these directly via tool-use.
- **Skills** (`skills/`): Higher-level workflows that orchestrate tools and Claude calls. Example: `ArticleAnalyzer` takes an article and returns a structured `ArticleAnalysis` (Pydantic model with summary, sentiment, topics).

### Voice interface (interfaces/voice/)

LiveKit-based real-time voice agent. `worker.py` is the entrypoint using LiveKit Agents SDK. Audio pipeline: Deepgram Nova-2 (STT) → Claude (LLM) → Deepgram Aura Helios (TTS), with Silero VAD.

### Mock mode

Both `NewsAgent` and `ArticleAnalyzer` support `use_mock=True`:
- **NewsAgent mock**: bypasses only the NewsAPI call (hardcoded articles), still calls Claude for the loop unless tests also mock the client.
- **ArticleAnalyzer mock**: fully mocked — no API calls, returns hardcoded `ArticleAnalysis`.

## Testing Patterns

Tests avoid real API calls using two strategies:

1. **`use_mock=True`** — Component-level mock with hardcoded returns, no network.
2. **`@patch.object(ClassName, "client", create=True)`** — Replaces `self.client` with a `MagicMock` to verify correct kwargs (system, tools, messages) are passed to the Anthropic SDK. The `create=True` flag is needed because `client` is set in `__init__`, not as a class attribute.

To mock an `end_turn` response: build a `MagicMock` with `stop_reason="end_turn"` and a `content` list containing a text block mock with `.text` and `.type="text"`.

## Development Protocol

1. **Plan first**: Before implementing complex features, check for a plan in `/plans/`. Follow numbered markdown files (e.g., `01_setup.md`) sequentially.
2. **Strict adherence**: Execute only what is in the active plan file.
3. **Package management**: Always use `uv add/run/sync`. Never use `pip` directly.

## Environment

Requires Python >=3.12. API keys loaded from `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY` — required
- `NEWS_API_KEY` — required for real searches
- `ANTHROPIC_MODEL` — optional, defaults to `claude-haiku-4-5-20251001`
- `DEEPGRAM_API_KEY` — required for voice interface
- `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` — required for voice interface

## Code Style

- Inline comments: Italian
- Variable names and docstrings: English
- Keep logic simple, modular, and traceable
