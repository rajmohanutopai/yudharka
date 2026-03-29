# Firestore Database Schema for Yudharka

## Collections Structure

### 1. `users` Collection
Stores user profiles and statistics.

```javascript
users/{userId} = {
  // Basic Info
  uid: string,
  email: string,
  displayName: string,
  photoURL: string (optional),
  
  // Game Statistics
  gamesPlayed: number,
  gamesWon: number,
  gamesLost: number,
  gamesDraw: number,
  winRate: number, // Calculated: gamesWon / gamesPlayed
  
  // Rating System
  rating: number, // ELO rating, starts at 1200
  highestRating: number,
  
  // Timestamps
  createdAt: timestamp,
  lastActiveAt: timestamp,
  
  // Preferences
  preferences: {
    soundEnabled: boolean,
    theme: 'light' | 'dark',
    notifications: boolean
  }
}
```

### 2. `games` Collection
Stores all game data including board state and history.

```javascript
games/{gameId} = {
  // Game Identification
  id: string,
  
  // Players
  white_player_id: string,
  black_player_id: string,
  
  // Game Status
  status: 'setup' | 'active' | 'completed',
  winner: 'white' | 'black' | null,
  victory_reason: string, // 'checkmate', 'resignation', 'timeout', etc.
  
  // Turn Information
  current_turn: number,
  current_phase: 'planning' | 'resolution' | 'facing',
  turn_deadline: timestamp,
  
  // Board State
  board_state: {
    pieces: [
      {
        id: string,
        type: 'king' | 'infantry' | 'archer' | 'cavalry_light' | 'cavalry_heavy' | 'siege_engine' | 'war_elephant',
        owner: 'white' | 'black',
        position: { row: number, col: number },
        facing: 'north' | 'south' | 'east' | 'west',
        is_alive: boolean,
        has_moved: boolean,
        
        // Piece-specific state
        siege_charge_turns: number, // For siege engines
        damage_taken: number, // For war elephants
        movement_points_used: number // For multi-move pieces
      }
    ],
    terrain: [
      {
        position: { row: number, col: number },
        type: 'plains' | 'forest' | 'hill' | 'river' | 'fortification' | 'hidden'
      }
    ]
  },
  
  // Move History
  move_history: [
    {
      turn: number,
      white_moves: [
        {
          piece_id: string,
          from_position: { row: number, col: number },
          to_position: { row: number, col: number },
          facing: string,
          timestamp: timestamp
        }
      ],
      black_moves: [...], // Same structure
      resolution: {
        movements: [...], // Final positions after collision resolution
        combats: [...], // Combat results
        captures: [...] // Pieces captured
      }
    }
  ],
  
  // Time Control
  turn_time_seconds: number, // Default: 30
  total_time_seconds: number, // Optional: total game time limit
  
  // Timestamps
  created_at: timestamp,
  started_at: timestamp,
  completed_at: timestamp,
  last_move_at: timestamp
}
```

### 3. `matches` Collection (Completed Games Archive)
Stores completed games for history and replay.

```javascript
matches/{matchId} = {
  // Copy of completed game data
  ...gameData,
  
  // Additional metadata
  replay_data: compressedString, // Compressed move history for replay
  final_position_fen: string, // Final board position in FEN-like notation
  
  // Ratings changes
  rating_changes: {
    white: { before: number, after: number, change: number },
    black: { before: number, after: number, change: number }
  }
}
```

### 4. `active_games` Collection (Optional - for quick queries)
Index of active games for matchmaking and dashboard.

```javascript
active_games/{gameId} = {
  game_id: string,
  white_player_id: string,
  black_player_id: string,
  status: 'waiting' | 'active',
  current_turn: number,
  last_move_at: timestamp,
  created_at: timestamp
}
```

## Firestore Security Rules

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // Helper functions
    function isAuthenticated() {
      return request.auth != null;
    }
    
    function isPlayer(gameData) {
      return request.auth.uid == gameData.white_player_id || 
             request.auth.uid == gameData.black_player_id;
    }
    
    // Users collection
    match /users/{userId} {
      allow read: if isAuthenticated();
      allow write: if isAuthenticated() && request.auth.uid == userId;
    }
    
    // Games collection
    match /games/{gameId} {
      allow read: if isAuthenticated() && isPlayer(resource.data);
      allow create: if isAuthenticated() && 
                      (request.auth.uid == request.resource.data.white_player_id || 
                       request.auth.uid == request.resource.data.black_player_id);
      allow update: if isAuthenticated() && isPlayer(resource.data);
      allow delete: if false; // Games should never be deleted
    }
    
    // Matches collection (read-only archive)
    match /matches/{matchId} {
      allow read: if isAuthenticated() && isPlayer(resource.data);
      allow write: if false; // Only server can write completed matches
    }
    
    // Active games index
    match /active_games/{gameId} {
      allow read: if isAuthenticated();
      allow write: if false; // Only server can write
    }
  }
}
```

## Indexes to Create

In Firebase Console, create these composite indexes:

1. **For user's active games**:
   - Collection: `games`
   - Fields: `white_player_id` (Ascending), `status` (Ascending), `created_at` (Descending)
   - Collection: `games`
   - Fields: `black_player_id` (Ascending), `status` (Ascending), `created_at` (Descending)

2. **For user's completed games**:
   - Collection: `matches`
   - Fields: `white_player_id` (Ascending), `completed_at` (Descending)
   - Collection: `matches`
   - Fields: `black_player_id` (Ascending), `completed_at` (Descending)

3. **For leaderboard**:
   - Collection: `users`
   - Fields: `rating` (Descending), `gamesPlayed` (Descending)

## Setup Instructions

1. **Create the collections** (they'll be created automatically when you first write to them)

2. **Set up security rules**:
   - Go to Firebase Console > Firestore Database > Rules
   - Copy and paste the security rules above
   - Click "Publish"

3. **Create indexes**:
   - Go to Firebase Console > Firestore Database > Indexes
   - Add the composite indexes listed above

4. **For development**, you can temporarily use less restrictive rules:
   ```javascript
   rules_version = '2';
   service cloud.firestore {
     match /databases/{database}/documents {
       match /{document=**} {
         allow read, write: if request.auth != null;
       }
     }
   }
   ```

## Notes

- The backend service already expects this structure (see `GameModel` in your code)
- Redis will cache active games for performance
- Firestore stores the persistent state
- The `test-game-id` will be created automatically with this structure