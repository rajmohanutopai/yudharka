#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Yudharka Frontend...${NC}"

# Check if we're in the right directory
if [ ! -f "frontend/package.json" ]; then
    echo -e "${RED}Error: Must run from yudharka root directory${NC}"
    exit 1
fi

# Check Node version
node_version=$(node --version 2>&1)
echo -e "${YELLOW}Node version: $node_version${NC}"

# Navigate to frontend directory
cd frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}Installing dependencies...${NC}"
    npm install
else
    echo -e "${YELLOW}Dependencies already installed. Run 'npm install' in frontend/ to update.${NC}"
fi

# Create .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    echo -e "${YELLOW}Creating .env.local file...${NC}"
    cat > .env.local << EOF
VITE_API_URL=http://localhost:8015
VITE_WS_URL=ws://localhost:8015
VITE_FIREBASE_API_KEY=your-api-key
VITE_FIREBASE_AUTH_DOMAIN=your-auth-domain
VITE_FIREBASE_PROJECT_ID=your-project-id
EOF
    echo -e "${RED}Please update .env.local with your Firebase configuration${NC}"
fi

# Check if backend is running
if ! curl -s http://localhost:8015/health > /dev/null 2>&1; then
    echo -e "${RED}Warning: Backend is not running!${NC}"
    echo -e "${YELLOW}Please start the backend first with: ./run_backend.sh${NC}"
fi

# Start the Vite development server
echo -e "${GREEN}Starting Vite development server on http://localhost:3015${NC}"
echo -e "${YELLOW}The browser should open automatically${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"

# Set environment variables
export VITE_API_URL=http://localhost:8015
export VITE_WS_URL=ws://localhost:8015

npm start