"""Automated SQLite backup with retention policy.

This module provides functions to:
- Create a safe backup of the SQLite database using the online backup API.
- Rotate old backups, keeping only a specified number of recent files.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiosqlite

from shared.config import settings

logger = logging.getLogger(__name__)


async def create_backup(db_path: Path, backup_dir: Path) -> Path | None:
    """Creates a timestamped backup of the SQLite database.

    Args:
        db_path: Path to the source SQLite database file.
        backup_dir: Directory where the backup file will be stored.

    Returns:
        The path to the created backup file, or None if failed.
    """
    if not db_path.exists():
        logger.error(f"[Backup] Source database not found at {db_path}")
        return None

    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_filename = f"newsscout_{timestamp}.db"
    backup_path = backup_dir / backup_filename

    try:
        async with aiosqlite.connect(str(db_path)) as src_db:
            async with aiosqlite.connect(str(backup_path)) as dest_db:
                logger.info(f"[Backup] Starting backup of {db_path} to {backup_path}...")
                await src_db.backup(dest_db)
                logger.info(f"[Backup] Backup created successfully: {backup_path}")
        return backup_path
    except Exception:
        logger.exception(f"[Backup] Failed to create backup for {db_path}")
        return None


async def rotate_backups(backup_dir: Path, retention_days: int) -> int:
    """Deletes old backups from the specified directory.

    Args:
        backup_dir: The directory containing the backups.
        retention_days: How many days of backups to keep.

    Returns:
        The number of deleted backup files.
    """
    if not backup_dir.is_dir():
        logger.warning(f"[Backup] Backup directory not found: {backup_dir}")
        return 0

    deleted_count = 0
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=retention_days)

    for backup_file in backup_dir.glob("newsscout_*.db"):
        try:
            # Extract timestamp from filename
            timestamp_str = backup_file.name.replace("newsscout_", "").replace(".db", "")
            backup_date = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S").replace(tzinfo=timezone.utc)

            if backup_date < cutoff_date:
                backup_file.unlink()
                deleted_count += 1
                logger.info(f"[Backup] Deleted old backup: {backup_file.name}")
        except (ValueError, IndexError):
            logger.warning(f"[Backup] Could not parse timestamp from {backup_file.name}, skipping.")
            continue

    if deleted_count > 0:
        logger.info(f"[Backup] Rotation complete. Deleted {deleted_count} old backups.")
    else:
        logger.info("[Backup] Rotation check: No old backups to delete.")

    return deleted_count


async def run_backup_task() -> None:
    """The main coroutine for the backup job."""
    logger.info("[Backup] Starting daily backup task...")
    backup_path = await create_backup(settings.db_path, settings.backup_dir)
    if backup_path:
        await rotate_backups(settings.backup_dir, settings.backup_retention_days)
    logger.info("[Backup] Daily backup task finished.")

