import { describe, it, expect, beforeEach } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useGameStore } from './gameStore';
import { Game, PlayerColor, PieceType, Direction, GameStatus } from '../types/game';

describe('gameStore', () => {
  beforeEach(() => {
    // Reset store state before each test
    const { result } = renderHook(() => useGameStore());
    act(() => {
      result.current.setGame(null as any, PlayerColor.WHITE);
      result.current.clearMoves();
      result.current.selectPiece(null);
    });
  });

  describe('setGame', () => {
    it('sets the game and player color', () => {
      const { result } = renderHook(() => useGameStore());
      
      const mockGame: Game = {
        id: 'test-game',
        status: GameStatus.ACTIVE,
        current_turn: 1,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: 'player2',
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };
      
      act(() => {
        result.current.setGame(mockGame, PlayerColor.WHITE);
      });
      
      expect(result.current.game).toEqual(mockGame);
      expect(result.current.yourColor).toBe(PlayerColor.WHITE);
      expect(result.current.canSubmitMoves).toBe(true);
    });

    it('sets canSubmitMoves to false for inactive games', () => {
      const { result } = renderHook(() => useGameStore());
      
      const mockGame: Game = {
        id: 'test-game',
        status: GameStatus.COMPLETED,
        current_turn: 1,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: 'player2',
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };
      
      act(() => {
        result.current.setGame(mockGame, PlayerColor.WHITE);
      });
      
      expect(result.current.canSubmitMoves).toBe(false);
    });
  });

  describe('selectPiece', () => {
    it('selects a piece and calculates possible moves', () => {
      const { result } = renderHook(() => useGameStore());
      
      const mockGame: Game = {
        id: 'test-game',
        status: GameStatus.ACTIVE,
        current_turn: 1,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: 'player2',
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };
      
      act(() => {
        result.current.setGame(mockGame, PlayerColor.WHITE);
      });
      
      const piece = {
        id: 'test-piece',
        type: PieceType.INFANTRY,
        owner: PlayerColor.WHITE,
        position: { row: 5, col: 5 },
        facing: Direction.NORTH,
        is_alive: true,
        siege_charge_turns: 0,
        damage_taken: 0,
      };
      
      act(() => {
        result.current.selectPiece(piece);
      });
      
      expect(result.current.selectedPiece).toEqual(piece);
      expect(result.current.possibleMoves).toHaveLength(8); // Infantry can move to 8 adjacent squares
    });

    it('clears selection when null is passed', () => {
      const { result } = renderHook(() => useGameStore());
      
      act(() => {
        result.current.selectPiece(null);
      });
      
      expect(result.current.selectedPiece).toBeNull();
      expect(result.current.possibleMoves).toHaveLength(0);
    });
  });

  describe('planMove', () => {
    it('adds a move to planned moves', () => {
      const { result } = renderHook(() => useGameStore());
      
      const move = {
        piece_id: 'test-piece',
        from_position: { row: 5, col: 5 },
        to_position: { row: 6, col: 5 },
        facing: Direction.SOUTH,
      };
      
      act(() => {
        result.current.planMove(move);
      });
      
      expect(result.current.plannedMoves.get('test-piece')).toEqual(move);
      expect(result.current.selectedPiece).toBeNull();
      expect(result.current.possibleMoves).toHaveLength(0);
    });
  });

  describe('cancelMove', () => {
    it('removes a planned move', () => {
      const { result } = renderHook(() => useGameStore());
      
      const move = {
        piece_id: 'test-piece',
        from_position: { row: 5, col: 5 },
        to_position: { row: 6, col: 5 },
        facing: Direction.SOUTH,
      };
      
      act(() => {
        result.current.planMove(move);
        result.current.cancelMove('test-piece');
      });
      
      expect(result.current.plannedMoves.has('test-piece')).toBe(false);
    });
  });

  describe('clearMoves', () => {
    it('clears all planned moves', () => {
      const { result } = renderHook(() => useGameStore());
      
      const move1 = {
        piece_id: 'piece1',
        from_position: { row: 5, col: 5 },
        to_position: { row: 6, col: 5 },
        facing: Direction.SOUTH,
      };
      
      const move2 = {
        piece_id: 'piece2',
        from_position: { row: 3, col: 3 },
        to_position: { row: 4, col: 3 },
        facing: Direction.SOUTH,
      };
      
      act(() => {
        result.current.planMove(move1);
        result.current.planMove(move2);
        result.current.clearMoves();
      });
      
      expect(result.current.plannedMoves.size).toBe(0);
    });
  });

  describe('setTimeRemaining', () => {
    it('updates time remaining', () => {
      const { result } = renderHook(() => useGameStore());
      
      act(() => {
        result.current.setTimeRemaining(25);
      });
      
      expect(result.current.timeRemaining).toBe(25);
    });
  });

  describe('setHoveredSquare', () => {
    it('sets hovered square position', () => {
      const { result } = renderHook(() => useGameStore());
      
      const position = { row: 5, col: 5 };
      
      act(() => {
        result.current.setHoveredSquare(position);
      });
      
      expect(result.current.hoveredSquare).toEqual(position);
    });

    it('clears hovered square when null', () => {
      const { result } = renderHook(() => useGameStore());
      
      act(() => {
        result.current.setHoveredSquare({ row: 5, col: 5 });
        result.current.setHoveredSquare(null);
      });
      
      expect(result.current.hoveredSquare).toBeNull();
    });
  });

  describe('calculatePossibleMoves', () => {
    it('calculates correct moves for different piece types', () => {
      const { result } = renderHook(() => useGameStore());
      
      const mockGame: Game = {
        id: 'test-game',
        status: GameStatus.ACTIVE,
        current_turn: 1,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: 'player2',
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };
      
      act(() => {
        result.current.setGame(mockGame, PlayerColor.WHITE);
      });
      
      // Test Heavy Cavalry (orthogonal only)
      const heavyCavalry = {
        id: 'heavy-cav',
        type: PieceType.HEAVY_CAVALRY,
        owner: PlayerColor.WHITE,
        position: { row: 5, col: 5 },
        facing: Direction.NORTH,
        is_alive: true,
        siege_charge_turns: 0,
        damage_taken: 0,
      };
      
      act(() => {
        result.current.selectPiece(heavyCavalry);
      });
      
      const cavalryMoves = result.current.possibleMoves;
      expect(cavalryMoves).toContainEqual({ row: 7, col: 5 }); // South
      expect(cavalryMoves).toContainEqual({ row: 3, col: 5 }); // North
      expect(cavalryMoves).not.toContainEqual({ row: 6, col: 6 }); // No diagonal
      
      // Test Archer (diagonal only)
      const archer = {
        id: 'archer',
        type: PieceType.ARCHER,
        owner: PlayerColor.WHITE,
        position: { row: 5, col: 5 },
        facing: Direction.NORTH,
        is_alive: true,
        siege_charge_turns: 0,
        damage_taken: 0,
      };
      
      act(() => {
        result.current.selectPiece(archer);
      });
      
      const archerMoves = result.current.possibleMoves;
      expect(archerMoves).toContainEqual({ row: 7, col: 7 }); // Diagonal
      expect(archerMoves).not.toContainEqual({ row: 7, col: 5 }); // No orthogonal
      
      // Test Siege Engine (cannot move)
      const siegeEngine = {
        id: 'siege',
        type: PieceType.SIEGE_ENGINE,
        owner: PlayerColor.WHITE,
        position: { row: 5, col: 5 },
        facing: Direction.NORTH,
        is_alive: true,
        siege_charge_turns: 0,
        damage_taken: 0,
      };
      
      act(() => {
        result.current.selectPiece(siegeEngine);
      });
      
      expect(result.current.possibleMoves).toHaveLength(0);
    });
  });
});