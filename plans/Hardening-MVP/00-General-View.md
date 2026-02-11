# Hardening MVP - Production Readiness

## Feature Overview

Transform NewsScout from functional prototype to production-ready deployment. Addresses technical debt: hardcoded paths, console logging, uncontrolled shutdown, no backup strategy, no monitoring endpoint.

**End State**: Bot deployable to VPS with systemd, configurable via .env, proper logging/monitoring, graceful shutdown, automated backups.

## Step Sequence

01-Config-Management → 02-Logging-Setup → 03-Graceful-Shutdown → 04-Backup-Strategy → 05-Health-Check

Dependencies: Config must exist before logging paths. Logging before shutdown (logs cleanup). All before health check (verifies all components).

## Global Rules - USE

**Libraries**:
- pydantic-settings>=2.0.0,<3.0.0 (config management)
- aiohttp>=3.9.0,<4.0.0 (health check HTTP server)
- python-dotenv>=1.0.0,<2.0.0 (if not already present)

**Patterns**:
- DDD architecture: config in /shared, health in /interfaces/telegram
- Type hints required (mypy strict)
- Async/await for all I/O
- Context managers for resources (DB, files)
- Pydantic BaseSettings for config validation

**Style**:
- Log structured data: logger.info("event_name", extra={"key": "value"})
- Fail fast on missing critical config
- Exit codes: 0 success, 1 config error, 2 runtime error

## Global Rules - AVOID

- Environment variables accessed directly via os.getenv() (use pydantic Settings)
- Print statements for logging
- Blocking I/O in async context
- Hardcoded paths anywhere
- Silent failures (always log errors)

## Dependencies

Update requirements.txt:
````
pydantic-settings>=2.0.0,<3.0.0
aiohttp>=3.9.0,<4.0.0
python-dotenv>=1.0.0,<2.0.0
````

## Project Context

**Files to Reference**:
- ~/projects/newsscout/memory/user_store.py (DB_PATH currently hardcoded)
- ~/projects/newsscout/interfaces/telegram/bot.py (entry point, main() function)
- ~/projects/newsscout/interfaces/telegram/notifications.py (scheduler with hardcoded interval)
- ~/projects/newsscout/.env (existing secrets, will expand)

**Current Architecture**:
- /agent/core.py - NO MODIFICATIONS (shared with voice bot)
- /interfaces/telegram/ - adapter layer
- /memory/ - persistence
- /shared/ - utilities (config will go here)

**Agent Logs**: 
- CLAUDE.md for session context
- GEMINI.md if using both agents

## Testing

**Per-Step Verification**:
- 01: pytest tests/ (existing tests still pass)
- 02: Check logs/newsscout.log created, rotates at 10MB
- 03: Send SIGTERM, verify clean shutdown logs
- 04: Run backup script, check /var/backups/newsscout/
- 05: curl localhost:8080/health, expect 200 OK

**Integration Tests** (after 03):
- Start bot → send message → graceful stop → verify no errors

**End-to-End** (after 05):
- Deploy with systemd
- Verify all features work
- Check health endpoint
- Trigger backup
- Review logs

## Rollback

**Git Workflow**:
````bash
git checkout -b hardening-mvp
# After each step:
git add -A && git commit -m "feat(hardening): step-NN description"
````

**Branch Merge**: Only merge to main after all 5 steps pass E2E test

**Deployment**: Test on staging VPS before production

## Configuration Reference

**.env Structure** (after completion):
````
# Telegram
TELEGRAM_BOT_TOKEN=...
TAVILY_API_KEY=...
ANTHROPIC_API_KEY=...

# Storage
DB_PATH=/var/lib/newsscout/data.db

# Scheduler
SCHEDULER_INTERVAL=1800

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/newsscout/newsscout.log
LOG_MAX_BYTES=10485760
LOG_BACKUP_COUNT=5

# Health Check
HEALTH_CHECK_PORT=8080
````