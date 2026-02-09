# MIGRATION_PLAN.md

This document outlines the architectural refactor of the NewsScout project into a scalable, domain-driven structure. No files will be moved until this plan is approved.

**Branch:** `refactor/architecture-upgrade`

---

## Migration Table

| Current Path                               | New Path                                     | Reason                                                                                     |
| ------------------------------------------ | -------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `newsscout/`                               | `(removed)`                                  | The `newsscout` package is being dismantled in favor of a new domain-driven structure.     |
| `newsscout/components/fetcher.py`          | `agent/agent.py`                             | Contains the core agentic loop and client initialization. Represents the "brain" of the agent. |
| `newsscout/components/analyzer.py`         | `skills/analyze_article.py`                  | A high-level, self-contained capability (a "skill") that the agent can invoke.             |
| `newsscout/components/fetcher.py` (`_search_newsapi` function) | `tools/search_news.py`      | This is an atomic, external-facing function (a "tool") that the agent can use.             |
| `newsscout/models.py`                      | `agent/models.py`                            | Data models are moved to be co-located with the domain logic that uses them.               |
| `scripts/newsscout_cli.py`                 | `_deprecated/newsscout_cli.py`               | Replaced by the new unified `main.py` CLI at the root.                                     |
| `scripts/first_call.py`                    | `examples/first_call_demo.py`                | This is a demonstration script, not part of the core application.                        |
| `scripts/test_phase4_pipeline.py`          | `examples/pipeline_demo.py`                  | This is a demonstration script, not part of the core application.                        |
| `scripts/tool_use.py`                      | `examples/tool_use_demo.py`                  | This is a demonstration script, not part of the core application.                        |
| `(new file)`                               | `main.py`                                    | New unified entry point using Typer/Click for all interfaces (`cli`, `telegram`, etc.).    |
| `(new directory)`                          | `config/`                                    | Centralized location for application settings and environment variable loading.            |
| `(new file)`                               | `config/settings.py`                         | Manages loading and validation of environment variables (e.g., API keys) via Pydantic.     |
| **Knowledge Organization**                 |                                              |                                                                                            |
| `.claude/CLAUDE.md`                        | `context/CLAUDE.md`                          | Cleaning up the root directory. Project context files should not live in the root.         |
| `GEMINI.md`                                | `context/GEMINI.md`                          | Cleaning up the root directory.                                                            |
| `GUIDE.md`                                 | `context/GUIDE.md`                           | Cleaning up the root directory.                                                            |
| `PLAN.md`                                  | `context/PLAN.md`                            | Cleaning up the root directory.                                                            |
| `.claude/`                                 | `(removed)`                                  | The directory is no longer needed after its content is moved.                              |
| **Testing Structure**                      |                                              |                                                                                            |
| `tests/test_fetcher.py`                    | `tests/agent/test_agent.py`                  | Tests should mirror the new source structure.                                              |
| `tests/test_analyzer.py`                   | `tests/skills/test_analyze_article.py`       | Tests should mirror the new source structure.                                              |
| `tests/test_caching.py`                    | `tests/agent/test_caching.py`                | This tests an agent-level feature.                                                         |
| `tests/demo_streaming.py`                  | `examples/streaming_demo.py`                 | This is a demonstration script.                                                            |

---

## Proposed New Directory Structure

```
/
├── agent/
│   ├── agent.py         # Core agent logic, client
│   └── models.py        # Pydantic models
├── tools/
│   └── search_news.py   # Atomic tool for news search
├── skills/
│   └── analyze_article.py # High-level analysis skill
├── interfaces/
│   ├── cli/
│   ├── telegram/
│   └── ...
├── config/
│   └── settings.py      # Environment and settings management
├── context/
│   ├── CLAUDE.md
│   ├── GEMINI.md
│   └── ...
├── tests/
│   ├── agent/
│   ├── skills/
│   └── ...
├── examples/
│   └── ...
├── _deprecated/
│   └── newsscout_cli.py
├── main.py              # NEW single entry point
├── README.md
├── pyproject.toml
└── .gitignore
```

I will await your approval before taking any action.
