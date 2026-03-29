#!/bin/bash

# Backend startup script with Firebase configuration check

echo "🚀 Starting Yudharka Backend..."

# Check for Firebase configuration
if [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    echo "⚠️  WARNING: Firebase service account key not configured!"
    echo "   Please set GOOGLE_APPLICATION_CREDENTIALS environment variable"
    echo "   Example: export GOOGLE_APPLICATION_CREDENTIALS='/path/to/serviceAccountKey.json'"
    echo ""
fi

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "❌ Redis is not running! Please start Redis first:"
    echo "   redis-server"
    exit 1
fi

echo "✅ Redis is running"

# Load environment variables from .env if it exists
if [ -f .env ]; then
    echo "✅ Loading environment from .env"
    export $(cat .env | grep -v '^#' | xargs)
fi

# Set default port if not specified
PORT=${API_PORT:-8015}

echo "📡 Starting server on port $PORT..."
echo ""

# Run the FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port $PORT --reload