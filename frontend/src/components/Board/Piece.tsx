import React from 'react';
import { Piece, Position, PieceType, Direction } from '../../types/game';
import './Piece.css';

interface PieceProps {
  piece: Piece;
  isOwned: boolean;
  hasPlannedMove: boolean;
  plannedDestination?: Position | null;
}

const PieceComponent: React.FC<PieceProps> = ({
  piece,
  isOwned,
  hasPlannedMove,
  plannedDestination
}) => {
  const getPieceSymbol = (type: PieceType): string => {
    const symbols: Record<PieceType, { white: string; black: string }> = {
      [PieceType.KING]: { white: '♔', black: '♚' },
      [PieceType.INFANTRY]: { white: '♙', black: '♟' },
      [PieceType.LIGHT_CAVALRY]: { white: '♘', black: '♞' },
      [PieceType.HEAVY_CAVALRY]: { white: '♘', black: '♞' }, // Using same symbol with different styling
      [PieceType.ARCHER]: { white: '🏹', black: '🏹' },
      [PieceType.SIEGE_ENGINE]: { white: '🗿', black: '🗿' },
      [PieceType.WAR_ELEPHANT]: { white: '🐘', black: '🐘' }
    };
    
    const symbolSet = symbols[type];
    return symbolSet ? symbolSet[piece.owner] : '?';
  };
  
  const getFacingRotation = (facing: Direction): number => {
    const rotations: Record<Direction, number> = {
      [Direction.NORTH]: 0,
      [Direction.NORTHEAST]: 45,
      [Direction.EAST]: 90,
      [Direction.SOUTHEAST]: 135,
      [Direction.SOUTH]: 180,
      [Direction.SOUTHWEST]: 225,
      [Direction.WEST]: 270,
      [Direction.NORTHWEST]: 315
    };
    return rotations[facing] || 0;
  };
  
  const classNames = [
    'piece',
    piece.owner,
    piece.type,
    isOwned ? 'owned' : '',
    hasPlannedMove ? 'planned' : '',
    !piece.is_alive ? 'captured' : ''
  ].filter(Boolean).join(' ');
  
  const rotation = getFacingRotation(piece.facing);
  
  return (
    <div className={classNames}>
      <div 
        className="piece-symbol"
        style={{ transform: `rotate(${rotation}deg)` }}
      >
        {getPieceSymbol(piece.type)}
      </div>
      
      {/* Show charge indicator for siege engines */}
      {piece.type === PieceType.SIEGE_ENGINE && (
        <div className="siege-charge">
          {piece.siege_charge_turns}/3
        </div>
      )}
      
      {/* Show damage indicator for war elephants */}
      {piece.type === PieceType.WAR_ELEPHANT && piece.damage_taken > 0 && (
        <div className="elephant-damage">
          {piece.damage_taken}/3
        </div>
      )}
      
      {/* Facing indicator */}
      <div 
        className="facing-indicator"
        style={{ transform: `rotate(${rotation}deg)` }}
      />
      
      {/* Planned move arrow */}
      {hasPlannedMove && plannedDestination && (
        <div className="planned-move-arrow" />
      )}
    </div>
  );
};

export default PieceComponent;