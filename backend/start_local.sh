#!/bin/bash

# Product Importer - Local Development Startup Script
# This script starts all required services for local development

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   Product Importer - Local Setup${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Check if we're in the backend directory
if [ ! -f "requirements.txt" ]; then
    echo -e "${YELLOW}Please run this script from the backend directory${NC}"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating one...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
echo -e "${GREEN}✓ Activating virtual environment${NC}"
source venv/bin/activate

# Check if PostgreSQL is running
echo -e "${GREEN}✓ Checking PostgreSQL status${NC}"
if ! pg_isready -q; then
    echo -e "${YELLOW}Starting PostgreSQL...${NC}"
    brew services start postgresql@14
    sleep 2
fi

# Check if Redis is running
echo -e "${GREEN}✓ Checking Redis status${NC}"
if ! redis-cli ping > /dev/null 2>&1; then
    echo -e "${YELLOW}Starting Redis...${NC}"
    brew services start redis
    sleep 1
fi

# Create uploads directory
echo -e "${GREEN}✓ Creating uploads directory${NC}"
mkdir -p /tmp/uploads

echo -e "\n${BLUE}========================================${NC}"
echo -e "${BLUE}   Services Ready!${NC}"
echo -e "${BLUE}========================================${NC}\n"

echo -e "${GREEN}All services are running. To start the application:${NC}\n"
echo -e "Terminal 1 - Start Celery Worker:"
echo -e "  ${YELLOW}cd backend && source venv/bin/activate${NC}"
echo -e "  ${YELLOW}celery -A app.tasks.celery_app worker --loglevel=info${NC}\n"

echo -e "Terminal 2 - Start FastAPI Backend:"
echo -e "  ${YELLOW}cd backend && source venv/bin/activate${NC}"
echo -e "  ${YELLOW}uvicorn app.main:app --reload --port 8000${NC}\n"

echo -e "Terminal 3 - Start Frontend:"
echo -e "  ${YELLOW}cd frontend${NC}"
echo -e "  ${YELLOW}python3 -m http.server 3000${NC}\n"

echo -e "${GREEN}Then open: ${YELLOW}http://localhost:3000${NC}\n"
