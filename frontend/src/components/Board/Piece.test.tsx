import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import Piece from './Piece';
import { PieceType, PlayerColor, Direction } from '../../types/game';

describe('Piece', () => {
  const defaultProps = {
    type: PieceType.INFANTRY,
    owner: PlayerColor.WHITE,
    facing: Direction.NORTH,
    damage: 0,
  };

  describe('piece symbols', () => {
    it('renders white king correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.KING} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♔')).toBeInTheDocument();
    });

    it('renders black king correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.KING} owner={PlayerColor.BLACK} />);
      expect(screen.getByText('♚')).toBeInTheDocument();
    });

    it('renders white general correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.GENERAL} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♕')).toBeInTheDocument();
    });

    it('renders black general correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.GENERAL} owner={PlayerColor.BLACK} />);
      expect(screen.getByText('♛')).toBeInTheDocument();
    });

    it('renders white heavy cavalry correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.HEAVY_CAVALRY} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♘')).toBeInTheDocument();
    });

    it('renders black heavy cavalry correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.HEAVY_CAVALRY} owner={PlayerColor.BLACK} />);
      expect(screen.getByText('♞')).toBeInTheDocument();
    });

    it('renders white light cavalry correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.LIGHT_CAVALRY} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♘')).toBeInTheDocument();
    });

    it('renders white elephant correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.ELEPHANT} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♖')).toBeInTheDocument();
    });

    it('renders black elephant correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.ELEPHANT} owner={PlayerColor.BLACK} />);
      expect(screen.getByText('♜')).toBeInTheDocument();
    });

    it('renders white archer correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.ARCHER} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♗')).toBeInTheDocument();
    });

    it('renders black archer correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.ARCHER} owner={PlayerColor.BLACK} />);
      expect(screen.getByText('♝')).toBeInTheDocument();
    });

    it('renders white infantry correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.INFANTRY} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♙')).toBeInTheDocument();
    });

    it('renders black infantry correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.INFANTRY} owner={PlayerColor.BLACK} />);
      expect(screen.getByText('♟')).toBeInTheDocument();
    });

    it('renders white priest correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.PRIEST} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♗')).toBeInTheDocument();
    });

    it('renders white siege engine correctly', () => {
      render(<Piece {...defaultProps} type={PieceType.SIEGE_ENGINE} owner={PlayerColor.WHITE} />);
      expect(screen.getByText('♖')).toBeInTheDocument();
    });
  });

  describe('facing direction indicators', () => {
    it('shows north facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.NORTH} />);
      const indicator = screen.getByText('↑');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('top-0');
    });

    it('shows northeast facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.NORTHEAST} />);
      const indicator = screen.getByText('↗');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('top-0', 'right-0');
    });

    it('shows east facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.EAST} />);
      const indicator = screen.getByText('→');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('right-0');
    });

    it('shows southeast facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.SOUTHEAST} />);
      const indicator = screen.getByText('↘');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('bottom-0', 'right-0');
    });

    it('shows south facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.SOUTH} />);
      const indicator = screen.getByText('↓');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('bottom-0');
    });

    it('shows southwest facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.SOUTHWEST} />);
      const indicator = screen.getByText('↙');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('bottom-0', 'left-0');
    });

    it('shows west facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.WEST} />);
      const indicator = screen.getByText('←');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('left-0');
    });

    it('shows northwest facing indicator', () => {
      render(<Piece {...defaultProps} facing={Direction.NORTHWEST} />);
      const indicator = screen.getByText('↖');
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveClass('top-0', 'left-0');
    });
  });

  describe('damage indicators', () => {
    it('shows no damage indicator when damage is 0', () => {
      render(<Piece {...defaultProps} damage={0} />);
      const damageIndicators = screen.queryAllByText('💥');
      expect(damageIndicators).toHaveLength(0);
    });

    it('shows one damage indicator when damage is 1', () => {
      render(<Piece {...defaultProps} damage={1} />);
      const damageIndicators = screen.getAllByText('💥');
      expect(damageIndicators).toHaveLength(1);
    });

    it('shows two damage indicators when damage is 2', () => {
      render(<Piece {...defaultProps} damage={2} />);
      const damageIndicators = screen.getAllByText('💥');
      expect(damageIndicators).toHaveLength(2);
    });

    it('positions damage indicators correctly', () => {
      render(<Piece {...defaultProps} damage={2} />);
      const damageContainer = screen.getByText('💥').parentElement;
      expect(damageContainer).toHaveClass('absolute', 'bottom-0', 'right-0');
    });
  });

  describe('piece styling', () => {
    it('applies correct styling for white pieces', () => {
      render(<Piece {...defaultProps} owner={PlayerColor.WHITE} />);
      const piece = screen.getByText('♙');
      expect(piece).toHaveClass('text-gray-800');
    });

    it('applies correct styling for black pieces', () => {
      render(<Piece {...defaultProps} owner={PlayerColor.BLACK} />);
      const piece = screen.getByText('♟');
      expect(piece).toHaveClass('text-gray-900');
    });

    it('applies drop shadow to pieces', () => {
      render(<Piece {...defaultProps} />);
      const piece = screen.getByText('♙');
      expect(piece).toHaveClass('drop-shadow-md');
    });

    it('centers pieces in their container', () => {
      const { container } = render(<Piece {...defaultProps} />);
      const pieceContainer = container.firstChild;
      expect(pieceContainer).toHaveClass('flex', 'items-center', 'justify-center');
    });
  });

  describe('edge cases', () => {
    it('handles unknown piece types gracefully', () => {
      render(<Piece {...defaultProps} type={'UNKNOWN' as PieceType} />);
      // Should render empty or default symbol
      const { container } = render(<Piece {...defaultProps} type={'UNKNOWN' as PieceType} />);
      expect(container.textContent).toBeTruthy();
    });

    it('renders multiple visual elements correctly', () => {
      render(
        <Piece
          type={PieceType.GENERAL}
          owner={PlayerColor.WHITE}
          facing={Direction.NORTHEAST}
          damage={2}
        />
      );
      
      // Check all elements are present
      expect(screen.getByText('♕')).toBeInTheDocument(); // General symbol
      expect(screen.getByText('↗')).toBeInTheDocument(); // Northeast arrow
      expect(screen.getAllByText('💥')).toHaveLength(2); // 2 damage indicators
    });
  });
});