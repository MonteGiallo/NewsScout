# Step 01: Config Management

## Goal

Centralize all configuration in .env file with pydantic validation. Eliminates hardcoded DB_PATH, scheduler interval, future-proofs for deployment environments.

**Why Here**: Foundation for all subsequent steps. Logging paths, health check port all come from config.

## Previous Context

Depends on: None (first step)

**Current State**:
- DB_PATH hardcoded in memory/user_store.py
- SCHEDULER_INTERVAL hardcoded in interfaces/telegram/notifications.py
- Some secrets in .env, others scattered

## Files

- shared/config.py (create)
- .env (modify: add new variables)
- memory/user_store.py (modify: import settings)
- interfaces/telegram/notifications.py (modify: use settings.scheduler_interval)
- interfaces/telegram/bot.py (modify: validate config on startup)

## Pre-Verification
````bash
pwd  # Expect: ~/projects/newsscout
git status  # Expect: clean, on main or feature branch
pytest tests/  # Expect: 46 passing
````

## Implementation

**Create shared/config.py**:
````python
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str
    tavily_api_key: str
    anthropic_api_key: str
    
    # Storage
    db_path: Path = Path("memory/newsscout.db")
    
    # Scheduler
    scheduler_interval: int = 1800  # 30min default
    
    # Logging (prepared for Step 02)
    log_level: str = "INFO"
    log_file: Path = Path("logs/newsscout.log")
    log_max_bytes: int = 10485760  # 10MB
    log_backup_count: int = 5
    
    # Health Check (prepared for Step 05)
    health_check_port: int = 8080
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

settings = Settings()
````

**Update .env**:
````bash
# Add new variables (keep existing secrets)
DB_PATH=memory/newsscout.db
SCHEDULER_INTERVAL=1800
LOG_LEVEL=INFO
LOG_FILE=logs/newsscout.log
LOG_MAX_BYTES=10485760
LOG_BACKUP_COUNT=5
HEALTH_CHECK_PORT=8080
````

**Modify memory/user_store.py**:
- Remove: `DB_PATH = "memory/newsscout.db"`
- Add import: `from shared.config import settings`
- Replace all `DB_PATH` references with `str(settings.db_path)`

**Modify interfaces/telegram/notifications.py**:
- Add import: `from shared.config import settings`
- Replace: `scheduler.add_job(..., trigger=IntervalTrigger(seconds=1800))` with `trigger=IntervalTrigger(seconds=settings.scheduler_interval)`

**Modify interfaces/telegram/bot.py**:
Add config validation in main():
````python
from shared.config import settings

async def main():
    try:
        # Validate critical config on startup
        assert settings.telegram_bot_token, "TELEGRAM_BOT_TOKEN missing"
        assert settings.db_path, "DB_PATH missing"
        logger.info(f"Config loaded: DB={settings.db_path}, Scheduler={settings.scheduler_interval}s")
    except Exception as e:
        logger.error(f"Config validation failed: {e}")
        sys.exit(1)
    
    # ... rest of main()
````

## Validation

**Config Loads Successfully**:
````bash
python -c "from shared.config import settings; print(settings.db_path)"
# Expect: memory/newsscout.db
````

**Bot Starts**:
````bash
python interfaces/telegram/bot.py
# Expect: "Config loaded: DB=..." in output
# Ctrl+C to stop
````

**Tests Pass**:
````bash
pytest tests/
# Expect: 46 passing (no regressions)
````

## Clean State
````bash
git add -A
git commit -m "feat(hardening): centralize config with pydantic settings"
````

## Notes

- Path objects auto-create parent dirs when used with aiosqlite/logging
- Settings validated once at import, fail-fast on missing vars
- Step 02 will use log_file/log_max_bytes from settings
- Step 05 will use health_check_port

## Post-Implementation Updates

[Agent fills after completion]

- **Pydantic Validation**: `pydantic-settings` is strict by default and will raise errors for environment variables present in `.env` but not defined in the `Settings` class. The `Settings` model had to be updated to include all variables from `.env.example` to prevent validation failures. Voice-related keys were marked as `Optional` to allow the Telegram bot to run without them.
- **Test Fixture Refactoring**: The existing tests relied on patching a `DB_PATH` constant in multiple modules. After centralizing config, this approach failed. The tests were updated to use `pytest`'s `monkeypatch` fixture to override `settings.db_path` directly. This is a cleaner pattern that works with the new config system. Example from `tests/memory/test_user_store.py`:
  ```python
  @pytest_asyncio.fixture
  async def test_db(tmp_path, monkeypatch):
      from shared.config import settings
      monkeypatch.setattr(settings, "db_path", tmp_path / "test.db")
      await init_db()
      yield settings.db_path
  ```
- **Command Execution**: All python scripts and `pytest` must be run via `uv run` (e.g., `uv run pytest tests/`) to ensure they execute within the project's virtual environment and have access to all installed dependencies. A direct call to `pytest` failed because `pytest-asyncio` was not found in the global path.