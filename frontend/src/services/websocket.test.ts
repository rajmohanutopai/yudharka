import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { io, Socket } from 'socket.io-client';
import { connectSocket, disconnectSocket, getSocket } from './websocket';
import { useGameStore } from '../stores/gameStore';

// Mock socket.io-client
vi.mock('socket.io-client');
vi.mock('../stores/gameStore');

describe('websocket service', () => {
  let mockSocket: any;
  let mockGameStore: any;

  beforeEach(() => {
    vi.clearAllMocks();
    
    // Create mock socket
    mockSocket = {
      on: vi.fn(),
      off: vi.fn(),
      emit: vi.fn(),
      connect: vi.fn(),
      disconnect: vi.fn(),
      connected: false,
      id: 'test-socket-id',
    };

    // Mock game store
    mockGameStore = {
      setGame: vi.fn(),
      setTimeRemaining: vi.fn(),
      getState: vi.fn(() => mockGameStore),
    };

    (io as any).mockReturnValue(mockSocket);
    (useGameStore as any).getState = vi.fn(() => mockGameStore);
  });

  afterEach(() => {
    // Clean up any existing socket
    disconnectSocket();
  });

  describe('connectSocket', () => {
    it('creates a new socket connection with correct parameters', () => {
      const gameId = 'test-game-123';
      const playerId = 'player-456';
      
      connectSocket(gameId, playerId);
      
      expect(io).toHaveBeenCalledWith('http://localhost:8015', {
        query: {
          game_id: gameId,
          player_id: playerId,
        },
        transports: ['websocket'],
      });
    });

    it('registers event listeners', () => {
      connectSocket('game-123', 'player-456');
      
      expect(mockSocket.on).toHaveBeenCalledWith('connect', expect.any(Function));
      expect(mockSocket.on).toHaveBeenCalledWith('disconnect', expect.any(Function));
      expect(mockSocket.on).toHaveBeenCalledWith('error', expect.any(Function));
      expect(mockSocket.on).toHaveBeenCalledWith('game_update', expect.any(Function));
      expect(mockSocket.on).toHaveBeenCalledWith('turn_result', expect.any(Function));
      expect(mockSocket.on).toHaveBeenCalledWith('time_update', expect.any(Function));
      expect(mockSocket.on).toHaveBeenCalledWith('game_ended', expect.any(Function));
    });

    it('logs connection on connect event', () => {
      const consoleSpy = vi.spyOn(console, 'log').mockImplementation(() => {});
      
      connectSocket('game-123', 'player-456');
      
      // Trigger connect event
      const connectHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'connect'
      )?.[1];
      connectHandler();
      
      expect(consoleSpy).toHaveBeenCalledWith('Connected to game websocket');
      consoleSpy.mockRestore();
    });

    it('logs disconnection on disconnect event', () => {
      const consoleSpy = vi.spyOn(console, 'log').mockImplementation(() => {});
      
      connectSocket('game-123', 'player-456');
      
      // Trigger disconnect event
      const disconnectHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'disconnect'
      )?.[1];
      disconnectHandler();
      
      expect(consoleSpy).toHaveBeenCalledWith('Disconnected from game websocket');
      consoleSpy.mockRestore();
    });

    it('logs errors on error event', () => {
      const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
      const testError = new Error('Test error');
      
      connectSocket('game-123', 'player-456');
      
      // Trigger error event
      const errorHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'error'
      )?.[1];
      errorHandler(testError);
      
      expect(consoleSpy).toHaveBeenCalledWith('WebSocket error:', testError);
      consoleSpy.mockRestore();
    });

    it('updates game state on game_update event', () => {
      const gameData = {
        id: 'game-123',
        status: 'active',
        board_state: { pieces: [], terrain: [] },
      };
      const playerColor = 'white';
      
      connectSocket('game-123', 'player-456');
      
      // Trigger game_update event
      const gameUpdateHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'game_update'
      )?.[1];
      gameUpdateHandler({ game: gameData, your_color: playerColor });
      
      expect(mockGameStore.setGame).toHaveBeenCalledWith(gameData, playerColor);
    });

    it('logs turn results on turn_result event', () => {
      const consoleSpy = vi.spyOn(console, 'log').mockImplementation(() => {});
      const turnResult = {
        turn: 5,
        moves: [],
        combats: [],
      };
      
      connectSocket('game-123', 'player-456');
      
      // Trigger turn_result event
      const turnResultHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'turn_result'
      )?.[1];
      turnResultHandler(turnResult);
      
      expect(consoleSpy).toHaveBeenCalledWith('Turn result:', turnResult);
      consoleSpy.mockRestore();
    });

    it('updates time remaining on time_update event', () => {
      const timeData = { time_remaining: 25 };
      
      connectSocket('game-123', 'player-456');
      
      // Trigger time_update event
      const timeUpdateHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'time_update'
      )?.[1];
      timeUpdateHandler(timeData);
      
      expect(mockGameStore.setTimeRemaining).toHaveBeenCalledWith(25);
    });

    it('logs game end on game_ended event', () => {
      const consoleSpy = vi.spyOn(console, 'log').mockImplementation(() => {});
      const endData = {
        winner: 'white',
        reason: 'checkmate',
      };
      
      connectSocket('game-123', 'player-456');
      
      // Trigger game_ended event
      const gameEndedHandler = mockSocket.on.mock.calls.find(
        call => call[0] === 'game_ended'
      )?.[1];
      gameEndedHandler(endData);
      
      expect(consoleSpy).toHaveBeenCalledWith('Game ended:', endData);
      consoleSpy.mockRestore();
    });

    it('disconnects existing socket before creating new one', () => {
      // Create first connection
      connectSocket('game-123', 'player-456');
      const firstSocket = getSocket();
      
      // Create second connection
      connectSocket('game-456', 'player-789');
      
      expect(firstSocket?.disconnect).toHaveBeenCalled();
      expect(io).toHaveBeenCalledTimes(2);
    });
  });

  describe('disconnectSocket', () => {
    it('disconnects the socket if connected', () => {
      connectSocket('game-123', 'player-456');
      const socket = getSocket();
      
      disconnectSocket();
      
      expect(socket?.disconnect).toHaveBeenCalled();
    });

    it('removes all event listeners', () => {
      connectSocket('game-123', 'player-456');
      const socket = getSocket();
      
      disconnectSocket();
      
      expect(socket?.off).toHaveBeenCalledWith('connect');
      expect(socket?.off).toHaveBeenCalledWith('disconnect');
      expect(socket?.off).toHaveBeenCalledWith('error');
      expect(socket?.off).toHaveBeenCalledWith('game_update');
      expect(socket?.off).toHaveBeenCalledWith('turn_result');
      expect(socket?.off).toHaveBeenCalledWith('time_update');
      expect(socket?.off).toHaveBeenCalledWith('game_ended');
    });

    it('does nothing if no socket exists', () => {
      // Don't create a socket
      expect(() => disconnectSocket()).not.toThrow();
    });

    it('clears the socket reference', () => {
      connectSocket('game-123', 'player-456');
      disconnectSocket();
      
      expect(getSocket()).toBeNull();
    });
  });

  describe('getSocket', () => {
    it('returns null when no socket is connected', () => {
      expect(getSocket()).toBeNull();
    });

    it('returns the connected socket', () => {
      connectSocket('game-123', 'player-456');
      const socket = getSocket();
      
      expect(socket).toBe(mockSocket);
      expect(socket?.id).toBe('test-socket-id');
    });
  });

  describe('socket emission methods', () => {
    beforeEach(() => {
      connectSocket('game-123', 'player-456');
    });

    it('emits messages through the socket', () => {
      const socket = getSocket();
      const testData = { move: 'test-move' };
      
      socket?.emit('submit_move', testData);
      
      expect(mockSocket.emit).toHaveBeenCalledWith('submit_move', testData);
    });

    it('can emit multiple different events', () => {
      const socket = getSocket();
      
      socket?.emit('join_game', { game_id: 'game-123' });
      socket?.emit('submit_move', { piece_id: 'piece-1' });
      socket?.emit('request_time', {});
      
      expect(mockSocket.emit).toHaveBeenCalledTimes(3);
      expect(mockSocket.emit).toHaveBeenCalledWith('join_game', { game_id: 'game-123' });
      expect(mockSocket.emit).toHaveBeenCalledWith('submit_move', { piece_id: 'piece-1' });
      expect(mockSocket.emit).toHaveBeenCalledWith('request_time', {});
    });
  });
});