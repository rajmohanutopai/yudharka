import React, { useCallback, useEffect } from 'react';
import { useGameStore } from '../../stores/gameStore';
import { Position, Piece, Direction } from '../../types/game';
import Square from './Square';
import PieceComponent from './Piece';
import './GameBoard.css';

const GameBoard: React.FC = () => {
  const {
    game,
    yourColor,
    selectedPiece,
    plannedMoves,
    possibleMoves,
    selectPiece,
    planMove,
    setHoveredSquare
  } = useGameStore();
  
  const boardSize = 10;
  
  const handleSquareClick = useCallback((position: Position) => {
    if (!game || game.status !== 'active') return;
    
    // Get piece at position
    const piece = game.board_state.pieces.find(
      p => p.is_alive && p.position.row === position.row && p.position.col === position.col
    );
    
    if (selectedPiece) {
      // If we have a selected piece, try to move it
      const isValidMove = possibleMoves.some(
        pos => pos.row === position.row && pos.col === position.col
      );
      
      if (isValidMove) {
        // Calculate facing direction based on movement
        const facing = calculateFacing(selectedPiece.position, position);
        
        planMove({
          piece_id: selectedPiece.id,
          from_position: selectedPiece.position,
          to_position: position,
          facing
        });
      } else if (piece && piece.owner === yourColor) {
        // Select a different piece
        selectPiece(piece);
      } else {
        // Deselect
        selectPiece(null);
      }
    } else if (piece && piece.owner === yourColor) {
      // Select piece if it belongs to player
      selectPiece(piece);
    }
  }, [game, selectedPiece, possibleMoves, yourColor, selectPiece, planMove]);
  
  const handleSquareHover = useCallback((position: Position | null) => {
    setHoveredSquare(position);
  }, [setHoveredSquare]);
  
  /**
   * Calculate facing direction based on movement
   * 
   * CRITICAL INTEGRATION:
   * - Must match server-side calculation EXACTLY
   * - Used for combat calculations (directional defense)
   * - Affects piece vulnerability
   * 
   * ERROR CASES:
   * - Invalid movement (should never happen)
   * - Zero movement (returns default NORTH)
   * 
   * @param from - Starting position
   * @param to - Target position  
   * @returns Direction enum for facing
   */
  const calculateFacing = (from: Position, to: Position): Direction => {
    const dr = to.row - from.row;
    const dc = to.col - from.col;
    
    // INTEGRATION: Normalize to unit vector
    // This converts any movement to 8-directional facing
    const ndr = dr === 0 ? 0 : dr / Math.abs(dr);
    const ndc = dc === 0 ? 0 : dc / Math.abs(dc);
    
    // INTEGRATION POINT: Direction mapping
    // MUST match backend enum values exactly
    const directionMap: Record<string, Direction> = {
      '-1,0': Direction.NORTH,
      '-1,1': Direction.NORTHEAST,
      '0,1': Direction.EAST,
      '1,1': Direction.SOUTHEAST,
      '1,0': Direction.SOUTH,
      '1,-1': Direction.SOUTHWEST,
      '0,-1': Direction.WEST,
      '-1,-1': Direction.NORTHWEST
    };
    
    const key = `${ndr},${ndc}`;
    const direction = directionMap[key];
    
    if (!direction) {
      console.error(`[GAMEBOARD INTEGRATION ERROR] Invalid direction vector: ${key}`);
    }
    
    return direction || Direction.NORTH;
  };
  
  /**
   * Render the game board squares
   * 
   * INTEGRATION NOTES:
   * - Renders from white's perspective (bottom-left is 0,0)
   * - Each square is individually clickable/hoverable
   * - Visual state reflects game state + UI state
   * 
   * PERFORMANCE CONSIDERATIONS:
   * - 100 squares rendered each update
   * - Use React.memo on Square/Piece components
   * - Consider virtualization for mobile
   */
  const renderBoard = () => {
    const squares = [];
    
    // INTEGRATION: Board orientation
    // White plays from bottom, black from top
    // Row 0 is bottom of board visually
    for (let row = boardSize - 1; row >= 0; row--) {
      for (let col = 0; col < boardSize; col++) {
        const position = { row, col };
        const key = `${row}-${col}`;
        
        // INTEGRATION POINT: Find piece at position
        // This is O(n) search - consider optimization
        const piece = game?.board_state.pieces.find(
          p => p.is_alive && p.position.row === row && p.position.col === col
        );
        
        // INTEGRATION POINT: Find terrain
        // Terrain affects movement and combat
        const terrain = game?.board_state.terrain.find(
          t => t.position.row === row && t.position.col === col
        );
        
        // INTEGRATION: Check if valid move target
        // Calculated by game store based on piece type
        const isPossibleMove = possibleMoves.some(
          pos => pos.row === row && pos.col === col
        );
        
        // INTEGRATION: Check if piece has queued move
        // Shows movement preview before submission
        const hasPlannedMove = piece && plannedMoves.has(piece.id);
        
        // Get planned destination for animation
        const plannedDestination = hasPlannedMove 
          ? plannedMoves.get(piece.id)?.to_position 
          : null;
        
        // Debug logging for complex squares
        if (piece || isPossibleMove || hasPlannedMove) {
          console.debug(`[GAMEBOARD RENDER] Square ${key}:`, {
            piece: piece?.id,
            terrain: terrain?.type,
            isPossibleMove,
            hasPlannedMove
          });
        }
        
        // INTEGRATION POINT: Create square component
        // Each square manages its own visual state
        squares.push(
          <Square
            key={key}
            position={position}
            terrain={terrain?.type}
            isSelected={selectedPiece?.position.row === row && selectedPiece?.position.col === col}
            isPossibleMove={isPossibleMove}
            hasPlannedMove={hasPlannedMove}
            onClick={() => handleSquareClick(position)}
            onHover={handleSquareHover}
          >
            {/* INTEGRATION: Render piece if present */}
            {piece && (
              <PieceComponent
                piece={piece}
                isOwned={piece.owner === yourColor}
                hasPlannedMove={hasPlannedMove}
                plannedDestination={plannedDestination}
              />
            )}
          </Square>
        );
      }
    }
    
    return squares;
  };
  
  if (!game) {
    return <div className="game-board-loading">Loading game...</div>;
  }
  
  // INTEGRATION POINT: Main render
  // Combines board, pieces, and UI elements
  return (
    <div className="game-board-container">
      {/* INTEGRATION: Main board grid */}
      <div className="game-board">
        {renderBoard()}
      </div>
      
      {/* INTEGRATION: Row labels (1-10) */}
      {/* Note: Visual order is reversed (10 at top) */}
      <div className="board-labels-left">
        {Array.from({ length: boardSize }, (_, i) => (
          <div key={i} className="board-label">{boardSize - i}</div>
        ))}
      </div>
      
      {/* INTEGRATION: Column labels (A-J) */}
      <div className="board-labels-bottom">
        {Array.from({ length: boardSize }, (_, i) => (
          <div key={i} className="board-label">{String.fromCharCode(65 + i)}</div>
        ))}
      </div>
    </div>
  );
};

export default GameBoard;