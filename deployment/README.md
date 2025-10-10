# Baseball Analytics System - Deployment Guide

## Overview

This directory contains all the necessary files and scripts for deploying the Baseball Analytics System to production environments. The system includes comprehensive data quality management, analytics capabilities, and web-based visualization tools.

## Architecture

The system is designed with the following components:

- **Web Application**: Flask-based web interface
- **Data Collection**: Automated data scraping and collection
- **Analytics Engine**: Statistical analysis and draft success evaluation
- **Data Quality Management**: Comprehensive data validation and monitoring
- **Visualization**: Interactive charts and dashboards
- **Database**: SQLite (development) / PostgreSQL (production)

## Deployment Options

### 1. Docker Deployment (Recommended)

The easiest way to deploy the system is using Docker and Docker Compose.

#### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- 4GB RAM minimum
- 10GB disk space

#### Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd baseball-analytics

# Copy environment template
cp .env.example .env

# Edit configuration
nano .env

# Deploy using Docker
cd deployment/docker
docker-compose up -d

# Check status
docker-compose ps
```

#### Configuration

Edit the `.env` file with your settings:

```env
# Application Settings
FLASK_ENV=production
SECRET_KEY=your-secret-key-here
SESSION_TIMEOUT=3600

# Database Settings
DATABASE_URL=sqlite:///data/baseball_analytics.db

# Data Quality Settings
ENABLE_DATA_QUALITY_ALERTS=true
QUALITY_CHECK_FREQUENCY=24

# Email Settings (optional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

### 2. Manual Deployment

For custom deployments or development environments.

#### Prerequisites

- Python 3.11+
- pip
- Virtual environment
- Nginx (optional)
- Systemd (for service management)

#### Installation Steps

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r deployment/requirements-prod.txt

# Initialize database
python -c "from database import init_db; init_db()"

# Run application
gunicorn --config deployment/gunicorn.conf.py app:app
```

## Configuration Files

### Docker Configuration

- `docker/Dockerfile`: Main application container
- `docker/docker-compose.yml`: Multi-service orchestration
- `docker/nginx.conf`: Reverse proxy configuration
- `docker/entrypoint.sh`: Container startup script

### Application Configuration

- `gunicorn.conf.py`: Production WSGI server configuration
- `requirements-prod.txt`: Production Python dependencies

### Scripts

- `scripts/deploy.sh`: Automated deployment script
- `scripts/backup.sh`: Database and configuration backup
- `scripts/health_check.sh`: System health monitoring

## Deployment Scripts

### Automated Deployment

```bash
# Full deployment with tests
./deployment/scripts/deploy.sh

# Skip tests (faster deployment)
./deployment/scripts/deploy.sh --skip-tests

# Skip backup (for initial deployment)
./deployment/scripts/deploy.sh --skip-backup
```

### Backup Management

```bash
# Create backup
./deployment/scripts/backup.sh

# Create uncompressed backup
./deployment/scripts/backup.sh --no-compress

# Skip verification (faster backup)
./deployment/scripts/backup.sh --no-verify
```

### Health Monitoring

```bash
# Run health check
./deployment/scripts/health_check.sh

# Verbose output
./deployment/scripts/health_check.sh --verbose

# Generate report only
./deployment/scripts/health_check.sh --report-only
```

## System Requirements

### Minimum Requirements

- **CPU**: 2 cores
- **RAM**: 4GB
- **Storage**: 10GB
- **Network**: 100Mbps

### Recommended Requirements

- **CPU**: 4 cores
- **RAM**: 8GB
- **Storage**: 50GB SSD
- **Network**: 1Gbps

## Security Considerations

### Application Security

- Change default secret keys
- Use HTTPS in production
- Implement rate limiting
- Regular security updates

### Database Security

- Use strong passwords
- Limit database access
- Regular backups
- Encrypt sensitive data

### Network Security

- Firewall configuration
- VPN access for admin
- SSL/TLS certificates
- Regular security audits

## Monitoring and Logging

### Application Logs

- Location: `/app/logs/baseball_analytics.log`
- Rotation: 10MB files, 10 backups
- Level: INFO (production)

### Data Quality Logs

- Location: `/app/data_quality_logs/`
- Format: JSON
- Retention: 90 days

### System Monitoring

- Health checks every 30 seconds
- Performance metrics
- Resource usage monitoring
- Alert notifications

## Backup Strategy

### Automated Backups

- Daily database backups
- Weekly full system backups
- 30-day retention policy
- Compressed storage

### Backup Verification

- Integrity checks
- Restore testing
- Off-site storage
- Disaster recovery plan

## Troubleshooting

### Common Issues

#### Application Won't Start

```bash
# Check logs
docker-compose logs baseball-analytics

# Check database
docker-compose exec baseball-analytics python -c "from database import init_db; init_db()"

# Restart services
docker-compose restart
```

#### Database Connection Issues

```bash
# Check database file permissions
ls -la /app/data/baseball_analytics.db

# Test database connection
docker-compose exec baseball-analytics python -c "
import sqlite3
conn = sqlite3.connect('/app/data/baseball_analytics.db')
print('Database connection successful')
conn.close()
"
```

#### Performance Issues

```bash
# Check system resources
docker stats

# Check application performance
./deployment/scripts/health_check.sh --verbose

# Analyze logs
tail -f /app/logs/baseball_analytics.log
```

### Log Analysis

```bash
# Check for errors
grep -i error /app/logs/baseball_analytics.log

# Monitor real-time logs
tail -f /app/logs/baseball_analytics.log

# Check data quality issues
find /app/data_quality_logs -name "*.json" -exec jq '.issues_found' {} \;
```

## Maintenance

### Regular Tasks

- **Daily**: Check system health
- **Weekly**: Review logs and metrics
- **Monthly**: Update dependencies
- **Quarterly**: Security audit

### Updates

```bash
# Update application
git pull origin main
./deployment/scripts/deploy.sh

# Update dependencies
pip install -r deployment/requirements-prod.txt --upgrade

# Database migrations (if any)
python manage.py migrate
```

### Performance Optimization

- Database indexing
- Query optimization
- Caching strategies
- Resource scaling

## API Documentation

### Health Endpoints

- `GET /api/health` - Application health
- `GET /api/health/db` - Database health
- `GET /api/health/detailed` - Detailed system status

### Data Quality Endpoints

- `GET /data-quality/api/metrics` - Current quality metrics
- `POST /data-quality/api/check` - Run quality check
- `GET /data-quality/api/report` - Generate quality report

### Analytics Endpoints

- `GET /api/analytics/draft-success` - Draft success analysis
- `GET /api/analytics/player-comparison` - Player comparison
- `GET /api/analytics/team-performance` - Team performance

## Support

### Getting Help

1. Check the logs for error messages
2. Run health check script
3. Review this documentation
4. Check GitHub issues
5. Contact system administrator

### Reporting Issues

When reporting issues, please include:

- System information
- Error messages
- Steps to reproduce
- Log excerpts
- Health check results

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Contributing

Please read CONTRIBUTING.md for details on our code of conduct and the process for submitting pull requests.

---

For more information, visit the project documentation or contact the development team.