# metadata

- **Task ID:** 01-livekit-integration-01
- **Date:** 2026-02-09
- **Author:** Gemini

# Context

- **Link to Parent:** [00_OVERVIEW.md](./00_OVERVIEW.md)

## Assumptions
- Python 3.12+ installato
- `uv` configurato nel progetto
- `.env` esiste

# Goal

- Install all required dependencies for the LiveKit voice interface and create the basic file structure.

# Key Files

- `pyproject.toml`
- `uv.lock`
- `interfaces/voice/__init__.py`
- `interfaces/voice/worker.py`
- `interfaces/voice/plugins.py`
- `.env.example`

# Step-by-Step Instructions

1.  **Install Dependencies:** Add the required LiveKit and plugin packages to the project using `uv`.
2.  **Create Module:** Create the `interfaces/voice` directory and add an `__init__.py` to make it a Python module.
3.  **Create Worker Files:** Create the empty `worker.py` and `plugins.py` files.
4.  **Update Environment:** Add placeholders for LiveKit API keys and other necessary secrets to the `.env.example` file.

## Verification
```bash
uv add "livekit-agents~=1.3" livekit-plugins-anthropic livekit-plugins-deepgram livekit-plugins-silero

```

**Expected Output:**
```
Updated pyproject.toml
Added: livekit-agents v0.x.x
...
Updated uv.lock
```

**File Tree After:**
```
interfaces/
└── voice/
    ├── __init__.py
    ├── worker.py
    └── plugins.py
```
# Critical Rules

- Ensure all files are created in the correct directories as specified.
- Do not add any code to the Python files yet. They should be empty.
