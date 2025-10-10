#!/bin/bash
set -e

# Baseball Analytics System - Health Check Script
# This script performs comprehensive health checks on the deployed system

# Configuration
APP_NAME="baseball-analytics"
BASE_URL="http://localhost:8000"
TIMEOUT=30
LOG_FILE="/var/log/$APP_NAME-health.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
TOTAL_CHECKS=0
PASSED_CHECKS=0
FAILED_CHECKS=0

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[FAIL]${NC} $1" | tee -a "$LOG_FILE"
    ((FAILED_CHECKS++))
}

success() {
    echo -e "${GREEN}[PASS]${NC} $1" | tee -a "$LOG_FILE"
    ((PASSED_CHECKS++))
}

warning() {
    echo -e "${YELLOW}[WARN]${NC} $1" | tee -a "$LOG_FILE"
}

# Increment total checks counter
check() {
    ((TOTAL_CHECKS++))
}

# Check if service is running
check_service_status() {
    log "Checking service status..."
    check
    
    if docker-compose -f deployment/docker/docker-compose.yml ps | grep -q "Up"; then
        success "Docker containers are running"
    else
        error "Docker containers are not running"
    fi
}

# Check application health endpoint
check_application_health() {
    log "Checking application health endpoint..."
    check
    
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/api/health" > /dev/null; then
        success "Application health endpoint is responding"
    else
        error "Application health endpoint is not responding"
    fi
}

# Check database connectivity
check_database() {
    log "Checking database connectivity..."
    check
    
    # Try to access a simple API endpoint that requires database
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/api/health/db" > /dev/null; then
        success "Database is accessible"
    else
        error "Database is not accessible"
    fi
}

# Check data quality system
check_data_quality() {
    log "Checking data quality system..."
    check
    
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/data-quality/api/metrics" > /dev/null; then
        success "Data quality system is responding"
    else
        error "Data quality system is not responding"
    fi
}

# Check web interface
check_web_interface() {
    log "Checking web interface..."
    check
    
    # Check main page
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/" > /dev/null; then
        success "Main web interface is accessible"
    else
        error "Main web interface is not accessible"
    fi
    
    check
    # Check dashboard
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/dashboard" > /dev/null; then
        success "Dashboard is accessible"
    else
        error "Dashboard is not accessible"
    fi
}

# Check static files
check_static_files() {
    log "Checking static files..."
    check
    
    # Check CSS
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/static/css/style.css" > /dev/null; then
        success "CSS files are accessible"
    else
        error "CSS files are not accessible"
    fi
    
    check
    # Check JavaScript
    if curl -f -s --max-time $TIMEOUT "$BASE_URL/static/js/app.js" > /dev/null; then
        success "JavaScript files are accessible"
    else
        error "JavaScript files are not accessible"
    fi
}

# Check system resources
check_system_resources() {
    log "Checking system resources..."
    
    # Check disk space
    check
    DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | sed 's/%//')
    if [ "$DISK_USAGE" -lt 90 ]; then
        success "Disk usage is acceptable ($DISK_USAGE%)"
    else
        error "Disk usage is high ($DISK_USAGE%)"
    fi
    
    # Check memory usage
    check
    MEMORY_USAGE=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100.0}')
    if [ "$MEMORY_USAGE" -lt 90 ]; then
        success "Memory usage is acceptable ($MEMORY_USAGE%)"
    else
        error "Memory usage is high ($MEMORY_USAGE%)"
    fi
    
    # Check load average
    check
    LOAD_AVG=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
    CPU_COUNT=$(nproc)
    LOAD_THRESHOLD=$(echo "$CPU_COUNT * 2" | bc)
    
    if (( $(echo "$LOAD_AVG < $LOAD_THRESHOLD" | bc -l) )); then
        success "System load is acceptable ($LOAD_AVG)"
    else
        error "System load is high ($LOAD_AVG)"
    fi
}

# Check log files
check_logs() {
    log "Checking log files..."
    
    # Check application logs
    check
    if [ -f "/app/logs/baseball_analytics.log" ]; then
        # Check for recent errors
        ERROR_COUNT=$(tail -100 "/app/logs/baseball_analytics.log" | grep -i error | wc -l)
        if [ "$ERROR_COUNT" -lt 5 ]; then
            success "Application logs show minimal errors ($ERROR_COUNT recent errors)"
        else
            warning "Application logs show multiple errors ($ERROR_COUNT recent errors)"
        fi
    else
        warning "Application log file not found"
    fi
    
    # Check data quality logs
    check
    if [ -d "/app/data_quality_logs" ]; then
        LOG_COUNT=$(find /app/data_quality_logs -name "*.json" -mtime -1 | wc -l)
        if [ "$LOG_COUNT" -gt 0 ]; then
            success "Data quality logs are being generated ($LOG_COUNT recent logs)"
        else
            warning "No recent data quality logs found"
        fi
    else
        warning "Data quality logs directory not found"
    fi
}

# Check backup status
check_backups() {
    log "Checking backup status..."
    check
    
    BACKUP_DIR="/var/backups/$APP_NAME"
    if [ -d "$BACKUP_DIR" ]; then
        RECENT_BACKUPS=$(find "$BACKUP_DIR" -name "*.tar.gz" -mtime -7 | wc -l)
        if [ "$RECENT_BACKUPS" -gt 0 ]; then
            success "Recent backups found ($RECENT_BACKUPS backups in last 7 days)"
        else
            warning "No recent backups found"
        fi
    else
        warning "Backup directory not found"
    fi
}

# Check security
check_security() {
    log "Checking security configuration..."
    
    # Check if running as root (should not be)
    check
    if [ "$EUID" -eq 0 ]; then
        warning "Health check is running as root"
    else
        success "Health check is not running as root"
    fi
    
    # Check file permissions
    check
    if [ -f "/app/data/baseball_analytics.db" ]; then
        DB_PERMS=$(stat -c "%a" "/app/data/baseball_analytics.db")
        if [ "$DB_PERMS" = "644" ] || [ "$DB_PERMS" = "600" ]; then
            success "Database file permissions are secure ($DB_PERMS)"
        else
            warning "Database file permissions may be insecure ($DB_PERMS)"
        fi
    fi
}

# Performance check
check_performance() {
    log "Checking application performance..."
    
    # Measure response time
    check
    RESPONSE_TIME=$(curl -o /dev/null -s -w '%{time_total}' --max-time $TIMEOUT "$BASE_URL/")
    RESPONSE_MS=$(echo "$RESPONSE_TIME * 1000" | bc | cut -d. -f1)
    
    if [ "$RESPONSE_MS" -lt 2000 ]; then
        success "Response time is good (${RESPONSE_MS}ms)"
    elif [ "$RESPONSE_MS" -lt 5000 ]; then
        warning "Response time is acceptable (${RESPONSE_MS}ms)"
    else
        error "Response time is slow (${RESPONSE_MS}ms)"
    fi
}

# Generate health report
generate_report() {
    log "Generating health report..."
    
    HEALTH_SCORE=$(echo "scale=2; $PASSED_CHECKS / $TOTAL_CHECKS * 100" | bc)
    
    cat > "/tmp/health_report.txt" << EOF
Baseball Analytics System Health Report
Generated: $(date)
Hostname: $(hostname)

Summary:
- Total Checks: $TOTAL_CHECKS
- Passed: $PASSED_CHECKS
- Failed: $FAILED_CHECKS
- Health Score: ${HEALTH_SCORE}%

Status: $(if [ "$FAILED_CHECKS" -eq 0 ]; then echo "HEALTHY"; elif [ "$FAILED_CHECKS" -lt 3 ]; then echo "WARNING"; else echo "CRITICAL"; fi)

System Information:
- Uptime: $(uptime)
- Disk Usage: $(df -h / | tail -1)
- Memory Usage: $(free -h | grep Mem)
- Load Average: $(uptime | awk -F'load average:' '{print $2}')

Docker Status:
$(docker-compose -f deployment/docker/docker-compose.yml ps 2>/dev/null || echo "Docker Compose not available")

Recent Log Entries:
$(tail -5 "$LOG_FILE" 2>/dev/null || echo "No recent log entries")
EOF
    
    sudo mv "/tmp/health_report.txt" "/var/log/$APP_NAME-health-report.txt"
    log "Health report saved to /var/log/$APP_NAME-health-report.txt"
}

# Main health check function
main() {
    log "Starting health check for $APP_NAME"
    
    # Parse command line arguments
    VERBOSE=false
    REPORT_ONLY=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            -v|--verbose)
                VERBOSE=true
                shift
                ;;
            --report-only)
                REPORT_ONLY=true
                shift
                ;;
            -h|--help)
                echo "Usage: $0 [OPTIONS]"
                echo "Options:"
                echo "  -v, --verbose    Verbose output"
                echo "  --report-only    Generate report only, skip checks"
                echo "  -h, --help       Show this help message"
                exit 0
                ;;
            *)
                error "Unknown option: $1"
                ;;
        esac
    done
    
    if [ "$REPORT_ONLY" = false ]; then
        # Run all health checks
        check_service_status
        check_application_health
        check_database
        check_data_quality
        check_web_interface
        check_static_files
        check_system_resources
        check_logs
        check_backups
        check_security
        check_performance
    fi
    
    # Generate report
    generate_report
    
    # Summary
    log "Health check completed"
    log "Total checks: $TOTAL_CHECKS, Passed: $PASSED_CHECKS, Failed: $FAILED_CHECKS"
    
    if [ "$FAILED_CHECKS" -eq 0 ]; then
        success "System is healthy"
        exit 0
    elif [ "$FAILED_CHECKS" -lt 3 ]; then
        warning "System has minor issues"
        exit 1
    else
        error "System has critical issues"
        exit 2
    fi
}

# Run main function
main "$@"