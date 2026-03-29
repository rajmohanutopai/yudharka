import { create } from 'zustand';
import { Game, Move, Piece, Position, Direction, PlayerColor } from '../types/game';

/**
 * Game Store - Central state management for game UI
 * 
 * INTEGRATION ARCHITECTURE:
 * - Single source of truth for game state
 * - Syncs with WebSocket updates
 * - Manages local UI state (selections, hovers)
 * - Handles move planning before submission
 * 
 * CRITICAL INTEGRATION POINTS:
 * 1. Game state updates from WebSocket
 * 2. Move validation and planning
 * 3. UI state management (selections)
 * 4. Timer synchronization
 * 
 * STATE CATEGORIES:
 * - Server State: game, yourColor, timeRemaining
 * - Local State: plannedMoves, selectedPiece
 * - UI State: hoveredSquare, possibleMoves
 */
interface GameState {
  // SERVER STATE - Updated via WebSocket
  game: Game | null;                    // Current game state from server
  yourColor: PlayerColor | null;        // Player's assigned color
  timeRemaining: number | null;         // Seconds left in current turn
  canSubmitMoves: boolean;              // Whether moves can be submitted
  
  // LOCAL STATE - Managed locally until submission
  plannedMoves: Map<string, Move>;      // Moves queued for submission
  selectedPiece: Piece | null;          // Currently selected piece
  
  // UI STATE - Pure presentation state
  hoveredSquare: Position | null;       // Mouse hover position
  possibleMoves: Position[];            // Valid moves for selected piece
  
  // ACTIONS - State mutations
  setGame: (game: Game, yourColor: PlayerColor) => void;
  setTimeRemaining: (time: number) => void;
  selectPiece: (piece: Piece | null) => void;
  planMove: (move: Move) => void;
  cancelMove: (pieceId: string) => void;
  clearMoves: () => void;
  setHoveredSquare: (position: Position | null) => void;
  setPossibleMoves: (positions: Position[]) => void;
}

/**
 * Create Zustand store with game state
 * 
 * INTEGRATION NOTES:
 * - Store is singleton, shared across all components
 * - Updates trigger re-renders automatically
 * - Actions are synchronous for immediate UI feedback
 * - WebSocket handlers call these actions
 */
export const useGameStore = create<GameState>((set) => ({
  // INITIAL STATE - All null/empty until game loads
  game: null,
  yourColor: null,
  timeRemaining: null,
  canSubmitMoves: false,
  plannedMoves: new Map(),
  selectedPiece: null,
  hoveredSquare: null,
  possibleMoves: [],
  
  // INTEGRATION ACTION: Update game state from server
  // Called by WebSocket on 'game:state' events
  setGame: (game, yourColor) => {
    console.log('[GAMESTORE INTEGRATION] Setting game state:', {
      gameId: game.id,
      status: game.status,
      turn: game.current_turn,
      yourColor
    });
    
    set({
      game,
      yourColor,
      // CRITICAL: Only allow moves in active games
      canSubmitMoves: game.status === 'active',
      // INTEGRATION: Clear selections on game update
      selectedPiece: null,
      possibleMoves: []
    });
  },
  
  // INTEGRATION ACTION: Update turn timer
  // Called by WebSocket on 'time:update' events
  setTimeRemaining: (time) => {
    // Log warnings for low time
    if (time <= 10 && time > 0) {
      console.warn(`[GAMESTORE INTEGRATION] Low time warning: ${time}s remaining`);
    }
    set({ timeRemaining: time });
  },
  
  // INTEGRATION ACTION: Select a piece for movement
  // Triggers move calculation and UI updates
  selectPiece: (piece) => set((state) => {
    // VALIDATION: Clear selection if null
    if (!piece) {
      console.log('[GAMESTORE INTEGRATION] Clearing piece selection');
      return { selectedPiece: null, possibleMoves: [] };
    }
    
    // VALIDATION: Can't select during inactive game
    if (!state.canSubmitMoves) {
      console.warn('[GAMESTORE INTEGRATION] Cannot select piece - game not active');
      return state;
    }
    
    // VALIDATION: Can't select opponent's pieces
    if (piece.owner !== state.yourColor) {
      console.warn('[GAMESTORE INTEGRATION] Cannot select opponent piece');
      return state;
    }
    
    console.log(`[GAMESTORE INTEGRATION] Selecting piece: ${piece.id}`);
    
    // INTEGRATION POINT: Calculate valid moves
    // This must match server-side movement rules
    const possibleMoves = calculatePossibleMoves(piece, state.game?.board_state);
    
    console.log(`[GAMESTORE INTEGRATION] Calculated ${possibleMoves.length} possible moves`);
    
    return { selectedPiece: piece, possibleMoves };
  }),
  
  // INTEGRATION ACTION: Plan a move (local state)
  // Move is stored locally until submission
  planMove: (move) => set((state) => {
    console.log(`[GAMESTORE INTEGRATION] Planning move:`, {
      pieceId: move.piece_id,
      from: move.from_position,
      to: move.to_position,
      facing: move.facing
    });
    
    // INTEGRATION: Update planned moves map
    // Only one move per piece allowed
    const newMoves = new Map(state.plannedMoves);
    newMoves.set(move.piece_id, move);
    
    // Log total planned moves
    console.log(`[GAMESTORE INTEGRATION] Total planned moves: ${newMoves.size}`);
    
    return { 
      plannedMoves: newMoves,
      // INTEGRATION: Clear selection after planning
      selectedPiece: null,
      possibleMoves: []
    };
  }),
  
  // INTEGRATION ACTION: Cancel a planned move
  // Used for undo functionality
  cancelMove: (pieceId) => set((state) => {
    console.log(`[GAMESTORE INTEGRATION] Cancelling move for piece: ${pieceId}`);
    
    const newMoves = new Map(state.plannedMoves);
    const hadMove = newMoves.delete(pieceId);
    
    if (!hadMove) {
      console.warn(`[GAMESTORE INTEGRATION] No move found to cancel for piece: ${pieceId}`);
    }
    
    return { plannedMoves: newMoves };
  }),
  
  // INTEGRATION ACTION: Clear all planned moves
  // Called after submission or turn end
  clearMoves: () => {
    console.log('[GAMESTORE INTEGRATION] Clearing all planned moves');
    set({ plannedMoves: new Map() });
  },
  
  // UI ACTION: Track hovered square for visual feedback
  setHoveredSquare: (position) => set({ hoveredSquare: position }),
  
  // UI ACTION: Set possible moves (rarely used directly)
  setPossibleMoves: (positions) => set({ possibleMoves: positions })
}));

/**
 * Calculate possible moves for a piece
 * 
 * CRITICAL INTEGRATION:
 * - Must match server-side movement validation EXACTLY
 * - Any mismatch causes moves to be rejected
 * - This is for UI feedback only - server validates all moves
 * 
 * MOVEMENT RULES:
 * - King: 1 square any direction
 * - Infantry: 1 square any direction (bonus when stationary)
 * - Light Cavalry: 3 squares any direction
 * - Heavy Cavalry: 2 squares orthogonal only
 * - Archer: 2 squares diagonal only
 * - Priest: 1 square any direction (heal adjacent)
 * - War Elephant: 1 square any direction (can switch sides)
 * - Siege Engine: Cannot move after placement
 * - General: 1 square any direction (boosts adjacent)
 * 
 * VALIDATION CHECKS:
 * - Board boundaries (0-9 for both axes)
 * - Piece-specific movement patterns
 * - Terrain restrictions (TODO)
 * - Other piece blocking (TODO)
 * 
 * @param piece - The piece to calculate moves for
 * @param boardState - Current board state with pieces and terrain
 * @returns Array of valid target positions
 */
function calculatePossibleMoves(piece: Piece, boardState?: any): Position[] {
  if (!boardState) {
    console.warn('[GAMESTORE INTEGRATION] No board state for move calculation');
    return [];
  }
  
  const moves: Position[] = [];
  const { row, col } = piece.position;
  
  // INTEGRATION: Movement ranges by piece type
  // These MUST match backend constants
  const moveRanges: Record<string, number> = {
    king: 1,
    general: 1,
    infantry: 1,
    priest: 1,
    light_cavalry: 3,
    heavy_cavalry: 2,
    archer: 2,
    siege_engine: 0,  // Cannot move
    war_elephant: 1
  };
  
  const range = moveRanges[piece.type] || 1;
  
  // INTEGRATION: Special case for siege engines
  if (piece.type === 'siege_engine') {
    console.log('[GAMESTORE INTEGRATION] Siege engine cannot move');
    return [];
  }
  
  // INTEGRATION: Generate all possible positions within range
  for (let dr = -range; dr <= range; dr++) {
    for (let dc = -range; dc <= range; dc++) {
      // Skip current position
      if (dr === 0 && dc === 0) continue;
      
      const newRow = row + dr;
      const newCol = col + dc;
      
      // VALIDATION: Check board bounds
      if (newRow < 0 || newRow >= 10 || newCol < 0 || newCol >= 10) {
        continue;
      }
      
      // INTEGRATION: Apply piece-specific movement patterns
      // These rules MUST match backend validation
      
      // Heavy cavalry - orthogonal only (no diagonals)
      if (piece.type === 'heavy_cavalry' && dr !== 0 && dc !== 0) {
        continue;
      }
      
      // Archer - diagonal only (no orthogonal)
      if (piece.type === 'archer' && (dr === 0 || dc === 0)) {
        continue;
      }
      
      // TODO: Check for blocking pieces
      // const blockingPiece = boardState.pieces.find(
      //   p => p.is_alive && p.position.row === newRow && p.position.col === newCol
      // );
      // if (blockingPiece) continue;
      
      // TODO: Check terrain restrictions
      // const terrain = boardState.terrain.find(
      //   t => t.position.row === newRow && t.position.col === newCol
      // );
      // if (terrain?.type === 'water' && !canCrossWater(piece)) continue;
      
      // INTEGRATION: Add valid move
      moves.push({ row: newRow, col: newCol });
    }
  }
  
  console.log(`[GAMESTORE INTEGRATION] Calculated ${moves.length} moves for ${piece.type} at (${row},${col})`);
  
  return moves;
}