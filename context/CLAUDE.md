# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NewsScout is an AI-powered news aggregator that uses Claude's tool-use capability to search and summarize news via NewsAPI.org. It implements an agentic loop where Claude decides when to call the `search_news_api` tool, processes results, and synthesizes responses.

## Commands

```bash
# Install dependencies
uv sync

# Run the unified CLI
uv run main.py -- "your query here"

# Run tests
pytest
```

## Architecture

The project follows a Domain-Driven Design:

-   `agent/`: Contains the core `NewsAgent` class, its agentic loop, and Pydantic models.
-   `tools/`: Holds atomic, external-facing functions like `search_news.py`. The agent calls these.
-   `skills/`: Implements high-level workflows, like `analyze_article.py`.
-   `interfaces/`: Holds adapters for different communication channels (CLI, Telegram, etc.).
-   `config/`: Manages application settings and environment variables.
-   `main.py`: The single entry point that directs user input to the correct interface and agent function.

### Agentic loop pattern (NewsFetcher)

`NewsFetcher` sends messages to Claude with a tool definition (`search_news_api`), then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants exist: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). Both system prompt and tool definitions have `cache_control: {"type": "ephemeral"}` for prompt caching.

### CLI vs NewsFetcher streaming

The CLI (`scripts/newsscout_cli.py`) does NOT use `fetch_news_stream()`. It has its own `stream_with_history()` function that accesses `fetcher.client` directly, because it needs to manage multi-turn conversation history across calls (the `messages` list persists between user inputs). `fetch_news_stream()` is single-turn only.

### Mock mode

Both components support `use_mock=True`:
- **NewsFetcher mock**: bypasses only the NewsAPI call (returns hardcoded articles), but still calls Claude for the agentic loop unless tests also mock the client.
- **ArticleAnalyzer mock**: fully mocked — no API calls at all, returns a hardcoded `ArticleAnalysis`.

Tests and demo scripts use mock mode. Test files use `unittest.mock.patch` to replace `self.client` when testing API call structure without hitting Anthropic.

### Pydantic models

`newsscout/models.py` defines `ArticleAnalysis` (summary, sentiment, topics) — used as the structured return type for `ArticleAnalyzer.analyze_article()`.

## Testing patterns

Tests avoid real API calls using two complementary strategies:

1. **`use_mock=True`** — Component-level mock (hardcoded return values, no network).
2. **`@patch.object(ClassName, "client", create=True)`** — Replaces `self.client` with a `MagicMock` to verify that the correct kwargs (system, tools, messages) are passed to the Anthropic SDK without actually calling it. The `create=True` flag is needed because `client` is set in `__init__`, not as a class attribute.

To mock an `end_turn` response: build a `MagicMock` with `stop_reason="end_turn"` and a `content` list containing a text block mock with `.text` and `.type="text"`. For streaming tests, also mock the context manager (`__enter__`, `__exit__`, `__iter__`) and `get_final_message()`.

See `tests/test_caching.py` and `tests/test_analyzer.py` for reference implementations.

## Known issues

- **CLI missing system prompt:** `stream_with_history()` in the CLI does not pass `system=fetcher.system` to `client.messages.stream()`. The fetcher's `fetch_news_stream()` does pass it correctly.
- **Unused `stream_system` in analyzer:** `analyze_article_stream()` defines a `stream_system` variable (free-text prompt for streaming) but actually passes `self.system` (JSON prompt) to the API call.
- **Planned refactor:** unify CLI streaming to use `fetch_news_stream()` with multi-turn history support (see `PLAN.md`).

## Entry points

- `scripts/newsscout_cli.py` — Main interactive CLI with multi-turn conversation
- `scripts/first_call.py` — Minimal single-turn demo without tools
- `scripts/test_phase4_pipeline.py` — Pipeline demo (fetch → analyze)

## Environment

Requires Python >=3.12. Uses `uv` as the package manager. API keys are loaded from `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY` — required
- `NEWS_API_KEY` — required for real searches
- `ANTHROPIC_MODEL` — optional, defaults to `claude-haiku-4-5-20251001`

## Code style

Inline comments are written in Italian. Variable names and docstrings use English.
