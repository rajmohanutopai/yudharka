import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import Square from './Square';
import { Position } from '../../types/game';

describe('Square', () => {
  const defaultProps = {
    position: { row: 5, col: 5 } as Position,
    isSelected: false,
    isPossibleMove: false,
    hasPlannedMove: false,
    isUnderAttack: false,
    isHovered: false,
    terrain: null,
    onClick: vi.fn(),
    onMouseEnter: vi.fn(),
    onMouseLeave: vi.fn(),
  };

  it('renders with basic styling', () => {
    render(<Square {...defaultProps} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toBeInTheDocument();
    expect(square).toHaveClass('relative', 'aspect-square', 'border');
  });

  it('applies dark square styling for odd squares', () => {
    const darkPosition = { row: 0, col: 1 }; // (0 + 1) % 2 === 1
    render(<Square {...defaultProps} position={darkPosition} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('bg-amber-700');
  });

  it('applies light square styling for even squares', () => {
    const lightPosition = { row: 0, col: 0 }; // (0 + 0) % 2 === 0
    render(<Square {...defaultProps} position={lightPosition} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('bg-amber-100');
  });

  it('shows selected state styling', () => {
    render(<Square {...defaultProps} isSelected={true} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('ring-4', 'ring-blue-500', 'z-10');
  });

  it('shows possible move indicator', () => {
    render(<Square {...defaultProps} isPossibleMove={true} />);
    
    const moveIndicator = screen.getByTestId('move-indicator');
    expect(moveIndicator).toBeInTheDocument();
    expect(moveIndicator).toHaveClass('bg-green-500');
  });

  it('shows planned move indicator', () => {
    render(<Square {...defaultProps} hasPlannedMove={true} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('ring-2', 'ring-yellow-500');
  });

  it('shows under attack styling', () => {
    render(<Square {...defaultProps} isUnderAttack={true} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('bg-red-200');
  });

  it('shows hover effect', () => {
    render(<Square {...defaultProps} isHovered={true} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('brightness-110');
  });

  it('displays forest terrain', () => {
    render(<Square {...defaultProps} terrain="forest" />);
    
    expect(screen.getByText('🌲')).toBeInTheDocument();
  });

  it('displays hill terrain', () => {
    render(<Square {...defaultProps} terrain="hill" />);
    
    expect(screen.getByText('⛰️')).toBeInTheDocument();
  });

  it('displays water terrain', () => {
    render(<Square {...defaultProps} terrain="water" />);
    
    expect(screen.getByText('💧')).toBeInTheDocument();
  });

  it('handles click events', () => {
    const onClick = vi.fn();
    render(<Square {...defaultProps} onClick={onClick} />);
    
    const square = screen.getByRole('button', { hidden: true });
    fireEvent.click(square);
    
    expect(onClick).toHaveBeenCalledWith(defaultProps.position);
  });

  it('handles mouse enter events', () => {
    const onMouseEnter = vi.fn();
    render(<Square {...defaultProps} onMouseEnter={onMouseEnter} />);
    
    const square = screen.getByRole('button', { hidden: true });
    fireEvent.mouseEnter(square);
    
    expect(onMouseEnter).toHaveBeenCalled();
  });

  it('handles mouse leave events', () => {
    const onMouseLeave = vi.fn();
    render(<Square {...defaultProps} onMouseLeave={onMouseLeave} />);
    
    const square = screen.getByRole('button', { hidden: true });
    fireEvent.mouseLeave(square);
    
    expect(onMouseLeave).toHaveBeenCalled();
  });

  it('combines multiple states correctly', () => {
    render(
      <Square
        {...defaultProps}
        isSelected={true}
        isPossibleMove={true}
        terrain="forest"
        isHovered={true}
      />
    );
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('ring-4', 'ring-blue-500', 'brightness-110');
    expect(screen.getByText('🌲')).toBeInTheDocument();
    expect(screen.getByTestId('move-indicator')).toBeInTheDocument();
  });

  it('applies correct z-index for layering', () => {
    render(<Square {...defaultProps} isSelected={true} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('z-10');
  });

  it('maintains square aspect ratio', () => {
    render(<Square {...defaultProps} />);
    
    const square = screen.getByRole('button', { hidden: true });
    expect(square).toHaveClass('aspect-square');
  });
});