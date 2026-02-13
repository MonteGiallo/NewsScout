# Step 05: Health Check Endpoint + Backup Config Fix

## Goal

HTTP `/health` endpoint for monitoring. Returns 200 if bot healthy (scheduler running, DB accessible), 503 if degraded. Runs alongside polling bot in the same event loop.

**Secondary goal**: Fix `backup.py` hardcoded values (`BACKUP_DIR`, `RETENTION_DAYS`) to use `settings`, aligning with the "no hardcoded paths" rule from `00-General-View.md`. This is included here because both changes touch `shared/config.py` and `bot.py`, and should ship together.

**Why last step**: Verifies all previous components (config, logging, shutdown, DB) working together. The health endpoint is the final piece before deployment.

## Current State (from audit)

- `shared/health_server.py` does NOT exist
- `interfaces/telegram/health.py` does NOT exist
- `aiohttp` installed (3.13.3, in pyproject.toml) but unused in our code
- `settings.health_check_port = 8080` already defined in `shared/config.py` but unused
- `backup.py` has `BACKUP_DIR` and `RETENTION_DAYS` hardcoded at module level
- `bot.py` shutdown sequence: scheduler stop → bot session close → task cancel → gather
- Test baseline: 43 passing

## Architecture Decision

**Health server goes in `shared/health_server.py`**, NOT in `interfaces/telegram/`. Rationale: the health endpoint is production infrastructure (like backup and logging), not a Telegram-specific adapter. If we add a REST API or reactivate the voice interface, the same health server applies.

`bot.py` imports from `shared.health_server` and manages its lifecycle, just like it already does with `shared.backup` and `shared.logging_config`.

## Files

| Action | File | What |
|--------|------|------|
| CREATE | `shared/health_server.py` | aiohttp health endpoint |
| MODIFY | `shared/config.py` | Add `backup_dir` and `backup_retention_days` fields |
| MODIFY | `shared/backup.py` | Replace hardcoded constants with `settings` |
| MODIFY | `interfaces/telegram/bot.py` | Start/stop health server, update shutdown order |
| CREATE | `tests/shared/test_health_server.py` | Unit tests for health endpoint |

## Pre-Verification

```bash
git log -1  # Expect: commit from Step 04
pytest -k "not real_api" --tb=short  # Expect: 43 passing
```

## Implementation

### Part A: Fix backup.py config (5 min)

**A1. Add fields to `shared/config.py`**:

Add these two fields to the `Settings` class, after the existing `health_check_port` field:

```python
    # Backup
    backup_dir: Path = Path("backups")
    backup_retention_days: int = 7
```

**A2. Update `shared/backup.py`**:

Remove the module-level constants and use `settings` instead:

```python
# DELETE these two lines:
# BACKUP_DIR = Path(__file__).parent.parent / "backups"
# RETENTION_DAYS = 7

# UPDATE run_backup_task() to use settings:
async def run_backup_task() -> None:
    """The main coroutine for the backup job."""
    logger.info("[Backup] Starting daily backup task...")
    backup_path = await create_backup(settings.db_path, settings.backup_dir)
    if backup_path:
        await rotate_backups(settings.backup_dir, settings.backup_retention_days)
    logger.info("[Backup] Daily backup task finished.")
```

Note: `create_backup()` and `rotate_backups()` signatures stay the same — they already accept `backup_dir` and `retention_days` as parameters. Only `run_backup_task()` changes because it was the caller that used the hardcoded constants.

**A3. Verify backup tests still pass**:

```bash
pytest tests/ -k "backup and not real_api" --tb=short
```

### Part B: Create health server (15 min)

**B1. Create `shared/health_server.py`**:

```python
"""Lightweight HTTP health endpoint for production monitoring.

Runs an aiohttp server alongside the main bot process.
Returns 200 (healthy) or 503 (degraded) with component status.
"""

import logging
from aiohttp import web
import aiosqlite
from shared.config import settings

logger = logging.getLogger(__name__)


class HealthServer:
    """HTTP server exposing /health for external monitoring.

    Checks three components:
    - scheduler: APScheduler is running
    - database: SQLite responds to SELECT 1
    - bot: aiogram Bot session is open
    """

    def __init__(self, scheduler, bot):
        self.scheduler = scheduler
        self.bot = bot
        self._app = web.Application()
        self._app.router.add_get("/health", self._health_handler)
        self._runner = None

    async def _health_handler(self, request: web.Request) -> web.Response:
        """Health check handler. Returns 200 or 503 with JSON status."""
        checks = {
            "scheduler": False,
            "database": False,
            "bot": False,
        }

        # Scheduler check
        if self.scheduler and self.scheduler.running:
            checks["scheduler"] = True

        # Database check
        try:
            async with aiosqlite.connect(str(settings.db_path)) as db:
                await db.execute("SELECT 1")
            checks["database"] = True
        except Exception as e:
            logger.error("Health check: DB unreachable", extra={"error": str(e)})

        # Bot session check
        if self.bot and not self.bot.session.closed:
            checks["bot"] = True

        all_healthy = all(checks.values())
        status_code = 200 if all_healthy else 503

        logger.debug(
            "Health check",
            extra={"status": status_code, "checks": checks},
        )

        return web.json_response(
            {"status": "healthy" if all_healthy else "degraded", "checks": checks},
            status=status_code,
        )

    async def start(self) -> None:
        """Start the health HTTP server."""
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, "0.0.0.0", settings.health_check_port)
        await site.start()
        logger.info(
            "Health server started",
            extra={"port": settings.health_check_port},
        )

    async def stop(self) -> None:
        """Stop the health HTTP server and cleanup."""
        if self._runner:
            await self._runner.cleanup()
            logger.info("Health server stopped")
```

### Part C: Integrate into bot.py (10 min)

**C1. Add import** at top of `bot.py` (with other shared imports):

```python
from shared.health_server import HealthServer
```

**C2. Update `main()` function** — start health server BEFORE polling:

```python
async def main():
    # ... existing initialization (bot, dp, scheduler, handlers) ...

    # Avvia health server PRIMA del polling
    health_server = HealthServer(scheduler, bot)
    await health_server.start()

    # Registra signal handlers — passa health_server
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(
            sig,
            lambda s=sig: asyncio.create_task(
                shutdown(s, bot, scheduler, health_server)
            ),
        )

    try:
        logger.info("Starting polling")
        await dp.start_polling(bot)
    except asyncio.CancelledError:
        logger.info("Polling cancelled")
    finally:
        await shutdown(signal.SIGTERM, bot, scheduler, health_server)
```

**C3. Update `shutdown()` function** — health server stops LAST:

```python
async def shutdown(
    sig: signal.Signals,
    bot: Bot,
    scheduler: AsyncIOScheduler,
    health_server: HealthServer | None = None,
):
    """Graceful shutdown. Order matters:
    1. Stop scheduler (wait for running jobs to finish)
    2. Close bot session (stop accepting updates)
    3. Cancel remaining async tasks
    4. Stop health server LAST (so monitoring sees us shutting down)
    """
    logger.warning(f"Received stop signal {sig.name}, shutting down...")

    # 1. Stop scheduler
    if scheduler and scheduler.running:
        logger.info("Stopping scheduler, waiting for current jobs to finish...")
        scheduler.shutdown(wait=True)
        logger.info("Scheduler stopped.")

    # 2. Close bot session
    logger.info("Closing bot session...")
    await bot.session.close()
    logger.info("Bot session closed.")

    # 3. Cancel remaining tasks
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)

    # 4. Health server last — monitoring can observe shutdown in progress
    if health_server:
        await health_server.stop()

    logger.info("Shutdown complete.")
```

**CRITICAL — Shutdown order rationale**:
Lo health server deve spegnersi PER ULTIMO. Se lo spegni per primo, un load balancer o un watchdog systemd perde visibilità sul processo che sta ancora facendo cleanup. La sequenza corretta è:
1. Scheduler stop → non accetta nuovi job
2. Bot stop → non accetta nuovi update
3. Task cancel → drain delle operazioni in-flight
4. Health stop → solo quando tutto il resto è fermo

Questo è lo standard pattern per health endpoints in produzione (Kubernetes readiness probes, ECS health checks, systemd watchdog).

### Part D: Tests (10 min)

**D1. Create `tests/shared/test_health_server.py`**:

```python
"""Tests for the health check endpoint."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from aiohttp.test_utils import AioHTTPTestCase, unittest_run_loop
from aiohttp import web

# Patch settings prima dell'import per evitare .env validation
import os
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "000000000:fake-test-token")
os.environ.setdefault("ANTHROPIC_API_KEY", "fake-key")
os.environ.setdefault("TAVILY_API_KEY", "fake-key")
os.environ.setdefault("NEWS_API_KEY", "fake-key")

from shared.health_server import HealthServer


@pytest.fixture
def mock_scheduler():
    """Mock APScheduler."""
    scheduler = MagicMock()
    scheduler.running = True
    return scheduler


@pytest.fixture
def mock_bot():
    """Mock aiogram Bot with open session."""
    bot = MagicMock()
    bot.session = MagicMock()
    bot.session.closed = False
    return bot


@pytest.fixture
def mock_bot_closed():
    """Mock aiogram Bot with closed session."""
    bot = MagicMock()
    bot.session = MagicMock()
    bot.session.closed = True
    return bot


@pytest.fixture
def health_server(mock_scheduler, mock_bot):
    """HealthServer instance with mocked dependencies."""
    return HealthServer(mock_scheduler, mock_bot)


@pytest.mark.asyncio
async def test_health_returns_200_when_healthy(health_server):
    """All components healthy → 200."""
    from aiohttp.test_utils import TestClient, TestServer

    with patch("shared.health_server.aiosqlite") as mock_aiosqlite:
        # Mock DB connection context manager
        mock_conn = AsyncMock()
        mock_aiosqlite.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_aiosqlite.connect.return_value.__aexit__ = AsyncMock(return_value=False)

        async with TestClient(TestServer(health_server._app)) as client:
            resp = await client.get("/health")
            assert resp.status == 200
            data = await resp.json()
            assert data["status"] == "healthy"
            assert data["checks"]["scheduler"] is True
            assert data["checks"]["bot"] is True


@pytest.mark.asyncio
async def test_health_returns_503_when_scheduler_down(mock_bot):
    """Scheduler not running → 503 degraded."""
    scheduler = MagicMock()
    scheduler.running = False
    server = HealthServer(scheduler, mock_bot)

    with patch("shared.health_server.aiosqlite") as mock_aiosqlite:
        mock_conn = AsyncMock()
        mock_aiosqlite.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_aiosqlite.connect.return_value.__aexit__ = AsyncMock(return_value=False)

        from aiohttp.test_utils import TestClient, TestServer
        async with TestClient(TestServer(server._app)) as client:
            resp = await client.get("/health")
            assert resp.status == 503
            data = await resp.json()
            assert data["status"] == "degraded"
            assert data["checks"]["scheduler"] is False


@pytest.mark.asyncio
async def test_health_returns_503_when_bot_session_closed(mock_scheduler, mock_bot_closed):
    """Bot session closed → 503 degraded."""
    server = HealthServer(mock_scheduler, mock_bot_closed)

    with patch("shared.health_server.aiosqlite") as mock_aiosqlite:
        mock_conn = AsyncMock()
        mock_aiosqlite.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_aiosqlite.connect.return_value.__aexit__ = AsyncMock(return_value=False)

        from aiohttp.test_utils import TestClient, TestServer
        async with TestClient(TestServer(server._app)) as client:
            resp = await client.get("/health")
            assert resp.status == 503
            data = await resp.json()
            assert data["checks"]["bot"] is False
```

**D2. Run full test suite**:

```bash
pytest -k "not real_api" --tb=short -q
# Expect: 46+ passing (43 existing + 3 new health tests)
```

## Validation

**Health endpoint responds**:
```bash
# In un terminale
uv run python -m interfaces.telegram.bot &
BOT_PID=$!
sleep 5

# In un altro terminale
curl -s http://localhost:8080/health | python -m json.tool
# Expect: {"status": "healthy", "checks": {"scheduler": true, "database": true, "bot": true}}

# Shutdown pulito
kill -TERM $BOT_PID
# Nei log expect: scheduler stopped → bot session closed → tasks cancelled → health server stopped → shutdown complete
```

**Degraded state detection**:
```bash
# Test con DB_PATH invalido
DB_PATH=/tmp/nonexistent.db uv run python -m interfaces.telegram.bot &
sleep 5
curl -s http://localhost:8080/health | python -m json.tool
# Expect: 503, "database": false
```

**Shutdown order verification**:
```bash
# Avvia bot, poi SIGTERM
uv run python -m interfaces.telegram.bot &
BOT_PID=$!
sleep 5
kill -TERM $BOT_PID

# Verifica ordine nei log
grep -E "Stopping scheduler|Bot session closed|Health server stopped|Shutdown complete" logs/newsscout.log
# L'ordine DEVE essere: scheduler → bot → health → complete
```

**Tests pass**:
```bash
pytest -k "not real_api" --tb=short -q
# Expect: 46+ passing, 0 failures
```

## Deployment Artifacts (Reference)

Questi non sono parte dell'implementazione dello step 05, ma sono i deliverable finali del milestone Hardening MVP. Da creare DOPO che tutti i test passano.

### Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Installa uv per package management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copia dependency files prima (layer caching)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Copia codice
COPY . .

# Crea directory per dati persistenti
RUN mkdir -p /data/backups /data/logs

# Environment per produzione
ENV DB_PATH=/data/newsscout.db \
    BACKUP_DIR=/data/backups \
    LOG_FILE=/data/logs/newsscout.log \
    HEALTH_CHECK_PORT=8080

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

CMD ["uv", "run", "python", "-m", "interfaces.telegram.bot"]
```

### docker-compose.yml

```yaml
version: "3.8"
services:
  newsscout:
    build: .
    restart: unless-stopped
    env_file: .env
    volumes:
      - newsscout-data:/data
    ports:
      - "8080:8080"  # Health check (opzionale, per monitoring esterno)
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 5s
      retries: 3

volumes:
  newsscout-data:
```

### systemd unit (alternativa bare-metal)

```ini
[Unit]
Description=NewsScout Telegram Bot
After=network.target

[Service]
Type=simple
User=newsscout
WorkingDirectory=/opt/newsscout
ExecStart=/opt/newsscout/.venv/bin/python -m interfaces.telegram.bot
Restart=on-failure
RestartSec=10s
KillSignal=SIGTERM
TimeoutStopSec=30

# Environment
EnvironmentFile=/opt/newsscout/.env

# Salute
ExecStartPost=/bin/sleep 5
ExecStartPost=/usr/bin/curl -f http://localhost:8080/health

[Install]
WantedBy=multi-user.target
```

## Clean State

```bash
git add -A
git commit -m "feat(hardening): step 05 - health check endpoint + backup config fix"
```

## CLAUDE.md Updates

After implementation, update CLAUDE.md:

1. In "Production infrastructure (shared/)" section, add:
   - `health_server.py`: HTTP health endpoint (aiohttp, port 8080). Checks scheduler, database, bot session. Returns 200/503.

2. In "Telegram interface" current implementation list, add:
   - 12. Health check endpoint (`shared/health_server.py`) with production shutdown order

3. Change "Hardening MVP status" from "step 05 pending" to "all 5 steps complete"

4. In "Storage & Infrastructure" env vars, add:
   - `BACKUP_DIR` — backup directory path (default: `backups`)
   - `BACKUP_RETENTION_DAYS` — days to keep backups (default: `7`)

## Post-Implementation Checklist

- [ ] `shared/health_server.py` created and working
- [ ] `shared/config.py` has `backup_dir` and `backup_retention_days` fields
- [ ] `shared/backup.py` uses `settings` instead of hardcoded constants
- [ ] `bot.py` starts health server before polling
- [ ] `bot.py` shutdown order: scheduler → bot → tasks → health server (LAST)
- [ ] 46+ tests passing
- [ ] `curl localhost:8080/health` returns 200
- [ ] CLAUDE.md updated
- [ ] Git committed on `hardening-mvp` branch