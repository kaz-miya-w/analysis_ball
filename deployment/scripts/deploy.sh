#!/bin/bash
set -e

# Baseball Analytics System - Deployment Script
# This script handles deployment to production environment

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOYMENT_DIR="$PROJECT_ROOT/deployment"

# Configuration
APP_NAME="baseball-analytics"
DOCKER_IMAGE="$APP_NAME:latest"
CONTAINER_NAME="$APP_NAME-app"
BACKUP_DIR="/var/backups/$APP_NAME"
LOG_FILE="/var/log/$APP_NAME-deploy.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$LOG_FILE"
}

# Check if running as root
check_root() {
    if [[ $EUID -eq 0 ]]; then
        error "This script should not be run as root for security reasons"
    fi
}

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed"
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose is not installed"
    fi
    
    # Check if Docker daemon is running
    if ! docker info &> /dev/null; then
        error "Docker daemon is not running"
    fi
    
    success "Prerequisites check passed"
}

# Create backup of current deployment
create_backup() {
    log "Creating backup..."
    
    # Create backup directory
    sudo mkdir -p "$BACKUP_DIR"
    BACKUP_TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_PATH="$BACKUP_DIR/backup_$BACKUP_TIMESTAMP"
    
    # Backup database
    if [ -f "/app/data/baseball_analytics.db" ]; then
        sudo mkdir -p "$BACKUP_PATH"
        sudo cp "/app/data/baseball_analytics.db" "$BACKUP_PATH/"
        log "Database backed up to $BACKUP_PATH"
    fi
    
    # Backup configuration
    if [ -f "/app/.env" ]; then
        sudo cp "/app/.env" "$BACKUP_PATH/"
        log "Configuration backed up"
    fi
    
    success "Backup created at $BACKUP_PATH"
}

# Build Docker image
build_image() {
    log "Building Docker image..."
    
    cd "$PROJECT_ROOT"
    
    # Build the image
    docker build -f deployment/docker/Dockerfile -t "$DOCKER_IMAGE" .
    
    success "Docker image built successfully"
}

# Run tests
run_tests() {
    log "Running tests..."
    
    cd "$PROJECT_ROOT"
    
    # Run tests in Docker container
    docker run --rm -v "$PROJECT_ROOT:/app" "$DOCKER_IMAGE" python -m pytest tests/ -v
    
    if [ $? -eq 0 ]; then
        success "All tests passed"
    else
        error "Tests failed - deployment aborted"
    fi
}

# Deploy application
deploy_application() {
    log "Deploying application..."
    
    cd "$DEPLOYMENT_DIR/docker"
    
    # Stop existing containers
    docker-compose down || true
    
    # Remove old containers and images
    docker container prune -f
    docker image prune -f
    
    # Start new deployment
    docker-compose up -d
    
    # Wait for application to be ready
    log "Waiting for application to be ready..."
    for i in {1..30}; do
        if curl -f http://localhost:8000/api/health &> /dev/null; then
            success "Application is ready"
            return 0
        fi
        log "Waiting for application... ($i/30)"
        sleep 10
    done
    
    error "Application failed to start within timeout"
}

# Verify deployment
verify_deployment() {
    log "Verifying deployment..."
    
    # Check if containers are running
    if ! docker-compose -f "$DEPLOYMENT_DIR/docker/docker-compose.yml" ps | grep -q "Up"; then
        error "Containers are not running"
    fi
    
    # Check application health
    if ! curl -f http://localhost:8000/api/health &> /dev/null; then
        error "Application health check failed"
    fi
    
    # Check database connectivity
    if ! curl -f http://localhost:8000/api/health/db &> /dev/null; then
        warning "Database health check failed"
    fi
    
    success "Deployment verification passed"
}

# Cleanup old backups (keep last 10)
cleanup_backups() {
    log "Cleaning up old backups..."
    
    if [ -d "$BACKUP_DIR" ]; then
        sudo find "$BACKUP_DIR" -name "backup_*" -type d | sort -r | tail -n +11 | sudo xargs rm -rf
        success "Old backups cleaned up"
    fi
}

# Main deployment function
main() {
    log "Starting deployment of $APP_NAME"
    
    # Parse command line arguments
    SKIP_TESTS=false
    SKIP_BACKUP=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-tests)
                SKIP_TESTS=true
                shift
                ;;
            --skip-backup)
                SKIP_BACKUP=true
                shift
                ;;
            -h|--help)
                echo "Usage: $0 [OPTIONS]"
                echo "Options:"
                echo "  --skip-tests    Skip running tests"
                echo "  --skip-backup   Skip creating backup"
                echo "  -h, --help      Show this help message"
                exit 0
                ;;
            *)
                error "Unknown option: $1"
                ;;
        esac
    done
    
    # Run deployment steps
    check_root
    check_prerequisites
    
    if [ "$SKIP_BACKUP" = false ]; then
        create_backup
    fi
    
    build_image
    
    if [ "$SKIP_TESTS" = false ]; then
        run_tests
    fi
    
    deploy_application
    verify_deployment
    cleanup_backups
    
    success "Deployment completed successfully!"
    log "Application is available at: http://localhost:8000"
    log "Data quality dashboard: http://localhost:8000/data-quality/"
}

# Run main function
main "$@"