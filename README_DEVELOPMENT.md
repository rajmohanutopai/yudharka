# Yudharka Development Guide

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+ (for local backend development)
- Node.js 18+ (for local frontend development)
- Redis (or use Docker)
- Firebase project (for authentication)

### Running with Docker (Recommended)

1. Clone the repository
2. Copy environment files:
   ```bash
   cp backend/.env.example backend/.env
   ```

3. Start all services:
   ```bash
   docker-compose up
   ```

This will start:
- Backend API: http://localhost:8000
- Frontend: http://localhost:3000
- Redis: localhost:6379
- Firestore Emulator: http://localhost:8080

### Local Development

#### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm start
```

## Architecture Overview

### Backend (FastAPI)
- **Game Engine**: Core game logic in `app/core/game_engine/`
  - Piece definitions and movement rules
  - Collision resolution
  - Combat system with directional mechanics
  - Turn resolution for simultaneous moves
  
- **API Routes**: RESTful endpoints in `app/api/routes/`
  - Game creation and management
  - Move submission
  - Authentication
  
- **WebSocket**: Real-time communication in `app/api/websocket/`
  - Game state updates
  - Turn notifications
  - Move validation

- **Services**: Business logic in `app/core/services/`
  - Redis for active game state caching
  - Firestore for persistent storage
  - Game service for orchestration

### Frontend (React + TypeScript)
- **State Management**: Zustand for game state
- **Real-time**: Socket.io for WebSocket communication
- **Components**: Modular game board components
- **Type Safety**: Full TypeScript coverage

## Key Features Implemented

1. **Core Game Engine**
   - All 7 piece types with unique abilities
   - Directional facing and combat
   - Simultaneous turn resolution
   - Collision detection and resolution

2. **Backend Services**
   - FastAPI with WebSocket support
   - Redis caching for performance
   - Firestore integration for persistence
   - JWT authentication ready

3. **Frontend Components**
   - Interactive game board
   - Piece rendering with facing indicators
   - Move planning interface
   - Real-time updates

## Next Steps

1. **Authentication Integration**
   - Set up Firebase Auth
   - Implement login/signup flows
   - Add user profiles

2. **Game Features**
   - Terrain placement during setup
   - Special ability animations
   - Combat previews
   - Turn replay system

3. **Multiplayer**
   - Matchmaking system
   - ELO ratings
   - Game history
   - Spectator mode

4. **Polish**
   - Sound effects
   - Animations
   - Tutorial
   - Mobile optimization

## Testing

### Backend Tests
```bash
cd backend
pytest tests/
```

### Frontend Tests
```bash
cd frontend
npm test
```

## Deployment

The application is designed for Google Cloud Platform:
- Cloud Run for backend
- Firebase Hosting for frontend
- Cloud Memory Store for Redis
- Firestore for database

See `architecture.md` for detailed deployment instructions.