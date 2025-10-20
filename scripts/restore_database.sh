#!/bin/bash

# Database Restore Script for Yeneta
# Usage: ./restore_database.sh <backup_file>

# Load environment variables
set -a
source ../.env
set +a

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "========================================"
echo "Yeneta Database Restore Script"
echo "========================================"

# Check if backup file is provided
if [ -z "$1" ]; then
    echo -e "${RED}Error: No backup file specified${NC}"
    echo "Usage: ./restore_database.sh <backup_file>"
    echo ""
    echo "Available backups:"
    ls -lh backups/yeneta_db_*.sql.gz 2>/dev/null || echo "No backups found"
    exit 1
fi

BACKUP_FILE=$1

# Check if file exists
if [ ! -f "$BACKUP_FILE" ]; then
    echo -e "${RED}Error: Backup file not found: $BACKUP_FILE${NC}"
    exit 1
fi

# Confirmation
echo -e "${YELLOW}WARNING: This will replace all data in the database!${NC}"
echo "Database: $DB_NAME"
echo "Backup file: $BACKUP_FILE"
echo ""
read -p "Are you sure you want to continue? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo "Restore cancelled"
    exit 0
fi

echo ""
echo "Starting restore..."

# Decompress if needed
if [[ $BACKUP_FILE == *.gz ]]; then
    echo "Decompressing backup..."
    gunzip -c $BACKUP_FILE > temp_restore.sql
    RESTORE_FILE="temp_restore.sql"
else
    RESTORE_FILE=$BACKUP_FILE
fi

# Drop existing database and recreate
echo "Recreating database..."
mysql -h $DB_HOST -u $DB_USER -p$DB_PASSWORD -e "DROP DATABASE IF EXISTS $DB_NAME;"
mysql -h $DB_HOST -u $DB_USER -p$DB_PASSWORD -e "CREATE DATABASE $DB_NAME CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# Restore backup
echo "Restoring data..."
mysql -h $DB_HOST -u $DB_USER -p$DB_PASSWORD $DB_NAME < $RESTORE_FILE

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Database restored successfully${NC}"
    
    # Cleanup temp file
    if [ "$RESTORE_FILE" = "temp_restore.sql" ]; then
        rm temp_restore.sql
    fi
    
    echo ""
    echo "Next steps:"
    echo "1. Run migrations: python manage.py migrate"
    echo "2. Restart the application"
else
    echo -e "${RED}✗ Restore failed${NC}"
    
    # Cleanup temp file
    if [ "$RESTORE_FILE" = "temp_restore.sql" ]; then
        rm temp_restore.sql
    fi
    
    exit 1
fi

echo "========================================"
echo "Restore completed successfully!"
echo "========================================"
