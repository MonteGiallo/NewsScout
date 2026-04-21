# AGENTS.md
Guide for agentic coding agents working in `newsscout`.
Use this file to understand the project, choose the right commands, and match local coding conventions.

## Project Overview
- `NewsScout` is an AI-powered news assistant.
- Interfaces: CLI, Telegram bot, LiveKit voice.
- Core behavior: Anthropic Claude agentic loop with tool use.
- News sources: NewsAPI and Tavily.
- Persistence: SQLite.
- Runtime/dependency management: `uv`.
- Python target: `>=3.12`.

## Codebase Layout
- `agent/`: core agent loop, prompts, tool schemas, models.
- `tools/`: atomic external API wrappers.
- `skills/`: higher-level workflows built on top of tools.
- `interfaces/telegram/`: Telegram bot handlers and background jobs.
- `interfaces/voice/`: LiveKit voice worker and audio pipeline.
- `memory/`: SQLite persistence and schema.
- `shared/`: config, logging, backups, health checks.
- `tests/`: unit, integration, and interface tests.
- `main.py`: Typer CLI entrypoint.

## Repo Rule Sources Checked
- Existing root `AGENTS.md`: absent before this file was created.
- `.cursor/rules/`: not present.
- `.cursorrules`: not present.
- `.github/copilot-instructions.md`: not present.
- Extra local guidance exists in `CLAUDE.md`; the rules below align with it.

## Setup
- Use `uv`, not `pip`.
- Create env from `.env.example` when needed.
- CLI, primary surface: `ANTHROPIC_API_KEY` and `NEWS_API_KEY`.
- Telegram, optional surface: CLI keys plus `TELEGRAM_BOT_TOKEN` and `TAVILY_API_KEY`.
- Voice, deferred surface: `ANTHROPIC_API_KEY`, `NEWS_API_KEY`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_URL`, and `DEEPGRAM_API_KEY`.
- For the canonical outsider demo path, point to `DEMO.md` instead of duplicating the full runbook.
- Install dependencies: `uv sync`.
- Add a dependency: `uv add package-name`.

## Run Commands
- CLI search: `uv run main.py search "AI regulation in Europe"`.
- Telegram bot: `uv run python -m interfaces.telegram.bot`.
- Voice agent: `uv run main.py voice dev`.
- Demo: `uv run main.py demo --query "AI regulation in Europe"`.
- Canonical demo runbook: `DEMO.md`.

## Docker Commands
- Start: `docker compose up -d`.
- Rebuild and start: `docker compose up --build -d`.
- Logs: `docker compose logs -f newsscout` and `docker compose logs -f newsscout-voice`.
- Stop: `docker compose down`.
- Full dev reset of persisted data: `docker compose down -v && docker compose up --build -d`.

## Test Commands
- Preferred full run without live APIs: `uv run pytest -k "not real_api"`.
- Run all tests, including live API tests: `uv run pytest`.
- Run one test file: `uv run pytest tests/agent/test_agent.py`.
- Run one test function: `uv run pytest tests/agent/test_agent.py::test_with_mock`.
- Run one async Telegram test file: `uv run pytest tests/interfaces/telegram/test_handlers.py`.
- Run by keyword expression: `uv run pytest -k "telegram and not real_api"`.
- Run with coverage: `uv run pytest --cov`.

## Validation Guidance
- Agent/core changes: `uv run pytest tests/agent -k "not real_api"`.
- Tavily tool changes: `uv run pytest tests/tools/test_tavily.py`.
- Telegram changes: `uv run pytest tests/interfaces/telegram`.
- Voice changes: `uv run pytest tests/interfaces/voice`.
- Persistence changes: `uv run pytest tests/memory`.
- Cross-cutting changes: `uv run pytest -k "not real_api"`.

## Build, Lint, Format, Types
- No dedicated build step is used in normal development.
- No configured linter was found: no `ruff`, `flake8`, or `pylint` command.
- No configured formatter was found: no `black` or `isort` command.
- No configured static type checker command was found: no `mypy` or `pyright` command.
- Do not invent lint/format/type-check steps in summaries or commits.
- Validation usually means targeted `pytest`.

## Important Test Warning
- `uv run pytest` may execute `@pytest.mark.real_api` tests and consume quota.
- Default to mocked tests unless the task explicitly requires real integrations.
- `tests/conftest.py` injects dummy API keys at import time; preserve that behavior.

## Architecture Notes
- Keep `tools/` wrappers small and single-purpose.
- Put orchestration in `skills/`, not inside tool modules.
- Keep Telegram Fast Lane tool exposure centralized in `agent/tools_registry.py`.
- Prefer `shared/config.py` for new production config access.
- Some Telegram modules intentionally read `os.environ` directly for testability; do not “fix” that casually.
- Respect the dual-lane Telegram design: fast conversational path and slow analysis path.
- Respect the voice bridge pattern: sync agent work safely wrapped for async voice use.

## Coding Style
### Imports
- Match the surrounding file instead of introducing a new import regime.
- Usual pattern is standard library, then third-party, then local imports.
- Explicit imports are preferred over star imports.
- Avoid unused imports.

### Formatting
- Keep edits minimal and local.
- Match existing spacing and line wrapping in the file you touch.
- Do not perform repository-wide cleanup.
- Prefer ASCII unless the file already uses non-ASCII or there is a clear reason.

### Naming
- `snake_case` for functions, variables, and module helpers.
- `PascalCase` for classes.
- `UPPER_SNAKE_CASE` for constants.
- Prefer descriptive names over short abbreviations.

### Types
- Preserve and extend type hints; they are used broadly in the repo.
- Prefer modern Python typing such as `list[str]` and `dict[str, Any]`.
- Annotate public functions and async functions.
- Use Pydantic models for structured outputs when the surrounding code already does.
- If a file already uses `typing.Dict` or similar older forms nearby, follow local style unless doing a broader refactor.

### Docstrings And Comments
- Keep identifiers and docstrings in English.
- Inline comments are often in Italian; preserve local convention when adding nearby comments.
- Add comments only for non-obvious behavior.
- Prefer docstrings for public functions, classes, and important async workflows.

### Error Handling
- Prefer graceful degradation for external API failures on user-facing paths.
- Raise early for invalid startup/config states.
- Catch specific exceptions when practical.
- Broad `except Exception` is acceptable only at user-facing or async task boundaries.
- Return structured fallback values when that is already the module pattern.

### Logging
- Use `logging.getLogger(__name__)` at module scope.
- Prefer concise structured log messages with enough runtime context.
- Use `exc_info=True` when the traceback matters.
- Do not replace logging with `print`, except in tests where that pattern already exists.

## Testing Conventions
- Mock external services by default.
- Use `AsyncMock` for async dependencies.
- Reset module-level singletons in tests when needed, as done for Tavily.
- When mocking Anthropic responses, mirror the SDK shape: `stop_reason`, `content`, and block `.text` or `.type` fields.
- For Telegram tests, be careful about import-time environment/config behavior.

## Agent Workflow Expectations
- Read the relevant implementation and nearby tests before editing.
- Make the smallest correct change.
- Do not revert unrelated work in a dirty tree.
- If `plans/` exists for a complex task, follow the active plan.
- When adding behavior, add or update focused tests when practical.
- After changes, run the smallest relevant test command and report what was verified.
