from pathlib import Path
from typing import Optional

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Anthropic
    anthropic_api_key: Optional[str] = None

    # Telegram (optional for voice-only deployment)
    telegram_bot_token: Optional[str] = None

    # Search (optional for voice-only deployment)
    tavily_api_key: Optional[str] = None
    news_api_key: Optional[str] = None

    # Voice Interface (optional for telegram-only deployment)
    livekit_api_key: Optional[str] = None
    livekit_api_secret: Optional[str] = None
    livekit_url: Optional[str] = None
    deepgram_api_key: Optional[str] = None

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

    # Backup
    backup_dir: Path = Path("backups")
    backup_retention_days: int = 7

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")


SURFACE_REQUIREMENTS: dict[str, list[str]] = {
    "cli": ["anthropic_api_key", "news_api_key"],
    "telegram": [
        "anthropic_api_key",
        "telegram_bot_token",
        "tavily_api_key",
        "news_api_key",
    ],
    "voice": [
        "anthropic_api_key",
        "news_api_key",
        "livekit_api_key",
        "livekit_api_secret",
        "livekit_url",
        "deepgram_api_key",
    ],
}

SURFACE_TIERS = {"cli": "primary", "telegram": "optional", "voice": "deferred"}


def required_env_for(surface: str) -> list[str]:
    """Return the required settings fields for a supported surface."""
    try:
        return list(SURFACE_REQUIREMENTS[surface])
    except KeyError as exc:
        raise ValueError(f"Unknown surface: {surface}") from exc


def _is_missing_config_value(value: Optional[str]) -> bool:
    return value in (None, "")


def validate_adapter_config(adapter: str) -> None:
    """Validate required config for a specific adapter.

    Args:
        adapter: Name of the surface to validate ("cli", "telegram", or "voice")

    Raises:
        ValueError: If any required fields for the surface are missing

    Example:
        >>> validate_adapter_config("cli")       # Checks anthropic_api_key, news_api_key
        >>> validate_adapter_config("telegram")  # Checks Anthropic, Telegram, and search keys
        >>> validate_adapter_config("voice")     # Checks Anthropic, NewsAPI, and voice keys
    """
    required = required_env_for(adapter)
    missing = [field for field in required if _is_missing_config_value(getattr(settings, field))]
    if missing:
        raise ValueError(f"{adapter} adapter requires: {', '.join(missing)}")


settings = Settings()
