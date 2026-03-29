# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Yudharka is a strategic board game that combines chess-like clarity with historical military tactics. Players command armies of 9 pieces each, moving ALL pieces simultaneously each turn to create realistic battlefield dynamics. Real-time strategy where both generals have 30 seconds to command their entire army, then watch their plans collide.

## Technology Stack

- **Frontend**: React (PWA) on Firebase Hosting
- **Backend**: FastAPI on Cloud Run  
- **Database**: Firestore (persistent) + Redis on Memory Store (cache)
- **Auth**: Firebase Authentication
- **Real-time**: WebSockets via Cloud Run
- **CDN**: Firebase Hosting + Cloud CDN

## Prerequisites
- Python 3.11+ (3.10+ minimum)
- Node.js 18+
- Redis server (for backend)
- Firebase project with service account key

## Development Commands

### Quick Start (Local Development)
```bash
# Check prerequisites and get started
./quick_start.sh

# Start backend (in one terminal)
./run_backend.sh

# Start frontend (in another terminal)
./run_frontend.sh
```

### Firebase Setup
```bash
# Backend: Set Firebase service account key path
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"

# Or add to shell profile
echo 'export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/serviceAccountKey.json"' >> ~/.bashrc

# Validate setup
cd backend
python validate_setup.py
```

### Backend (FastAPI)
```bash
# Install dependencies
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -r test-requirements.txt  # For testing

# Run development server (requires Redis running)
uvicorn app.main:app --reload --port 8015

# Run tests
pytest tests/ --cov=app --cov-fail-under=80

# Run tests with HTML coverage report
pytest tests/ --cov=app --cov-report=html

# Format code
black app/ tests/

# Lint code
pylint app/
mypy app/
```

### Frontend (React)
```bash
# Install dependencies
cd frontend
npm install

# Run development server
npm run dev    # Uses Vite on port 5173

# Build for production
npm run build

# Run tests
npm test

# Run tests with coverage
npm run test:coverage

# Run tests in watch mode
npm run test:watch

# Lint and format
npm run lint
npm run format
npm run type-check
```

### Testing (All)
```bash
# Run all tests and linting
./run_tests.sh

# Run only backend tests
./run_tests.sh backend

# Run only frontend tests  
./run_tests.sh frontend

# Run only linting
./run_tests.sh lint
```

### Docker (Full Environment)
```bash
# Build and run with Docker Compose (development)
docker-compose up --build

# Run specific service
docker-compose up backend
docker-compose up frontend

# Services available:
# - Backend API: http://localhost:8000
# - Frontend: http://localhost:3000
# - Redis: localhost:6379
# - Firestore Emulator: http://localhost:8080
```

## Architecture Overview

### Core Game Mechanics
- **Board**: 10x10 grid (100 squares), coordinates A1-J10
- **Armies**: Each player commands 9 pieces
- **Turn Time**: 30 seconds planning phase for ALL pieces
- **Victory**: Capture enemy King or opponent cannot move (stalemate)

### Game Engine Core
The game engine handles simultaneous turn resolution with the following key phases:
1. **Planning Phase**: Both players plan moves for all pieces (30 seconds)
2. **Movement Resolution**: All pieces move simultaneously, collisions resolved
3. **Combat Resolution**: All combats resolved based on attack/defense points
4. **Facing Phase**: Players choose facing for pieces that moved

### Key Systems
- **Turn Resolution**: Located in `app/core/game_engine/turn_resolver.py`
- **WebSocket Handler**: Real-time communication in `app/api/websocket/`
- **Game State**: Managed in both Firestore (persistent) and Redis (cache)
- **React Components**: Game board and UI in `src/components/`

### Data Flow
1. Players submit moves via WebSocket
2. Moves cached in Redis during planning phase
3. Turn resolver processes all moves simultaneously
4. Results broadcast to both players
5. Game state persisted to Firestore

## Game-Specific Considerations

### Army Composition (9 pieces per player)
- 1 King
- 1 Siege Engine
- 1 Light Cavalry
- 1 Heavy Cavalry
- 2 Archers
- 2 Infantry
- 1 War Elephant

### Unit Types and Special Mechanics
- **King**: Movement 1 square any direction, must be protected, game ends if captured
- **Infantry**: Movement 1 square any direction, shield wall when 2+ adjacent, +2 defense when stationary
- **Light Cavalry**: Movement 3 squares any direction, can move-attack-move
- **Heavy Cavalry**: Movement 2 squares straight lines only, pushes defender back if moved 2 squares
- **Archers**: Movement 2 squares diagonally only, can shoot 2 squares orthogonally without moving
- **Siege Engine**: Cannot move after placement, requires 3-turn charge, attacks 4+ squares away
- **War Elephant**: Movement 1 square any direction, pushes adjacent units, switches sides after 3 attacks

### Collision Resolution
When implementing collision detection:
- Stationary pieces have priority over moving pieces
- Compare attack points when both pieces move to same square
- Implement push-back mechanics for failed movements

### Combat System
- Attack points vs Defense points (based on facing direction)
- Directional defense values: Front > Side > Rear
- Simultaneous combat resolution (both can capture each other)
- Multiple attackers sum their attack points
- Higher total captures the enemy piece

## Testing Strategy

### Backend Testing
- Unit tests for game engine logic (movement, combat, turn resolution)
- Integration tests for WebSocket communication
- API endpoint tests with FastAPI TestClient
- Load tests for simultaneous turn processing
- Coverage requirement: >80%
- Test files location: `backend/tests/`

### Frontend Testing
- Component tests for game board interactions (Vitest + React Testing Library)
- Store tests for Zustand state management
- Service tests for API and WebSocket clients
- Integration tests for real-time updates
- Coverage requirement: >80%
- Test files location: `frontend/src/**/*.test.ts(x)`

### Running Tests
```bash
# Quick test all with coverage check
./run_tests.sh

# Backend specific
cd backend && pytest --cov=app --cov-fail-under=80

# Frontend specific  
cd frontend && npm run test:coverage

# Watch mode for development
cd frontend && npm run test:watch
```

### Test Structure
- `backend/tests/conftest.py` - Shared fixtures and test configuration
- `backend/tests/test_game_engine/` - Core game logic tests
- `backend/tests/test_api/` - API endpoint tests
- `backend/tests/test_websocket/` - WebSocket handler tests
- `backend/tests/test_integration/` - Full flow integration tests
- `frontend/src/test/setup.ts` - Frontend test setup and mocks

## Performance Considerations

- Pre-calculate legal moves for pieces to optimize planning phase
- Use Redis for active game state to minimize Firestore reads (15 min TTL)
- Implement connection pooling for database connections
- Batch Firestore writes when updating game history
- Use React.memo for piece components to prevent unnecessary re-renders
- All operations have 3-second timeout to ensure responsiveness

## Deployment Architecture

### Production Stack (Google Cloud Platform)
- **Frontend**: Firebase Hosting + Cloud CDN
- **Backend**: Cloud Run (auto-scaling 2-100 instances)
- **Database**: Firestore + Redis on Memory Store
- **WebSockets**: Cloud Run with 1-hour timeout
- **CI/CD**: Cloud Build with automated testing

### Development Strategy
- **Local**: Docker Compose with all services
- **Staging**: Separate GCP project, production-like
- **Production**: Blue-green deployment with canary releases

## Terrain System (Phase 2)
- **Plains**: No effect (default)
- **Hidden**: Other team cannot see who is in it until adjacent (2 squares)
- **Forest**: Blocks line of sight, Infantry gets +1 Attack
- **Hill**: +2 defense, archers can shoot over adjacent units
- **Fortification**: Only Siege Engines and War Elephants can destroy
- **River**: Costs 2 movement points to cross

## Common Troubleshooting

### "Firebase service account key not configured"
- Download key from Firebase Console → Project Settings → Service Accounts
- Set `GOOGLE_APPLICATION_CREDENTIALS` environment variable
- Run `python validate_setup.py` to verify

### "Redis is not running"
- Start Redis: `redis-server`
- Check if running: `redis-cli ping`
- Should return "PONG"

### "Request timeout" errors
- All operations have 3-second timeout
- Check Firebase and Redis connectivity
- Look for [TIMEOUT] tags in logs

### Test failures
- Current coverage ~38% (theoretical 85-90% when fully implemented)
- Some tests fail due to implementation gaps
- Run `pip install -r test-requirements.txt` for test dependencies

## Important Notes
- **Firebase Project**: yudharka-97535
- **Backend Port**: 8015
- **Frontend Port**: 5173 (Vite dev server)
- **All moves are simultaneous** - this is the core innovation
- **Turn time**: 30 seconds for planning ALL pieces
- **Authentication**: Firebase Auth (frontend) + Firebase Admin SDK (backend)

# important-instruction-reminders
Do what has been asked; nothing more, nothing less.
NEVER create files unless they're absolutely necessary for achieving your goal.
ALWAYS prefer editing an existing file to creating a new one.
NEVER proactively create documentation files (*.md) or README files. Only create documentation files if explicitly requested by the User.