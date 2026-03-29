import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import GameBoard from './GameBoard';
import { useGameStore } from '../../stores/gameStore';
import { PieceType, PlayerColor, Direction, GameStatus, Position } from '../../types/game';

// Mock the game store
vi.mock('../../stores/gameStore');

describe('GameBoard', () => {
  const mockGame = {
    id: 'test-game',
    status: GameStatus.ACTIVE,
    current_turn: 1,
    board_state: {
      pieces: [
        {
          id: 'king-white',
          type: PieceType.KING,
          owner: PlayerColor.WHITE,
          position: { row: 0, col: 4 },
          facing: Direction.NORTH,
          is_alive: true,
          siege_charge_turns: 0,
          damage_taken: 0,
        },
        {
          id: 'king-black',
          type: PieceType.KING,
          owner: PlayerColor.BLACK,
          position: { row: 9, col: 4 },
          facing: Direction.SOUTH,
          is_alive: true,
          siege_charge_turns: 0,
          damage_taken: 0,
        },
      ],
      terrain: [],
    },
    white_player_id: 'player1',
    black_player_id: 'player2',
    turn_time_seconds: 30,
  };

  const mockGameStore = {
    game: mockGame,
    yourColor: PlayerColor.WHITE,
    selectedPiece: null,
    plannedMoves: new Map(),
    possibleMoves: [],
    selectPiece: vi.fn(),
    planMove: vi.fn(),
    setHoveredSquare: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
    (useGameStore as any).mockReturnValue(mockGameStore);
  });

  it('renders the game board with correct dimensions', () => {
    render(<GameBoard />);
    
    const squares = screen.getAllByRole('button', { hidden: true });
    expect(squares).toHaveLength(100); // 10x10 board
  });

  it('displays loading state when game is not loaded', () => {
    (useGameStore as any).mockReturnValue({ ...mockGameStore, game: null });
    
    render(<GameBoard />);
    
    expect(screen.getByText('Loading game...')).toBeInTheDocument();
  });

  it('renders pieces on the board', () => {
    render(<GameBoard />);
    
    // Check for piece symbols (using test IDs would be better in production)
    const pieces = screen.getAllByText(/[♔♚]/);
    expect(pieces).toHaveLength(2); // Two kings
  });

  it('handles piece selection', () => {
    render(<GameBoard />);
    
    // Click on white king position
    const squares = screen.getAllByRole('button', { hidden: true });
    const whiteKingSquare = squares[4]; // Position (0, 4) in grid
    
    fireEvent.click(whiteKingSquare);
    
    expect(mockGameStore.selectPiece).toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'king-white',
        owner: PlayerColor.WHITE,
      })
    );
  });

  it('shows possible moves when piece is selected', () => {
    const selectedPiece = mockGame.board_state.pieces[0];
    const possibleMoves = [
      { row: 1, col: 4 },
      { row: 0, col: 3 },
      { row: 0, col: 5 },
    ];
    
    (useGameStore as any).mockReturnValue({
      ...mockGameStore,
      selectedPiece,
      possibleMoves,
    });
    
    render(<GameBoard />);
    
    // Check for move indicators
    const moveIndicators = screen.getAllByTestId(/move-indicator/);
    expect(moveIndicators).toHaveLength(possibleMoves.length);
  });

  it('handles move planning', () => {
    const selectedPiece = mockGame.board_state.pieces[0];
    const targetPosition = { row: 1, col: 4 };
    
    (useGameStore as any).mockReturnValue({
      ...mockGameStore,
      selectedPiece,
      possibleMoves: [targetPosition],
    });
    
    render(<GameBoard />);
    
    // Click on valid move square
    const squares = screen.getAllByRole('button', { hidden: true });
    const targetSquare = squares[14]; // Position (1, 4) in grid
    
    fireEvent.click(targetSquare);
    
    expect(mockGameStore.planMove).toHaveBeenCalledWith(
      expect.objectContaining({
        piece_id: 'king-white',
        from_position: { row: 0, col: 4 },
        to_position: targetPosition,
      })
    );
  });

  it('prevents selecting opponent pieces', () => {
    render(<GameBoard />);
    
    // Click on black king position
    const squares = screen.getAllByRole('button', { hidden: true });
    const blackKingSquare = squares[94]; // Position (9, 4) in grid
    
    fireEvent.click(blackKingSquare);
    
    expect(mockGameStore.selectPiece).not.toHaveBeenCalled();
  });

  it('handles square hover events', () => {
    render(<GameBoard />);
    
    const squares = screen.getAllByRole('button', { hidden: true });
    const testSquare = squares[0];
    
    fireEvent.mouseEnter(testSquare);
    expect(mockGameStore.setHoveredSquare).toHaveBeenCalledWith({ row: 0, col: 0 });
    
    fireEvent.mouseLeave(testSquare);
    expect(mockGameStore.setHoveredSquare).toHaveBeenCalledWith(null);
  });

  it('displays terrain on squares', () => {
    const gameWithTerrain = {
      ...mockGame,
      board_state: {
        ...mockGame.board_state,
        terrain: [
          { position: { row: 5, col: 5 }, type: 'forest' },
          { position: { row: 6, col: 6 }, type: 'hill' },
        ],
      },
    };
    
    (useGameStore as any).mockReturnValue({
      ...mockGameStore,
      game: gameWithTerrain,
    });
    
    render(<GameBoard />);
    
    // Check for terrain indicators
    expect(screen.getByText('🌲')).toBeInTheDocument();
    expect(screen.getByText('⛰️')).toBeInTheDocument();
  });

  it('shows board coordinate labels', () => {
    render(<GameBoard />);
    
    // Check for row numbers
    for (let i = 1; i <= 10; i++) {
      expect(screen.getByText(i.toString())).toBeInTheDocument();
    }
    
    // Check for column letters
    for (let i = 0; i < 10; i++) {
      const letter = String.fromCharCode(65 + i);
      expect(screen.getByText(letter)).toBeInTheDocument();
    }
  });

  it('disables interactions when game is not active', () => {
    const inactiveGame = { ...mockGame, status: GameStatus.COMPLETED };
    
    (useGameStore as any).mockReturnValue({
      ...mockGameStore,
      game: inactiveGame,
    });
    
    render(<GameBoard />);
    
    const squares = screen.getAllByRole('button', { hidden: true });
    fireEvent.click(squares[4]); // Try to click white king
    
    expect(mockGameStore.selectPiece).not.toHaveBeenCalled();
  });
});