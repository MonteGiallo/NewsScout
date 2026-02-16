# Step 04: Backup Strategy

## Goal

Automated SQLite backup script with 7-day retention. SQLite-safe backup (handles WAL mode), executable script, cron job instructions.

**Why Here**: Independent of bot runtime, can test without running bot. Before health check (health check doesn't verify backups).

## Previous Context

Depends on: 01-Config-Management (knows DB_PATH from settings)

**Current State**: No backup mechanism, data loss on corruption

## Files

- scripts/backup_db.sh (create)
- scripts/restore_db.sh (create)
- docs/DEPLOYMENT.md (create: backup section)

## Pre-Verification
````bash
git log -1  # Expect: commit from Step 03
which sqlite3  # Expect: path to sqlite3 binary
mkdir -p /tmp/newsscout-backups  # Test backup location
````

## Implementation

**Create scripts/backup_db.sh**:
````bash
#!/bin/bash
set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"

# Load DB_PATH from .env
if [ ! -f "$ENV_FILE" ]; then
    echo "Error: .env file not found at $ENV_FILE"
    exit 1
fi

DB_PATH=$(grep "^DB_PATH=" "$ENV_FILE" | cut -d'=' -f2)
if [ -z "$DB_PATH" ]; then
    echo "Error: DB_PATH not found in .env"
    exit 1
fi

# Resolve relative path
if [[ "$DB_PATH" != /* ]]; then
    DB_PATH="$PROJECT_ROOT/$DB_PATH"
fi

# Backup configuration
BACKUP_DIR="${BACKUP_DIR:-/var/backups/newsscout}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/newsscout_$DATE.db"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Verify source database exists
if [ ! -f "$DB_PATH" ]; then
    echo "Error: Database not found at $DB_PATH"
    exit 1
fi

# SQLite-safe backup (handles WAL mode)
echo "Backing up $DB_PATH to $BACKUP_FILE"
sqlite3 "$DB_PATH" ".backup '$BACKUP_FILE'"

# Verify backup
if [ ! -f "$BACKUP_FILE" ]; then
    echo "Error: Backup failed, file not created"
    exit 1
fi

BACKUP_SIZE=$(stat -f%z "$BACKUP_FILE" 2>/dev/null || stat -c%s "$BACKUP_FILE")
echo "Backup created: $BACKUP_FILE ($BACKUP_SIZE bytes)"

# Delete old backups
echo "Cleaning backups older than $RETENTION_DAYS days"
find "$BACKUP_DIR" -name "newsscout_*.db" -type f -mtime +$RETENTION_DAYS -delete

# List current backups
echo "Current backups:"
ls -lh "$BACKUP_DIR"/newsscout_*.db 2>/dev/null || echo "No backups found"

exit 0
````

**Create scripts/restore_db.sh**:
````bash
#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"

# Load DB_PATH
DB_PATH=$(grep "^DB_PATH=" "$ENV_FILE" | cut -d'=' -f2)
if [[ "$DB_PATH" != /* ]]; then
    DB_PATH="$PROJECT_ROOT/$DB_PATH"
fi

# Validate input
if [ $# -ne 1 ]; then
    echo "Usage: $0 <backup_file>"
    echo "Example: $0 /var/backups/newsscout/newsscout_20240215_030000.db"
    exit 1
fi

BACKUP_FILE="$1"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Error: Backup file not found: $BACKUP_FILE"
    exit 1
fi

# Backup current database before restore
CURRENT_BACKUP="${DB_PATH}.before_restore.$(date +%s)"
echo "Creating safety backup: $CURRENT_BACKUP"
cp "$DB_PATH" "$CURRENT_BACKUP"

# Restore
echo "Restoring $BACKUP_FILE to $DB_PATH"
cp "$BACKUP_FILE" "$DB_PATH"

echo "Restore complete. Original saved to: $CURRENT_BACKUP"
exit 0
````

**Make scripts executable**:
````bash
chmod +x scripts/backup_db.sh
chmod +x scripts/restore_db.sh
````

**Create docs/DEPLOYMENT.md**:
````markdown
# Deployment Guide

## Backup Strategy

### Automated Backups

Add to crontab:
```bash
crontab -e
# Add line:
0 3 * * * /path/to/newsscout/scripts/backup_db.sh
```

Runs daily at 3:00 AM, keeps 7 days retention.

### Manual Backup
```bash
./scripts/backup_db.sh
```

### Restore from Backup
```bash
./scripts/restore_db.sh /var/backups/newsscout/newsscout_YYYYMMDD_HHMMSS.db
```

### Backup Location

Default: `/var/backups/newsscout/`
Override: `BACKUP_DIR=/custom/path ./scripts/backup_db.sh`

### Retention Policy

Default: 7 days
Override: `RETENTION_DAYS=14 ./scripts/backup_db.sh`
````

## Validation

**Manual Backup Works**:
````bash
BACKUP_DIR=/tmp/newsscout-backups ./scripts/backup_db.sh
# Expect: "Backup created: /tmp/newsscout-backups/newsscout_YYYYMMDD_HHMMSS.db"
ls -lh /tmp/newsscout-backups/
````

**Retention Cleanup**:
````bash
# Create old backup
touch -t 202401010000 /tmp/newsscout-backups/newsscout_old.db
BACKUP_DIR=/tmp/newsscout-backups RETENTION_DAYS=7 ./scripts/backup_db.sh
# Expect: newsscout_old.db deleted
ls /tmp/newsscout-backups/newsscout_old.db
# Expect: file not found
````

**Restore Works**:
````bash
# Create test backup
BACKUP_DIR=/tmp/newsscout-backups ./scripts/backup_db.sh
BACKUP_FILE=$(ls -t /tmp/newsscout-backups/newsscout_*.db | head -1)

# Restore
./scripts/restore_db.sh "$BACKUP_FILE"
# Expect: "Restore complete"
````

## Clean State
````bash
# Clean test backups
rm -rf /tmp/newsscout-backups
git add -A
git commit -m "feat(hardening): add automated backup strategy"
````

## Notes

- Backup script loads DB_PATH from .env (no hardcoding)
- SQLite .backup command handles WAL mode (safer than `cp`)
- Restore creates safety backup before overwriting
- Cron job requires absolute paths in production
- Test restore process regularly (backups useless if restore fails)

## Post-Implementation Updates

[Agent fills after completion]