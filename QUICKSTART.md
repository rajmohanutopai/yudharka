# Yudharka Quick Start Guide

## Prerequisites

1. **Node.js** (v18+) and npm
2. **Python** (3.10+)
3. **Redis** server
4. **Firebase** project with service account key

## Backend Setup

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Firebase
```bash
# Set your Firebase service account key path
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"

# Or add to your shell profile (~/.bashrc or ~/.zshrc)
echo 'export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"' >> ~/.bashrc
```

### 3. Configure Environment
```bash
cd backend
cp .env.example .env
# Edit .env if needed (optional)
```

### 4. Validate Setup
```bash
# Check if everything is configured correctly
python validate_setup.py
```

### 5. Start Redis
```bash
redis-server
```

### 6. Start Backend
```bash
./run_backend.sh
```

The backend will start on http://localhost:8015

## Frontend Setup

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Start Frontend
```bash
npm run dev
```

The frontend will start on http://localhost:5173

## Testing the Setup

1. Navigate to http://localhost:5173
2. Click "Sign Up" to create a new account
3. Verify your email (check your inbox)
4. Sign in with your credentials
5. You'll be redirected to the game

## Common Issues

### "Firebase service account key not configured"
- Ensure you've set `GOOGLE_APPLICATION_CREDENTIALS`
- Download the key from Firebase Console → Project Settings → Service Accounts

### "Redis is not running"
- Start Redis: `redis-server`
- Check if Redis is installed: `redis-cli ping`

### "Cannot connect to backend"
- Ensure backend is running on port 8015
- Check browser console for CORS errors
- Verify frontend is using correct backend URL

### "Request timeout" errors
- All operations have 3-second timeouts
- Check Firebase and Redis connectivity
- Look for [TIMEOUT] tags in logs

## Architecture Notes

- **Authentication**: Firebase Auth (frontend) + Firebase Admin SDK (backend)
- **Real-time**: WebSockets for game updates
- **Storage**: Redis (temporary) + Firestore (persistent)
- **Timeouts**: 3 seconds max for all operations

## Development Tips

1. Backend logs show detailed integration points with [INTEGRATION] tags
2. Frontend console logs show WebSocket and API communication
3. Use `python test_firebase_setup.py` to test Firebase connectivity
4. All services have comprehensive timeout handling

Happy gaming! 🎮