#!/bin/bash
set -e

# Baseball Analytics System - Docker Entrypoint Script

echo "Starting Baseball Analytics System..."

# Wait for database to be ready (if using external database)
if [ "$DATABASE_URL" != "" ] && [ "$DATABASE_URL" != "sqlite:///baseball_analytics.db" ]; then
    echo "Waiting for database to be ready..."
    python -c "
import time
import sys
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
import os

db_url = os.environ.get('DATABASE_URL', 'sqlite:///baseball_analytics.db')
if not db_url.startswith('sqlite'):
    engine = create_engine(db_url)
    for i in range(30):
        try:
            engine.connect()
            print('Database is ready!')
            break
        except OperationalError:
            print(f'Database not ready, waiting... ({i+1}/30)')
            time.sleep(2)
    else:
        print('Database connection failed after 30 attempts')
        sys.exit(1)
"
fi

# Initialize database if needed
echo "Initializing database..."
python -c "
from database import init_db
try:
    init_db()
    print('Database initialized successfully')
except Exception as e:
    print(f'Database initialization failed: {e}')
    # Don't exit - database might already be initialized
"

# Run database migrations if any
echo "Running database migrations..."
# Add migration commands here if needed

# Create log directories
mkdir -p /app/logs
mkdir -p /app/data_quality_logs

# Set proper permissions
chmod 755 /app/logs
chmod 755 /app/data_quality_logs

# Start cron for scheduled tasks (if needed)
if [ "$ENABLE_CRON" = "true" ]; then
    echo "Starting cron daemon..."
    cron
fi

# Execute the main command
echo "Starting application with command: $@"
exec "$@"