from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional

class Settings(BaseSettings):
    # Anthropic
    anthropic_api_key: str

    # Telegram
    telegram_bot_token: str

    # Search
    tavily_api_key: str
    news_api_key: str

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

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

settings = Settings()
