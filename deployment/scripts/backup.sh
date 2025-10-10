#!/bin/bash
set -e

# Baseball Analytics System - Backup Script
# This script creates backups of the application data and database

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Configuration
APP_NAME="baseball-analytics"
BACKUP_BASE_DIR="/var/backups/$APP_NAME"
DATA_DIR="/app/data"
LOGS_DIR="/app/logs"
CONFIG_DIR="/app"
RETENTION_DAYS=30

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# Create backup directory
create_backup_dir() {
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_DIR="$BACKUP_BASE_DIR/$TIMESTAMP"
    
    log "Creating backup directory: $BACKUP_DIR"
    sudo mkdir -p "$BACKUP_DIR"
    
    echo "$BACKUP_DIR"
}

# Backup database
backup_database() {
    local backup_dir=$1
    
    log "Backing up database..."
    
    # SQLite database backup
    if [ -f "$DATA_DIR/baseball_analytics.db" ]; then
        sudo cp "$DATA_DIR/baseball_analytics.db" "$backup_dir/"
        sudo sqlite3 "$DATA_DIR/baseball_analytics.db" ".backup '$backup_dir/baseball_analytics_backup.db'"
        success "Database backed up"
    else
        log "No database file found at $DATA_DIR/baseball_analytics.db"
    fi
    
    # Backup data quality logs
    if [ -d "/app/data_quality_logs" ]; then
        sudo cp -r "/app/data_quality_logs" "$backup_dir/"
        success "Data quality logs backed up"
    fi
}

# Backup configuration files
backup_config() {
    local backup_dir=$1
    
    log "Backing up configuration files..."
    
    # Environment file
    if [ -f "$CONFIG_DIR/.env" ]; then
        sudo cp "$CONFIG_DIR/.env" "$backup_dir/"
        success "Environment configuration backed up"
    fi
    
    # Application configuration
    if [ -f "$CONFIG_DIR/config.py" ]; then
        sudo cp "$CONFIG_DIR/config.py" "$backup_dir/"
        success "Application configuration backed up"
    fi
    
    # Docker configuration
    if [ -f "$PROJECT_ROOT/deployment/docker/docker-compose.yml" ]; then
        sudo mkdir -p "$backup_dir/deployment"
        sudo cp -r "$PROJECT_ROOT/deployment" "$backup_dir/"
        success "Deployment configuration backed up"
    fi
}

# Backup logs
backup_logs() {
    local backup_dir=$1
    
    log "Backing up logs..."
    
    if [ -d "$LOGS_DIR" ]; then
        sudo mkdir -p "$backup_dir/logs"
        sudo cp -r "$LOGS_DIR"/* "$backup_dir/logs/" 2>/dev/null || true
        success "Application logs backed up"
    fi
    
    # Nginx logs (if available)
    if [ -d "/var/log/nginx" ]; then
        sudo mkdir -p "$backup_dir/nginx_logs"
        sudo cp /var/log/nginx/access.log* "$backup_dir/nginx_logs/" 2>/dev/null || true
        sudo cp /var/log/nginx/error.log* "$backup_dir/nginx_logs/" 2>/dev/null || true
        success "Nginx logs backed up"
    fi
}

# Create backup manifest
create_manifest() {
    local backup_dir=$1
    
    log "Creating backup manifest..."
    
    cat > "/tmp/backup_manifest.txt" << EOF
Baseball Analytics System Backup
Created: $(date)
Backup Directory: $backup_dir
Hostname: $(hostname)
User: $(whoami)

Contents:
$(sudo find "$backup_dir" -type f -exec ls -lh {} \; | awk '{print $9, $5}')

Database Info:
$(if [ -f "$backup_dir/baseball_analytics.db" ]; then
    echo "Database size: $(sudo du -h "$backup_dir/baseball_analytics.db" | cut -f1)"
    echo "Tables:"
    sudo sqlite3 "$backup_dir/baseball_analytics.db" ".tables"
fi)

System Info:
Disk Usage: $(df -h "$BACKUP_BASE_DIR" | tail -1)
Memory Usage: $(free -h | grep Mem)
EOF
    
    sudo mv "/tmp/backup_manifest.txt" "$backup_dir/backup_manifest.txt"
    success "Backup manifest created"
}

# Compress backup
compress_backup() {
    local backup_dir=$1
    local backup_name=$(basename "$backup_dir")
    
    log "Compressing backup..."
    
    cd "$BACKUP_BASE_DIR"
    sudo tar -czf "${backup_name}.tar.gz" "$backup_name"
    sudo rm -rf "$backup_name"
    
    success "Backup compressed to ${backup_name}.tar.gz"
}

# Cleanup old backups
cleanup_old_backups() {
    log "Cleaning up old backups (keeping last $RETENTION_DAYS days)..."
    
    if [ -d "$BACKUP_BASE_DIR" ]; then
        sudo find "$BACKUP_BASE_DIR" -name "*.tar.gz" -mtime +$RETENTION_DAYS -delete
        sudo find "$BACKUP_BASE_DIR" -type d -mtime +$RETENTION_DAYS -exec rm -rf {} + 2>/dev/null || true
        success "Old backups cleaned up"
    fi
}

# Verify backup
verify_backup() {
    local backup_file=$1
    
    log "Verifying backup..."
    
    if [ -f "$backup_file" ]; then
        # Test archive integrity
        if sudo tar -tzf "$backup_file" > /dev/null 2>&1; then
            success "Backup archive is valid"
        else
            error "Backup archive is corrupted"
        fi
        
        # Check file size
        local size=$(sudo du -h "$backup_file" | cut -f1)
        log "Backup size: $size"
        
        if [ "${size%M}" -lt 1 ] && [ "${size%K}" -lt 100 ]; then
            error "Backup file seems too small - possible backup failure"
        fi
    else
        error "Backup file not found: $backup_file"
    fi
}

# Send notification (optional)
send_notification() {
    local status=$1
    local backup_file=$2
    
    # This function can be extended to send email notifications
    # or integrate with monitoring systems
    
    if [ "$status" = "success" ]; then
        log "Backup completed successfully: $backup_file"
    else
        log "Backup failed"
    fi
}

# Main backup function
main() {
    log "Starting backup of $APP_NAME"
    
    # Parse command line arguments
    COMPRESS=true
    VERIFY=true
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --no-compress)
                COMPRESS=false
                shift
                ;;
            --no-verify)
                VERIFY=false
                shift
                ;;
            -h|--help)
                echo "Usage: $0 [OPTIONS]"
                echo "Options:"
                echo "  --no-compress   Don't compress the backup"
                echo "  --no-verify     Skip backup verification"
                echo "  -h, --help      Show this help message"
                exit 0
                ;;
            *)
                error "Unknown option: $1"
                ;;
        esac
    done
    
    # Check if running with appropriate permissions
    if [ ! -w "$BACKUP_BASE_DIR" ] && [ ! -w "$(dirname "$BACKUP_BASE_DIR")" ]; then
        if [ "$EUID" -ne 0 ]; then
            log "This script may need sudo privileges to access backup directories"
        fi
    fi
    
    # Create backup directory
    BACKUP_DIR=$(create_backup_dir)
    
    # Perform backup operations
    backup_database "$BACKUP_DIR"
    backup_config "$BACKUP_DIR"
    backup_logs "$BACKUP_DIR"
    create_manifest "$BACKUP_DIR"
    
    # Compress if requested
    if [ "$COMPRESS" = true ]; then
        compress_backup "$BACKUP_DIR"
        BACKUP_FILE="$BACKUP_DIR.tar.gz"
    else
        BACKUP_FILE="$BACKUP_DIR"
    fi
    
    # Verify backup if requested
    if [ "$VERIFY" = true ] && [ "$COMPRESS" = true ]; then
        verify_backup "$BACKUP_FILE"
    fi
    
    # Cleanup old backups
    cleanup_old_backups
    
    # Send notification
    send_notification "success" "$BACKUP_FILE"
    
    success "Backup completed successfully!"
    log "Backup location: $BACKUP_FILE"
}

# Run main function
main "$@"