# Firebase Setup Guide

This guide will help you complete the Firebase setup for Yudharka.

## Frontend Setup ✅ (Already Completed)

The frontend Firebase configuration has been added with your provided credentials:
- Firebase Auth for user authentication
- Firestore for user profiles and game records
- Proper service architecture in `/frontend/src/services/`

## Backend Setup Required

### 1. Generate Firebase Service Account Key

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project: **yudharka-97535**
3. Navigate to **Project Settings** (gear icon)
4. Click on **Service Accounts** tab
5. Click **Generate new private key**
6. Save the downloaded JSON file as `serviceAccountKey.json` in the backend directory

### 2. Configure Backend Environment

1. Copy the example environment file:
   ```bash
   cd backend
   cp .env.example .env
   ```

2. **IMPORTANT**: Store your service account key in a secure location (preferably outside the project directory)

3. Set the GOOGLE_APPLICATION_CREDENTIALS environment variable:
   ```bash
   # Set temporarily for current session
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"
   
   # Or add to your shell profile for persistence
   echo 'export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"' >> ~/.bashrc
   # For zsh users:
   echo 'export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"' >> ~/.zshrc
   ```

4. Alternatively, add it to your `.env` file:
   ```bash
   GOOGLE_APPLICATION_CREDENTIALS=/path/to/your/serviceAccountKey.json
   ```

### 3. Enable Firebase Services

In Firebase Console, ensure these services are enabled:

1. **Authentication**
   - Email/Password provider
   - Google provider (optional)

2. **Firestore Database**
   - Create database in production mode
   - Choose your preferred region

3. **Security Rules** (Firestore)
   ```javascript
   rules_version = '2';
   service cloud.firestore {
     match /databases/{database}/documents {
       // Users can only read/write their own data
       match /users/{userId} {
         allow read, write: if request.auth != null && request.auth.uid == userId;
       }
       
       // Games are readable by participants
       match /games/{gameId} {
         allow read: if request.auth != null && 
           (resource.data.white_player_id == request.auth.uid || 
            resource.data.black_player_id == request.auth.uid);
         allow create: if request.auth != null;
         allow update: if request.auth != null && 
           (resource.data.white_player_id == request.auth.uid || 
            resource.data.black_player_id == request.auth.uid);
       }
       
       // Match history is readable by participants
       match /matches/{matchId} {
         allow read: if request.auth != null && 
           (resource.data.white_player_id == request.auth.uid || 
            resource.data.black_player_id == request.auth.uid);
       }
     }
   }
   ```

## Testing the Setup

### 1. Start Redis
```bash
redis-server
```

### 2. Start Backend
```bash
cd backend
./run_backend.sh
```

### 3. Start Frontend
```bash
cd frontend
npm run dev
```

### 4. Test Authentication Flow
1. Navigate to http://localhost:5173
2. Click "Sign Up" to create a new account
3. Verify your email
4. Sign in
5. You should be redirected to the game

## Architecture Overview

### Frontend Authentication Flow:
1. User signs up/signs in via Firebase Auth
2. Firebase returns ID token
3. Frontend stores token and user info
4. All API calls include token in Authorization header
5. WebSocket connections include token in query params

### Backend Authentication Flow:
1. Receives Firebase ID token in request
2. Validates token using Firebase Admin SDK
3. Extracts user ID and info from token
4. Authorizes access to resources

### Data Storage:
- **Redis**: Temporary game state, turn timers, matchmaking queues
- **Firestore**: User profiles, game records, match history, leaderboards

## Troubleshooting

### "Permission Denied" errors in Firestore
- Check security rules are properly configured
- Ensure user is authenticated
- Verify service account has correct permissions

### Authentication failures
- Verify Firebase project ID matches in frontend and backend
- Check service account key is valid
- Ensure CORS is configured for your frontend URL

### Connection timeouts
- All services now have 3-second timeouts
- Check Firebase and Redis are accessible
- Monitor logs for [TIMEOUT] tags

## Next Steps

1. Set up Firebase service account for backend
2. Configure Firestore security rules
3. Test the complete authentication flow
4. Consider enabling additional Firebase features:
   - Cloud Functions for server-side logic
   - Firebase Storage for user avatars
   - Firebase Analytics for usage tracking