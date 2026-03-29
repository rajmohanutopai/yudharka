#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}  Yudharka Quick Start Guide${NC}"
echo -e "${BLUE}================================${NC}"
echo

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

# Check Python
if command -v python3 &> /dev/null; then
    python_version=$(python3 --version 2>&1 | awk '{print $2}')
    echo -e "${GREEN}✓ Python 3 found: $python_version${NC}"
else
    echo -e "${RED}✗ Python 3 not found${NC}"
fi

# Check Node
if command -v node &> /dev/null; then
    node_version=$(node --version 2>&1)
    echo -e "${GREEN}✓ Node.js found: $node_version${NC}"
else
    echo -e "${RED}✗ Node.js not found${NC}"
fi

# Check npm
if command -v npm &> /dev/null; then
    npm_version=$(npm --version 2>&1)
    echo -e "${GREEN}✓ npm found: $npm_version${NC}"
else
    echo -e "${RED}✗ npm not found${NC}"
fi

# Check Redis
if command -v redis-cli &> /dev/null; then
    if redis-cli ping > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Redis is running${NC}"
    else
        echo -e "${YELLOW}⚠ Redis installed but not running${NC}"
        echo -e "  Start with: ${BLUE}redis-server${NC}"
    fi
else
    echo -e "${RED}✗ Redis not found${NC}"
    echo -e "  Install with:"
    echo -e "  - macOS: ${BLUE}brew install redis${NC}"
    echo -e "  - Ubuntu: ${BLUE}sudo apt-get install redis-server${NC}"
fi

echo
echo -e "${YELLOW}Quick Start Instructions:${NC}"
echo
echo -e "${BLUE}1. Install Redis (if not installed):${NC}"
echo -e "   macOS:  brew install redis"
echo -e "   Ubuntu: sudo apt-get install redis-server"
echo
echo -e "${BLUE}2. Start Redis:${NC}"
echo -e "   redis-server"
echo
echo -e "${BLUE}3. In a new terminal, start the backend:${NC}"
echo -e "   ./run_backend.sh"
echo
echo -e "${BLUE}4. In another terminal, start the frontend:${NC}"
echo -e "   ./run_frontend.sh"
echo
echo -e "${BLUE}5. Open your browser to:${NC}"
echo -e "   http://localhost:3015"
echo
echo -e "${YELLOW}For production deployment with Docker:${NC}"
echo -e "   docker-compose up"
echo
echo -e "${GREEN}Happy gaming! 🎮${NC}"