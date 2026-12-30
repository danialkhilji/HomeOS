#!/bin/bash
# Back up the HomeOS database from the running backend container.
# Run it from the HomeOS folder. Backups go to ~/homeos-backups, or HOMEOS_BACKUP_DIR if set.

BACKUP_DIR="${HOMEOS_BACKUP_DIR:-$HOME/homeos-backups}"
TIMESTAMP=$(date +%Y-%m-%d)
BACKUP_FILE="$BACKUP_DIR/homeos-$TIMESTAMP.db"
KEEP_DAYS=7

mkdir -p "$BACKUP_DIR"

if ! docker compose ps --status running --services 2>/dev/null | grep -qx backend; then
    echo "Error: the HomeOS backend isn't running. Start it with: docker compose up -d"
    exit 1
fi

# SQLite's backup API gives a consistent copy even if the app writes at the same moment,
# which copying the file with cp doesn't
if docker compose exec -T backend python -c "
import sqlite3
source = sqlite3.connect('/app/data/homeos.db')
copy = sqlite3.connect('/tmp/homeos-backup.db')
source.backup(copy)
copy.close()
source.close()
" && docker compose cp backend:/tmp/homeos-backup.db "$BACKUP_FILE" >/dev/null 2>&1; then
    echo "Backup saved: $BACKUP_FILE"
else
    echo "Error: Backup failed"
    exit 1
fi
docker compose exec -T backend rm -f /tmp/homeos-backup.db

find "$BACKUP_DIR" -name "homeos-*.db" -mtime +$KEEP_DAYS -delete 2>/dev/null

BACKUP_COUNT=$(find "$BACKUP_DIR" -name "homeos-*.db" | wc -l | tr -d " ")
echo "Backups retained: $BACKUP_COUNT"
