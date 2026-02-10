# metadata

- **Task ID:** 01-livekit-integration-03
- **Date:** 2026-02-09
- **Author:** Gemini

# Context

- **Link to Parent:** [02_implement_worker.md](./02_implement_worker.md)

# Learnings from Step 02

**Worker API:**
- `start_worker()` è sincrono (LiveKit SDK 1.4.1)
- Chiamare con `cli.run_app(server)` direttamente
- Import: `from interfaces.voice.worker import server`

**Settings:**
- Import diretto: `from config.settings import VARIABLE`
- Non esiste oggetto `settings` singleton

# Assumptions
- Step 02 completato (`worker.py` funzionante)
- `main.py` già usa un CLI framework (Typer/Click)

# Goal

- Create a CLI entry point in `main.py` to launch the LiveKit voice worker.

# Key Files

- `main.py`
- `interfaces/voice/worker.py`

# Step-by-Step Instructions

1.  **Import Worker:** Import the necessary components from `from interfaces.voice.worker import` into `main.py`.
2.  **Add CLI Command:** Use a CLI framework (like Typer, which may already be in use) to add a new command: `voice`.
3.  **Implement Command Logic:** The function associated with the `voice` command should:
    a. Initialize the application settings to load the required API keys.
    b. Create an instance of the LiveKit worker.
    c. Start the worker, causing it to connect to the LiveKit server and begin processing audio.
4.  **Graceful Shutdown:** Ensure the worker can be stopped gracefully (e.g., with Ctrl+C).

# Verification

After implementing the changes, the new CLI command should be available. Verify its existence with:
```bash
python main.py --help
```
And verify that the worker can be launched (it may fail if not fully configured, but the command should exist):
```bash
python main.py voice
```

# Critical Rules

- The `voice` command must be a separate, distinct command and should not interfere with other existing commands.
- The command should properly load configuration before initializing any part of the LiveKit worker.