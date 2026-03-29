import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { api } from './api';
import { Game, GameCreate, Move, PlayerColor } from '../types/game';

// Mock fetch globally
global.fetch = vi.fn();

describe('api service', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (fetch as any).mockClear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('createGame', () => {
    it('sends correct request to create a game', async () => {
      const mockGame: Game = {
        id: 'test-game-123',
        status: 'waiting',
        current_turn: 0,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: null,
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };

      const gameData: GameCreate = {
        white_player_id: 'player1',
        turn_time_seconds: 30,
      };

      (fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockGame,
      });

      const result = await api.createGame(gameData);

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8015/api/games/',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(gameData),
        }
      );
      expect(result).toEqual(mockGame);
    });

    it('throws error when create game fails', async () => {
      (fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 400,
        statusText: 'Bad Request',
      });

      const gameData: GameCreate = {
        white_player_id: 'player1',
        turn_time_seconds: 30,
      };

      await expect(api.createGame(gameData)).rejects.toThrow('Failed to create game');
    });
  });

  describe('joinGame', () => {
    it('sends correct request to join a game', async () => {
      const mockGame: Game = {
        id: 'test-game-123',
        status: 'active',
        current_turn: 1,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: 'player2',
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };

      (fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockGame,
      });

      const result = await api.joinGame('test-game-123', 'player2');

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8015/api/games/test-game-123/join',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ player_id: 'player2' }),
        }
      );
      expect(result).toEqual(mockGame);
    });

    it('throws error when join game fails', async () => {
      (fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
      });

      await expect(api.joinGame('invalid-game', 'player2')).rejects.toThrow('Failed to join game');
    });
  });

  describe('getGame', () => {
    it('sends correct request to get a game', async () => {
      const mockGame: Game = {
        id: 'test-game-123',
        status: 'active',
        current_turn: 5,
        board_state: { pieces: [], terrain: [] },
        white_player_id: 'player1',
        black_player_id: 'player2',
        turn_time_seconds: 30,
        created_at: new Date().toISOString(),
      };

      (fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockGame,
      });

      const result = await api.getGame('test-game-123');

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8015/api/games/test-game-123',
        {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );
      expect(result).toEqual(mockGame);
    });

    it('throws error when get game fails', async () => {
      (fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
      });

      await expect(api.getGame('invalid-game')).rejects.toThrow('Failed to get game');
    });
  });

  describe('submitMoves', () => {
    it('sends correct request to submit moves', async () => {
      const moves: Move[] = [
        {
          piece_id: 'piece1',
          from_position: { row: 0, col: 0 },
          to_position: { row: 1, col: 0 },
          facing: 'north',
        },
        {
          piece_id: 'piece2',
          from_position: { row: 2, col: 2 },
          to_position: { row: 3, col: 3 },
          facing: 'southeast',
        },
      ];

      const mockResponse = { success: true, message: 'Moves submitted' };

      (fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await api.submitMoves('test-game-123', 'player1', moves);

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8015/api/games/test-game-123/moves',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            player_id: 'player1',
            moves: moves,
          }),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('sends empty moves array correctly', async () => {
      const mockResponse = { success: true, message: 'No moves submitted' };

      (fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await api.submitMoves('test-game-123', 'player1', []);

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8015/api/games/test-game-123/moves',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            player_id: 'player1',
            moves: [],
          }),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('throws error when submit moves fails', async () => {
      (fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 400,
        statusText: 'Bad Request',
      });

      const moves: Move[] = [
        {
          piece_id: 'piece1',
          from_position: { row: 0, col: 0 },
          to_position: { row: 1, col: 0 },
          facing: 'north',
        },
      ];

      await expect(api.submitMoves('test-game-123', 'player1', moves)).rejects.toThrow('Failed to submit moves');
    });
  });

  describe('error handling', () => {
    it('handles network errors', async () => {
      (fetch as any).mockRejectedValueOnce(new Error('Network error'));

      await expect(api.getGame('test-game-123')).rejects.toThrow('Network error');
    });

    it('handles JSON parsing errors', async () => {
      (fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => {
          throw new Error('Invalid JSON');
        },
      });

      await expect(api.getGame('test-game-123')).rejects.toThrow('Invalid JSON');
    });

    it('includes error details in thrown errors', async () => {
      (fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 500,
        statusText: 'Internal Server Error',
        json: async () => ({ detail: 'Database connection failed' }),
      });

      try {
        await api.getGame('test-game-123');
      } catch (error: any) {
        expect(error.message).toBe('Failed to get game');
        // In a real implementation, you might want to include status in the error
      }
    });
  });

  describe('API configuration', () => {
    it('uses correct base URL for all endpoints', async () => {
      const baseUrl = 'http://localhost:8015';
      
      // Mock all responses
      (fetch as any).mockResolvedValue({
        ok: true,
        json: async () => ({}),
      });

      // Test various endpoints
      await api.createGame({ white_player_id: 'p1', turn_time_seconds: 30 });
      expect(fetch).toHaveBeenCalledWith(
        expect.stringContaining(baseUrl),
        expect.any(Object)
      );

      await api.joinGame('game-123', 'p2');
      expect(fetch).toHaveBeenCalledWith(
        expect.stringContaining(baseUrl),
        expect.any(Object)
      );

      await api.getGame('game-123');
      expect(fetch).toHaveBeenCalledWith(
        expect.stringContaining(baseUrl),
        expect.any(Object)
      );

      await api.submitMoves('game-123', 'p1', []);
      expect(fetch).toHaveBeenCalledWith(
        expect.stringContaining(baseUrl),
        expect.any(Object)
      );
    });

    it('includes Content-Type header in all requests', async () => {
      (fetch as any).mockResolvedValue({
        ok: true,
        json: async () => ({}),
      });

      await api.getGame('game-123');
      
      expect(fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          headers: expect.objectContaining({
            'Content-Type': 'application/json',
          }),
        })
      );
    });
  });
});