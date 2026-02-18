# GEMINI.md

This file outlines the strategic direction and technical architecture for the **AI News Agent (NewsScout)** project.

## Project Goal

The primary objective is to develop a sophisticated AI News Agent utilizing the Anthropic SDK. This agent delivers personalized news synthesis, moving beyond simple aggregation to provide customized content based on user-defined preferences and interaction history. It supports CLI, LiveKit voice, and Telegram interfaces.

## Commands

```bash
# Install dependencies
uv sync

# Run the CLI agent
uv run main.py search "your query here"

# Run LiveKit voice agent for local development
uv run main.py voice dev

# Run Telegram bot in polling mode
uv run python -m interfaces.telegram.bot

# Run tests, excluding those that make real API calls
pytest -k "not real_api"

# Add a new dependency
uv add <package-name>
```

## Tech Stack

-   **AI Engine:** Anthropic SDK (Claude Models, e.g., Haiku, Sonnet)
-   **Core Logic:** Python >=3.12
-   **CLI:** Typer
-   **Package Management:** uv
-   **Configuration:** Pydantic (`pydantic-settings`)
-   **Chat Interface:** Telegram (aiogram)
-   **Voice & Real-time:** `livekit-agents` with plugins for Deepgram (STT/TTS) and Silero (VAD)
-   **Data/News:** NewsAPI, Tavily API
-   **Persistence:** SQLite
-   **Testing:** pytest, pytest-asyncio
-   **Infrastructure:** aiohttp (Health Checks), APScheduler (Cron Jobs)

## Project Structure (Domain-Driven Design)

The project is organized into a domain-driven structure:

-   `main.py`: Unified CLI entry point using Typer for `search` and `voice` commands.
-   `/agent`: Core agentic logic (`NewsAgent`), Pydantic models, and the agentic loop.
-   `/tools`: Atomic, reusable, external-facing functions for the agent (e.g., API wrappers for NewsAPI, Tavily).
-   `/skills`: High-level workflows combining tools and logic (e.g., `ArticleAnalyzer`).
-   `/interfaces`: Adapters for each communication channel (CLI, Telegram, Voice/LiveKit).
-   `/memory`: SQLite persistence layer for user data, topics, and seen articles (`user_store.py`).
-   `/shared`: Centralized production infrastructure components (config, logging, backup, health checks).
-   `/config`: Legacy settings module. New development should use `shared/config.py`.
-   `/plans`: Sequenced markdown files for implementing complex features.
-   `/tests`: Unit and integration tests, with a convention to separate `real_api` tests.

## Architecture Highlights

### Agentic Core

The core of the project is the `NewsAgent` (`agent/agent.py`), which implements an agentic loop. It communicates with Anthropic's Claude models (defaulting to Haiku), using tool-use capabilities to call functions defined in the `/tools` directory. The agent processes tool results and continues the loop (up to 5 iterations) until a final answer is synthesized. It supports both buffered (`fetch_news`) and streaming (`fetch_news_stream`) responses.

### Production Infrastructure

The `shared/` directory contains cross-cutting components for robust operation:
-   **Configuration (`shared/config.py`):** A Pydantic-based `Settings` object provides a single source of truth for all application settings, loaded from `.env` files.
-   **Logging (`shared/logging_config.py`):** Sets up a rotating file logger for standardized logging across the application.
-   **Backup (`shared/backup.py`):** A scheduled daily job to back up the SQLite database with a 7-day retention policy.
-   **Health Checks (`shared/health_server.py`):** An `aiohttp` server running on port 8080 to monitor the status of the database and other critical services.

### Interfaces

NewsScout supports multiple interaction modes:

1.  **CLI:** A straightforward command-line interface for direct queries via `uv run main.py search`.
2.  **Voice (LiveKit):** A real-time voice agent using a dual-agent pattern. The LiveKit agent manages the STT/TTS audio pipeline, while the `NewsAgent` provides the core news-finding logic, wrapped asynchronously using `asyncio.to_thread()`.
3.  **Telegram (aiogram):** A sophisticated bot with a dual-lane architecture:
    -   **Fast Lane:** Near-instant responses for simple queries using a fast model (e.g., Haiku) and the Tavily API.
    -   **Slow Lane:** Deeper analysis for complex commands (e.g., `/analyze`), using a more powerful model (e.g., Sonnet) and running tasks in the background via `asyncio.create_task`.

### Persistence

User data, followed topics, and article history are persisted in a local SQLite database (`memory/newsscout.db`), managed by the code in `/memory/user_store.py`.

### Testing Strategy

The project emphasizes robust testing without relying on external APIs during normal test runs. Key patterns include:
-   **Mocking Components:** Both `NewsAgent` and `ArticleAnalyzer` skills support a `use_mock=True` parameter to return hardcoded data, bypassing real API calls.
-   **Patching Clients:** Using `unittest.mock.patch.object` to intercept API client instantiation and verify call parameters sent to the Anthropic SDK.
-   **`pytest` Markers:** Using `-k "not real_api"` to exclude tests that perform real network calls against paid APIs. This is the default and recommended way to run tests.

## Development Protocol

1.  **Plan First:** Before implementing a complex feature, consult the `/plans/` directory. Follow the numbered markdown files sequentially.
2.  **Configuration:** Use the centralized Pydantic settings from `shared.config.settings` for all new code. Avoid the legacy `config` module.
3.  **Package Management:** Always use `uv sync` to install dependencies from `uv.lock`. Use `uv add` to add new dependencies. Do not use `pip` directly.
4.  **Code Style:** Adhere to the existing style. Variable names and docstrings are in English; inline comments are in Italian. No automated linter or formatter is configured.
5.  **Execution:** Use the `uv run` command for all scripts and the main application as defined in `pyproject.toml`.

## Environment

The application requires Python >=3.12. API keys and configuration are loaded from a `.env` file in the project root. See `.env.example` for the required variables. All settings are defined and validated by `shared/config.py`.

**Required Keys**:
- `ANTHROPIC_API_KEY`
- `NEWS_API_KEY`
- `TAVILY_API_KEY`
- `TELEGRAM_BOT_TOKEN`

**Optional Keys** (for the voice interface):
- `DEEPGRAM_API_KEY`
- `LIVEKIT_URL`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`