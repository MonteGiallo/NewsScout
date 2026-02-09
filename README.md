# News A.I.gent

[![Python Version](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/Build-Passing-brightgreen.svg)](https://github.com/Montegiallo/NewsScout/actions)
[![Built with uv](https://img.shields.io/badge/built%20with-uv-blue.svg)](https://github.com/astral-sh/uv)

**Your personalized, conversational news anchor.**

---

## About the Project

News A.I.gent is not just another news aggregator. It's a sophisticated AI agent designed to deliver personalized news summaries based on your unique interests. What makes it unique is its ability to communicate naturally: you can **talk** to it via a real-time voice interface or **chat** with it on the go using Telegram.

This project transforms passive news consumption into an active, engaging conversation.

## Key Features

-   **Intelligent Synthesis:** Leverages the power of the Anthropic SDK (Claude) to understand context and provide insightful, coherent news summaries.
-   **Multi-Modal Interaction:**
    -   🗣️ **Voice Conversations:** Engage in real-time dialogue using **LiveKit**.
    -   💬 **Chat Interface:** Interact with a smart **Telegram Bot** for news on the go.
-   **Flexible Interfaces:** Access your news through a comprehensive **Web Dashboard** or the lightweight mobile bot.

## Architecture

The project follows a clean, domain-driven architecture that separates concerns:

-   `/agent`: Contains the core agentic logic, memory, and client connections.
-   `/tools`: Holds atomic, reusable functions that the agent can call (e.g., searching an API).
-   `/skills`: Implements high-level workflows composed of one or more tools.
-   `/interfaces`: Adapters for each communication channel (CLI, Telegram, etc.).
-   `/config`: Manages settings and environment variables.

This modular structure allows for easy expansion and maintenance.

## Getting Started

Follow these steps to set up and run your own instance of News A.I.gent.

### Prerequisites

-   Python 3.12+
-   [uv](https://github.com/astral-sh/uv) installed.
-   API Keys for the following services:
    -   **Anthropic**
    -   **Telegram**
    -   **LiveKit**

### Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/Montegiallo/NewsScout.git
    cd NewsScout
    ```

2.  **Create a virtual environment and install dependencies:**
    ```bash
    uv venv
    source .venv/bin/activate
    uv sync
    ```

### Configuration

Create a `.env` file in the project root by copying the example file. Then, fill in your API keys.

```bash
cp .env.example .env
```

Your `.env` file should look like this:

```plaintext
# .env

# Anthropic API Configuration
ANTHROPIC_API_KEY="sk-ant-..."
ANTHROPIC_MODEL="claude-3-5-sonnet-20240620"

# NewsAPI Configuration (for data scraping)
NEWS_API_KEY="..."

# Interface Endpoints
TELEGRAM_BOT_TOKEN="..."
LIVEKIT_URL="wss://..."
LIVEKIT_API_KEY="..."
LIVEKIT_API_SECRET="..."
```

## Usage

You can run the agent's CLI using `uv run`.

```bash
uv run main.py -- "What is the latest news about AI regulation?"
```

## Roadmap

-   [x] **Phase 1: Architectural Refactor**
    -   [x] Migrate to Domain-Driven Design (`agent`, `tools`, `skills`).
    -   [x] Establish `uv` as the official package manager.
    -   [x] Create a unified CLI entry point with `main.py`.
-   [ ] **Phase 2: Interface Implementation**
    -   [ ] Implement the Telegram bot interface.
    -   [ ] Build the web dashboard for advanced configuration.
-   [ ] **Phase 3: Real-time Voice**
    -   [ ] Integrate LiveKit for real-time voice capabilities.
-   [ ] **Phase 4: Advanced Features**
    -   [ ] Implement user preference persistence.
    -   [ ] Develop proactive notification systems.

---