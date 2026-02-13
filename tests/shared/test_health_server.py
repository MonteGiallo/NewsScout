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
