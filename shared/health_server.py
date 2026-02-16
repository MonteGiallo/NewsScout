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
        try:
            if self.bot and self.bot.session:
                checks["bot"] = True
        except Exception as e:
            logger.error("Health check: Bot session error", extra={"error": str(e)})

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
