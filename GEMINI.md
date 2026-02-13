# GEMINI.md

This file outlines the strategic direction and technical architecture for the **AI News Agent (NewsScout)** project.

## Project Goal

The primary objective is to develop a sophisticated AI News Agent utilizing the Anthropic SDK. This agent delivers personalized news synthesis, moving beyond simple aggregation to provide customized content based on user-defined preferences and interaction history. It supports CLI, LiveKit voice, and Telegram interfaces.

## Tech Stack

-   **AI Engine:** Anthropic SDK (Claude Models)
-   **Core Logic:** Python >=3.12
-   **CLI:** Typer
-   **Package Management:** uv
-   **Chat Interface:** Telegram (aiogram)
-   **Voice & Real-time:** LiveKit, Deepgram (STT/TTS), Silero (VAD)
-   **Data/News:** NewsAPI, Tavily API
-   **Persistence:** SQLite
-   **Testing:** pytest, pytest-asyncio

## Project Structure (Domain-Driven Design)

The project is organized into a domain-driven structure:

-   `main.py`: Unified CLI entry point using Typer.
-   `/agent`: Core agentic logic (`NewsAgent`), Pydantic models, and agent loop.
-   `/tools`: Atomic, reusable, external-facing functions for the agent (e.g., API wrappers).
-   `/skills`: High-level workflows combining tools and logic.
-   `/interfaces`: Adapters for each communication channel (CLI, Telegram, Voice/LiveKit).
-   `/memory`: SQLite persistence layer for user data and history.
-   `/config`: Application settings and environment variable management.
-   `/plans`: Sequenced markdown files for implementing complex features.
-   `/tests`: Unit and integration tests, with a convention to separate `real_api` tests.

## Architecture Highlights

### Agentic Core

The core of the project is the `NewsAgent` (`agent/agent.py`), which implements an agentic loop. It communicates with Anthropic's Claude models, using tool-use capabilities to call functions defined in the `/tools` directory. The agent processes tool results and continues the loop until a final answer is synthesized.

### Interfaces

NewsScout supports multiple interaction modes:

1.  **CLI:** A straightforward command-line interface for direct queries.
2.  **Voice (LiveKit):** A real-time voice agent using a dual-agent pattern. The LiveKit agent manages the STT/TTS audio pipeline, while the `NewsAgent` provides the core news-finding logic, wrapped asynchronously.
3.  **Telegram (aiogram):** A sophisticated bot with a dual-lane architecture:
    -   **Fast Lane:** Near-instant responses for simple queries using a fast model (e.g., Haiku) and the Tavily API.
    -   **Slow Lane:** Deeper analysis for complex commands, using a more powerful model (e.g., Sonnet) and running tasks in the background.

### Persistence

User data, followed topics, and article history are persisted in a local SQLite database, managed by the code in `/memory/user_store.py`.

### Testing Strategy

The project emphasizes robust testing without relying on external APIs during normal test runs. Key patterns include:
-   **Mocking Components:** Agent and skill mocks (`use_mock=True`) to return hardcoded data.
-   **Patching Clients:** Using `unittest.mock.patch` to intercept API client instantiation and verify call parameters.
-   **`pytest` Markers:** Using `-k "not real_api"` to exclude tests that perform real network calls against paid APIs.

## Development Protocol

1.  **Plan First:** Before implementing a complex feature, consult the `/plans/` directory. Follow the numbered markdown files sequentially.
2.  **Package Management:** Always use `uv sync` to install dependencies from `uv.lock`. Use `uv add` to add new dependencies. Do not use `pip` directly.
3.  **Code Style:** Adhere to the existing style. Variable names and docstrings are in English; inline comments are in Italian. No automated linter or formatter is configured.
4.  **Execution:** Use the `uv run` command for all scripts and the main application as defined in `pyproject.toml`.
