#!/bin/bash
# Wait for database to be ready (simple sleep, or use pg_isready in production)
sleep 5

echo "Running database migrations..."
alembic upgrade head

echo "Starting server..."
# Execute the command passed to the container (uvicorn or celery)
exec "$@"