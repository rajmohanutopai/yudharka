# Yudharka: Complete System Architecture

## Executive Summary

Yudharka is a strategic war chess game featuring simultaneous turn-based gameplay on a 10x10 grid. This document outlines a cloud-native architecture leveraging Google Cloud Platform and Firebase services, designed for scalability, real-time gameplay, and cross-platform support.

### Technology Stack
- **Frontend**: React (PWA) on Firebase Hosting
- **Backend**: FastAPI on Cloud Run
- **Database**: Firestore (persistent) + Redis on Memory Store (cache)
- **Auth**: Firebase Authentication
- **Real-time**: WebSockets via Cloud Run
- **CDN**: Firebase Hosting + Cloud CDN

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                              │
├─────────────────────────┬────────────────────┬──────────────────┤
│   React PWA (Web)       │  Mobile (Future)   │  Desktop (Future)│
└────────────┬────────────┴────────────────────┴──────────────────┘
             │
             ├──────── HTTPS/WSS ────────┐
             │                           │
┌────────────▼────────────┐  ┌──────────▼──────────────┐
│   Firebase Hosting      │  │    Cloud Run            │
│   - Static Assets       │  │    - FastAPI            │
│   - Service Worker      │  │    - WebSocket Server   │
│   - CDN                 │  │    - Game Logic         │
└─────────────────────────┘  └────────┬──────────────────┘
                                      │
┌─────────────────────────────────────┼─────────────────────────────┐
│                          Service Layer                             │
├─────────────┬──────────────┬────────┴────────┬───────────────────┤
│   Game      │  Matchmaking │    AI Service   │  Analytics        │
│   Engine    │  Service     │    (Phase 2)    │  Service          │
└─────────────┴──────────────┴─────────────────┴───────────────────┘
                                      │
┌─────────────────────────────────────┼─────────────────────────────┐
│                           Data Layer                               │
├─────────────┬──────────────────────┬┴────────────────────────────┤
│  Firestore  │   Redis Memory Store │   Cloud Storage             │
│  (Primary)  │   (Cache/Real-time)  │   (Replays/Assets)         │
└─────────────┴──────────────────────┴─────────────────────────────┘
```

## Component Architecture

### 1. Client Layer

#### 1.1 React Progressive Web App
**Responsibilities:**
- Game board rendering and animations
- Move planning interface
- Real-time game state synchronization
- Offline AI play capability

**Key Features:**
- **State Management**: Zustand for game state, React Query for server state
- **Real-time**: Socket.io client with automatic reconnection
- **Performance**: React.memo for piece components, virtualized move history
- **PWA Features**: 
  - Service worker for offline play
  - Web push notifications
  - App-like experience on mobile

**Component Structure:**
```
src/
├── components/
│   ├── Board/
│   │   ├── GameBoard.tsx
│   │   ├── Square.tsx
│   │   ├── Piece.tsx
│   │   └── TerrainOverlay.tsx
│   ├── UI/
│   │   ├── MoveTimer.tsx
│   │   ├── PieceSelector.tsx
│   │   └── CombatPreview.tsx
│   └── Game/
│       ├── PlanningPhase.tsx
│       ├── ResolutionPhase.tsx
│       └── GameEndModal.tsx
├── hooks/
│   ├── useGameState.ts
│   ├── useWebSocket.ts
│   └── useMoveValidation.ts
├── services/
│   ├── gameEngine.ts
│   ├── websocket.ts
│   └── api.ts
└── stores/
    ├── gameStore.ts
    └── userStore.ts
```

### 2. Backend Services

#### 2.1 FastAPI Application (Cloud Run)

**Core Modules:**

```python
app/
├── api/
│   ├── routes/
│   │   ├── game.py        # Game CRUD operations
│   │   ├── matchmaking.py # Queue management
│   │   ├── moves.py       # Move submission/validation
│   │   └── auth.py        # Firebase auth integration
│   └── websocket/
│       ├── connection_manager.py
│       └── game_handler.py
├── core/
│   ├── game_engine/
│   │   ├── board.py       # Board state representation
│   │   ├── pieces.py      # Piece definitions & behaviors
│   │   ├── movement.py    # Movement validation
│   │   ├── combat.py      # Combat resolution
│   │   └── turn_resolver.py # Simultaneous turn resolution
│   ├── models/
│   │   ├── game.py
│   │   ├── player.py
│   │   └── move.py
│   └── services/
│       ├── redis_service.py
│       ├── firestore_service.py
│       └── matchmaking_service.py
└── workers/
    ├── turn_processor.py  # Async turn resolution
    └── game_cleanup.py    # Stale game removal
```

**Key APIs:**
```
POST   /api/games                  # Create new game
GET    /api/games/{game_id}        # Get game state
POST   /api/games/{game_id}/moves  # Submit turn moves
WS     /ws/games/{game_id}         # Real-time connection
POST   /api/matchmaking/queue      # Join matchmaking
DELETE /api/matchmaking/queue      # Leave queue
```

#### 2.2 Game Engine Core

**Turn Resolution Flow:**
1. **Move Collection Phase** (30 seconds)
   - Collect moves from both players
   - Store in Redis with timestamp
   - Validate basic move legality

2. **Resolution Phase**
   ```python
   async def resolve_turn(game_id: str):
       # 1. Retrieve all moves
       moves = await redis.get_turn_moves(game_id)
       
       # 2. Process movements
       new_positions = calculate_new_positions(moves)
       collisions = detect_collisions(new_positions)
       resolved_positions = resolve_collisions(collisions)
       
       # 3. Process combat
       combats = identify_combats(resolved_positions)
       combat_results = resolve_all_combats(combats)
       
       # 4. Apply special abilities
       special_effects = process_special_abilities(resolved_positions)
       
       # 5. Update game state
       new_state = apply_all_changes(
           resolved_positions, 
           combat_results, 
           special_effects
       )
       
       # 6. Check victory conditions
       winner = check_victory_conditions(new_state)
       
       # 7. Broadcast results
       await broadcast_turn_results(game_id, new_state, winner)
   ```

**Collision Resolution Algorithm:**
```python
def resolve_collision(piece1: Piece, piece2: Piece, square: Square):
    # Stationary piece has priority
    if not piece1.moved and piece2.moved:
        return piece1, push_back(piece2)
    if piece1.moved and not piece2.moved:
        return piece2, push_back(piece1)
    
    # Both moved - compare attack points
    p1_attack = calculate_attack(piece1, piece2)
    p2_attack = calculate_attack(piece2, piece1)
    
    if p1_attack > p2_attack:
        return piece1, push_back(piece2)
    elif p2_attack > p1_attack:
        return piece2, push_back(piece1)
    else:
        # Tie - both pushed back
        return push_back(piece1), push_back(piece2)
```

### 3. Data Architecture

#### 3.1 Firestore Schema

```javascript
// Users Collection
users/{userId} = {
  username: string,
  email: string,
  elo: number,
  stats: {
    gamesPlayed: number,
    wins: number,
    losses: number,
    draws: number
  },
  preferences: {
    theme: string,
    notifications: boolean,
    soundEnabled: boolean
  },
  createdAt: timestamp,
  lastActive: timestamp
}

// Games Collection
games/{gameId} = {
  players: {
    white: userId,
    black: userId
  },
  status: 'setup' | 'active' | 'completed',
  currentTurn: number,
  boardState: {
    pieces: Array<{
      id: string,
      type: PieceType,
      position: {row: number, col: number},
      facing: Direction,
      owner: 'white' | 'black',
      special: object // piece-specific state
    }>,
    terrain: Array<{
      position: {row: number, col: number},
      type: TerrainType
    }>
  },
  moveHistory: Array<TurnData>,
  timeControl: {
    turnTime: number,
    increment: number
  },
  winner: userId | null,
  startedAt: timestamp,
  completedAt: timestamp
}

// Matches Collection (completed games)
matches/{matchId} = {
  // Same as games, but immutable
  replay: compressedReplayData
}
```

#### 3.2 Redis Schema

```javascript
// Active game state
game:{gameId}:state = {
  ...firestore_game_data,
  lastUpdate: timestamp,
  connectionStatus: {
    white: 'connected' | 'disconnected',
    black: 'connected' | 'disconnected'
  }
}

// Current turn moves
game:{gameId}:moves:{turnNumber} = {
  white: Array<Move> | null,
  black: Array<Move> | null,
  submittedAt: {
    white: timestamp | null,
    black: timestamp | null
  }
}

// Turn timer
game:{gameId}:timer = {
  turnStarted: timestamp,
  turnEnds: timestamp,
  currentPlayer: 'both' | 'white' | 'black'
}

// Matchmaking queue
matchmaking:queue:{elo_range} = Set<userId>

// WebSocket connections
ws:connections:{userId} = {
  gameId: string,
  socketId: string,
  connectedAt: timestamp
}
```

### 4. Real-time Communication

#### 4.1 WebSocket Event Protocol

**Client → Server Events:**
```typescript
interface ClientEvents {
  'game:join': { gameId: string };
  'move:submit': { moves: Move[] };
  'move:undo': { pieceId: string };
  'turn:confirm': {};
  'chat:send': { message: string };
  'game:resign': {};
}
```

**Server → Client Events:**
```typescript
interface ServerEvents {
  'game:state': { state: GameState };
  'turn:start': { turnNumber: number, deadline: timestamp };
  'move:accepted': { pieceId: string, move: Move };
  'move:rejected': { pieceId: string, reason: string };
  'turn:resolution': { 
    movements: Movement[],
    combats: Combat[],
    newState: GameState 
  };
  'game:end': { winner: PlayerId, reason: string };
  'player:disconnected': { playerId: string };
  'player:reconnected': { playerId: string };
}
```

#### 4.2 Connection Management

```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.game_connections: Dict[str, Set[str]] = {}
    
    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        
    async def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            
    async def broadcast_to_game(self, game_id: str, message: dict):
        if game_id in self.game_connections:
            for user_id in self.game_connections[game_id]:
                if user_id in self.active_connections:
                    await self.send_personal_message(message, user_id)
```

### 5. Scalability & Performance

#### 5.1 Horizontal Scaling Strategy

**Cloud Run Auto-scaling Configuration:**
```yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: yudharka-game-service
spec:
  template:
    metadata:
      annotations:
        run.googleapis.com/execution-environment: gen2
        autoscaling.knative.dev/minScale: "2"
        autoscaling.knative.dev/maxScale: "100"
        autoscaling.knative.dev/target: "80"
    spec:
      containerConcurrency: 1000
      timeoutSeconds: 3600  # 1 hour for WebSocket
      containers:
      - image: gcr.io/project/yudharka-backend
        resources:
          limits:
            cpu: "2"
            memory: "2Gi"
```

#### 5.2 Caching Strategy

**Multi-level Cache:**
1. **Browser Cache**: Static assets, sprites (1 year)
2. **Service Worker**: Game engine, offline AI
3. **CDN Cache**: Firebase Hosting automatic CDN
4. **Redis Cache**: Active games, hot data (15 min TTL)
5. **Application Cache**: In-memory game state

#### 5.3 Performance Optimizations

**Frontend:**
- Lazy load piece animations
- Virtual scrolling for move history
- WebWorker for AI calculations
- Debounced move validation

**Backend:**
- Connection pooling for Redis/Firestore
- Batch Firestore writes
- Async turn resolution
- Pre-calculated move possibilities

### 6. Security Architecture

#### 6.1 Authentication Flow

```
1. User logs in via Firebase Auth
2. Client receives JWT token
3. Token sent in Authorization header
4. Cloud Run validates token
5. User context extracted and cached
```

#### 6.2 Game Security

**Move Validation:**
```python
async def validate_move(game: Game, player: Player, move: Move):
    # 1. Verify player owns piece
    if move.piece.owner != player.id:
        raise InvalidMoveError("Not your piece")
    
    # 2. Verify it's player's turn
    if game.current_phase != "planning":
        raise InvalidMoveError("Not planning phase")
    
    # 3. Verify move is legal for piece type
    if not is_legal_move(move.piece, move.destination):
        raise InvalidMoveError("Illegal move for piece type")
    
    # 4. Verify path is clear (if needed)
    if requires_clear_path(move.piece.type):
        if not is_path_clear(game.board, move):
            raise InvalidMoveError("Path blocked")
    
    # 5. Anti-cheat: Verify timing
    if move.timestamp - game.turn_start > TURN_TIME:
        raise InvalidMoveError("Move submitted too late")
```

### 7. Monitoring & Operations

#### 7.1 Key Metrics

**Application Metrics:**
```yaml
game_metrics:
  - active_games_count
  - games_per_minute
  - average_game_duration
  - turn_resolution_time
  - moves_per_second

performance_metrics:
  - api_latency_p50/p95/p99
  - websocket_latency
  - turn_resolution_duration
  - database_query_time

business_metrics:
  - daily_active_users
  - concurrent_players
  - matchmaking_wait_time
  - game_completion_rate
```

#### 7.2 Logging Strategy

```python
# Structured logging
logger.info("turn_resolved", extra={
    "game_id": game_id,
    "turn_number": turn_number,
    "resolution_time_ms": resolution_time,
    "moves_processed": len(moves),
    "combats_resolved": len(combats),
    "winner": winner_id
})
```

### 8. Development Workflow

#### 8.1 CI/CD Pipeline

```yaml
# Cloud Build configuration
steps:
  # Run tests
  - name: 'python:3.11'
    entrypoint: 'pytest'
    args: ['tests/', '--cov=app']
  
  # Build container
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/yudharka-backend', '.']
  
  # Deploy to Cloud Run
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: 'gcloud'
    args: ['run', 'deploy', 'yudharka-backend', '--image', 'gcr.io/$PROJECT_ID/yudharka-backend']
```

#### 8.2 Environment Strategy

- **Development**: Local with Docker Compose
- **Staging**: Separate GCP project, production-like
- **Production**: Blue-green deployment with canary

### 9. Cost Optimization

#### 9.1 Resource Usage Estimates

**Monthly costs at 1,000 DAU:**
- Cloud Run: ~$50 (2M requests, 100GB egress)
- Firestore: ~$30 (1M reads, 500K writes)
- Redis Memory Store: ~$40 (1GB instance)
- Firebase Hosting: ~$10
- **Total**: ~$130/month

#### 9.2 Cost Optimization Strategies

1. **Firestore**: Batch writes, optimize queries
2. **Cloud Run**: Optimize cold starts, connection pooling
3. **Redis**: Aggressive TTLs, data compression
4. **CDN**: Long cache headers, image optimization

### 10. Future Considerations

#### 10.1 Phase 2 Features
- AI Service with multiple personalities
- Tournament system with brackets
- Replay system with commentary
- Mobile native apps

#### 10.2 Phase 3 Features
- Steam integration
- Advanced AI with machine learning
- User-generated content (maps, rules)
- Esports features (spectator mode, streaming)

#### 10.3 Technical Debt Prevention
- Comprehensive testing (unit, integration, e2e)
- Regular dependency updates
- Performance profiling
- Code quality metrics

## Implementation Roadmap

### Phase 1: MVP (Months 1-2)
- [ ] Basic game engine
- [ ] Simple matchmaking
- [ ] Core UI components
- [ ] Firebase integration

### Phase 2: Beta (Months 3-4)
- [ ] All piece types
- [ ] Terrain system
- [ ] Ranking system
- [ ] Performance optimization

### Phase 3: Launch (Months 5-6)
- [ ] Polish and animations
- [ ] Tutorial system
- [ ] Social features
- [ ] Mobile optimization

This architecture provides a solid foundation that can start simple and scale to support thousands of concurrent players while maintaining sub-100ms response times for game actions.