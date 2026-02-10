# GEMINI.md

This file outlines the strategic direction and technical architecture for the **AI News Agent** project.

## Project Goal

The primary objective is to develop a sophisticated AI News Agent utilizing the Anthropic SDK. This agent will deliver personalized news synthesis, moving beyond simple aggregation to provide customized content based on user-defined preferences and interaction history.

## Project Structure

The project is organized into a domain-driven structure:

-   `/agent`: Core agentic logic, memory, and client connections.
-   `/tools`: Atomic, reusable functions for the agent.
-   `/skills`: High-level workflows combining tools and logic.
-   `/interfaces`: Adapters for each communication channel (CLI, Telegram, Web, LiveKit).
-   `/config`: Application settings and environment variable management.
-   `/context`: Meta-instructions and project documentation for development.

## Tech Stack

-   **AI Engine:** Anthropic SDK
-   **Core Logic:** Python
-   **Package Management:** uv
-   **Chat Interface:** Telegram API
-   **Voice & Real-time:** LiveKit

## Development Rules

1.  **Package Management:** Always use `uv add/run/sync`. Do not use `pip` directly.
2.  **Code Style:** Follow existing conventions. Keep logic simple and traceable.

## Development Protocol

1.  **Plan First:** Before implementing a complex feature, look for a folder in `/plans/`.
2.  **Atomic Steps:** Follow the numbered markdown files (e.g., `01_setup.md`) one by one.
3.  **Strict Adherence:** Execute only what is in the active plan file.

## Current State

-   **Architectural Refactor:** DONE
-   **LiveKit Integration:** DONE
-   **Next Priority:** LiveKit Production Ready
