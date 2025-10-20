#!/bin/bash

# Database Backup Script for Yeneta
# Usage: ./backup_database.sh

# Load environment variables
set -a
source ../.env
set +a

# Configuration
BACKUP_DIR="backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/yeneta_db_${DATE}.sql"
DAYS_TO_KEEP=7

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo "========================================"
echo "Yeneta Database Backup Script"
echo "========================================"

# Create backup directory if it doesn't exist
mkdir -p $BACKUP_DIR

echo "Creating backup..."

# Perform backup
mysqldump -h $DB_HOST -u $DB_USER -p$DB_PASSWORD $DB_NAME > $BACKUP_FILE

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Backup created successfully${NC}"
    echo "Location: $BACKUP_FILE"
    
    # Compress backup
    gzip $BACKUP_FILE
    echo -e "${GREEN}✓ Backup compressed${NC}"
    
    # Delete old backups
    find $BACKUP_DIR -name "yeneta_db_*.sql.gz" -mtime +$DAYS_TO_KEEP -delete
    echo -e "${GREEN}✓ Old backups cleaned (kept last $DAYS_TO_KEEP days)${NC}"
    
    # Show backup size
    SIZE=$(du -h "${BACKUP_FILE}.gz" | cut -f1)
    echo "Backup size: $SIZE"
    
else
    echo -e "${RED}✗ Backup failed${NC}"
    exit 1
fi

echo "========================================"
echo "Backup completed successfully!"
echo "========================================"
