#!/bin/bash
# Migration script for Render deployment
# This runs database migrations after deployment

echo "Running database migrations..."
alembic upgrade head

echo "Migrations completed successfully!"
