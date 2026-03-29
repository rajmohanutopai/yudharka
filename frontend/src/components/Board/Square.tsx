import React from 'react';
import { Position, TerrainType } from '../../types/game';
import './Square.css';

interface SquareProps {
  position: Position;
  terrain?: TerrainType;
  isSelected: boolean;
  isPossibleMove: boolean;
  hasPlannedMove?: boolean;
  onClick: () => void;
  onHover: (position: Position | null) => void;
  children?: React.ReactNode;
}

const Square: React.FC<SquareProps> = ({
  position,
  terrain,
  isSelected,
  isPossibleMove,
  hasPlannedMove,
  onClick,
  onHover,
  children
}) => {
  const isLightSquare = (position.row + position.col) % 2 === 0;
  
  const classNames = [
    'board-square',
    isLightSquare ? 'light' : 'dark',
    isSelected ? 'selected' : '',
    isPossibleMove ? 'possible-move' : '',
    hasPlannedMove ? 'has-planned-move' : '',
    terrain ? `terrain-${terrain}` : ''
  ].filter(Boolean).join(' ');
  
  return (
    <div
      className={classNames}
      onClick={onClick}
      onMouseEnter={() => onHover(position)}
      onMouseLeave={() => onHover(null)}
    >
      {terrain && <div className="terrain-indicator">{getTerrainSymbol(terrain)}</div>}
      {isPossibleMove && <div className="move-indicator" />}
      {children}
    </div>
  );
};

function getTerrainSymbol(terrain: TerrainType): string {
  const symbols: Record<TerrainType, string> = {
    [TerrainType.PLAINS]: '',
    [TerrainType.HIDDEN]: '?',
    [TerrainType.FOREST]: '🌲',
    [TerrainType.HILL]: '⛰️',
    [TerrainType.FORTIFICATION]: '🏰',
    [TerrainType.RIVER]: '🌊'
  };
  return symbols[terrain] || '';
}

export default Square;