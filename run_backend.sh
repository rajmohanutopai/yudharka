#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Yudharka Backend...${NC}"

# Check if we're in the right directory
if [ ! -f "backend/requirements.txt" ]; then
    echo -e "${RED}Error: Must run from yudharka root directory${NC}"
    exit 1
fi

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${YELLOW}Python version: $python_version${NC}"

# Navigate to backend directory
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate

# Install/update dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating .env file from template...${NC}"
    cp .env.example .env
    echo -e "${RED}Please update .env file with your configuration${NC}"
fi

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo -e "${RED}Warning: Redis is not running!${NC}"
    echo -e "${YELLOW}Please start Redis with: redis-server${NC}"
    echo -e "${YELLOW}Or install with: brew install redis (macOS) or sudo apt-get install redis-server (Linux)${NC}"
fi

# Set environment variables for local development
# export FIRESTORE_EMULATOR_HOST=localhost:8080
export ENVIRONMENT=development

# Start the FastAPI server
echo -e "${GREEN}Starting FastAPI server on http://localhost:8015${NC}"
echo -e "${YELLOW}API docs available at http://localhost:8015/docs${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"

uvicorn app.main:app --reload --host 0.0.0.0 --port 8015