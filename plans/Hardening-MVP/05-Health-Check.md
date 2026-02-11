# Step 05: Health Check Endpoint

## Goal

HTTP /health endpoint for monitoring. Returns 200 if bot healthy (scheduler running, DB accessible), 503 if degraded. Runs alongside polling bot.

**Why Here**: Last step, verifies all components (config, logging, shutdown, DB) working together.

## Previous Context

Depends on: 01-Config-Management (settings.health_check_port), 02-Logging-Setup (logs health checks)

**Current State**: No monitoring capability, can't verify bot alive remotely

## Files

- interfaces/telegram/health.py (create)
- interfaces/telegram/bot.py (modify: run health server alongside polling)
- requirements.txt (modify: add aiohttp)

## Pre-Verification
````bash
git log -1  # Expect: commit from Step 04
pytest tests/
pip install aiohttp>=3.9.0  # Install dependency
````

## Implementation

**Update requirements.txt**:
````
aiohttp>=3.9.0,<4.0.0
````

**Create interfaces/telegram/health.py**:
````python
from aiohttp import web
import logging
import aiosqlite
from shared.config import settings

logger = logging.getLogger("newsscout")

class HealthCheck:
    def __init__(self, scheduler, bot):
        self.scheduler = scheduler
        self.bot = bot
        self.app = web.Application()
        self.app.router.add_get('/health', self.health_handler)
        self.runner = None
        self.site = None
    
    async def health_handler(self, request):
        """Health check endpoint"""
        checks = {
            "scheduler": False,
            "database": False,
            "bot": False
        }
        
        # Check scheduler
        if self.scheduler and self.scheduler.running:
            checks["scheduler"] = True
        
        # Check database
        try:
            async with aiosqlite.connect(str(settings.db_path)) as db:
                await db.execute("SELECT 1")
            checks["database"] = True
        except Exception as e:
            logger.error(f"Health check DB failed: {e}")
        
        # Check bot session
        if self.bot and not self.bot.session.closed:
            checks["bot"] = True
        
        # Overall health
        all_healthy = all(checks.values())
        status = 200 if all_healthy else 503
        
        logger.debug("Health check", extra={"status": status, "checks": checks})
        
        return web.json_response(
            {
                "status": "healthy" if all_healthy else "degraded",
                "checks": checks
            },
            status=status
        )
    
    async def start(self):
        """Start health check server"""
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(
            self.runner,
            '0.0.0.0',
            settings.health_check_port
        )
        await self.site.start()
        logger.info(f"Health check server started on port {settings.health_check_port}")
    
    async def stop(self):
        """Stop health check server"""
        if self.site:
            await self.site.stop()
        if self.runner:
            await self.runner.cleanup()
        logger.info("Health check server stopped")
````

**Modify interfaces/telegram/bot.py**:
````python
from interfaces.telegram.health import HealthCheck

# In shutdown() function:
async def shutdown(sig: signal.Signals):
    logger.info(f"Received signal {sig.name}, shutting down gracefully")
    
    # Stop health check first
    if _health_check:
        await _health_check.stop()
    
    # ... rest of shutdown
    
# In main():
async def main():
    global _scheduler, _bot, _health_check
    
    # ... existing initialization ...
    
    # Start health check server
    _health_check = HealthCheck(scheduler, bot)
    await _health_check.start()
    
    # Register signal handlers
    # ... existing code ...
    
    try:
        logger.info("Starting polling")
        await dp.start_polling(bot)
    except asyncio.CancelledError:
        logger.info("Polling cancelled")
    finally:
        await shutdown(signal.SIGTERM)
````

## Validation

**Health Endpoint Responds**:
````bash
# Start bot
python interfaces/telegram/bot.py &
BOT_PID=$!
sleep 5

# Check health
curl -s http://localhost:8080/health | jq
# Expect: {"status": "healthy", "checks": {"scheduler": true, "database": true, "bot": true}}

# Stop bot
kill -TERM $BOT_PID
````

**Degraded State Detection**:
````bash
# Start bot, stop scheduler manually (simulate failure)
python interfaces/telegram/bot.py &
BOT_PID=$!
sleep 5

# Scheduler will be running, so this simulates by checking during startup delay
# Better test: corrupt DB path in .env temporarily
# Expect: 503 status, checks show which component failed
````

**Health Check Logs**:
````bash
grep "Health check" logs/newsscout.log
# Expect: debug logs with status and checks
````

**Integration with Systemd** (reference for production):
````ini
# /etc/systemd/system/newsscout.service
[Unit]
Description=NewsScout Telegram Bot
After=network.target

[Service]
Type=simple
User=newsscout
WorkingDirectory=/opt/newsscout
ExecStart=/usr/bin/python3 interfaces/telegram/bot.py
Restart=on-failure
RestartSec=10s

# Health check monitoring
ExecStartPost=/bin/sleep 5
ExecStartPost=/usr/bin/curl -f http://localhost:8080/health || exit 1

[Install]
WantedBy=multi-user.target
````

**Tests Pass**:
````bash
pytest tests/
# Expect: 46 passing (no new tests, but no regressions)
````

## Clean State
````bash
git add -A
git commit -m "feat(hardening): add health check endpoint"
git checkout main
git merge hardening-mvp  # If all 5 steps successful
````

## Notes

- Health endpoint unauthenticated (monitoring tools need access)
- Port 8080 default, configurable via .env
- Returns 503 (Service Unavailable) not 500 (Internal Error) on degraded
- aiohttp server runs in same event loop as aiogram polling
- Systemd can use ExecStartPost with curl to verify startup
- Production monitoring: Uptime Robot, Prometheus, or systemd watchdog

## Post-Implementation Updates

[Agent fills after completion]