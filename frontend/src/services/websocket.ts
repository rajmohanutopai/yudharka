import { io, Socket } from 'socket.io-client';
import { Game, Move, TurnResult } from '../types/game';
import { firebaseAuthService } from './firebase-auth';

// Type for message handler callbacks
type MessageHandler = (data: any) => void;

/**
 * WebSocket Service for Real-time Game Communication
 * 
 * INTEGRATION ARCHITECTURE:
 * - Manages Socket.io connection to backend WebSocket server
 * - Handles reconnection logic and connection state
 * - Provides event-based communication pattern
 * - Integrates with React components via event handlers
 * 
 * CRITICAL INTEGRATION POINTS:
 * 1. Connection establishment and authentication
 * 2. Message serialization/deserialization 
 * 3. Event handler registration and cleanup
 * 4. Reconnection and error recovery
 * 5. State synchronization with game store
 * 
 * ERROR SCENARIOS:
 * - Network disconnections
 * - Authentication failures
 * - Message parsing errors
 * - Server unavailability
 * - Concurrent connection attempts
 */

class WebSocketService {
  private socket: Socket | null = null;
  private messageHandlers: Map<string, Set<MessageHandler>> = new Map();
  private connectionAttempts: number = 0;
  private isIntentionalDisconnect: boolean = false;
  private lastConnectionTime: number = 0;
  private pendingMoveTimeouts: Map<string, NodeJS.Timeout> = new Map();
  
  /**
   * Connect to WebSocket server
   * 
   * INTEGRATION FLOW:
   * 1. Build connection URL with game ID
   * 2. Include auth token in query params
   * 3. Configure reconnection settings
   * 4. Set up event listeners
   * 
   * ERROR HANDLING:
   * - Invalid game ID: Server will close connection with 4004
   * - Invalid token: Server will close connection with 4003
   * - Network issues: Auto-reconnect with exponential backoff
   * 
   * @param gameId - Unique game identifier
   * @param token - Authentication token (Firebase ID token) - optional, will fetch if not provided
   */
  async connect(gameId: string, token?: string) {
    console.log(`[WS INTEGRATION] Connecting to game ${gameId}`);
    
    // INTEGRATION CHECK: Prevent duplicate connections
    if (this.socket?.connected) {
      console.warn('[WS INTEGRATION] Already connected, disconnecting first');
      this.disconnect();
    }
    
    // Get auth token if not provided
    if (!token) {
      token = await firebaseAuthService.getIdToken();
      if (!token) {
        console.error('[WS INTEGRATION ERROR] No authentication token available');
        this.emit('connection:error', {
          errorType: 'AUTH_ERROR',
          errorMessage: 'User not authenticated',
          timestamp: new Date().toISOString()
        });
        return;
      }
    }

    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8015';

    // INTEGRATION POINT: Socket.io connection configuration
    // These settings affect reliability and performance
    this.socket = io(`${wsUrl}/ws/games/${gameId}`, {
      query: {
        token,
        client_version: '1.0.0',
        client_time: new Date().toISOString()
      },
      transports: ['websocket'], // Force WebSocket only (no polling)
      reconnection: true,
      reconnectionAttempts: 5,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      timeout: 3000, // INTEGRATION: 3 second connection timeout
      autoConnect: true
    });
    
    this.isIntentionalDisconnect = false;
    this.lastConnectionTime = Date.now();
    
    // CRITICAL: Set up all event listeners before connection
    this.setupEventListeners();
    
    console.log('[WS INTEGRATION] Connection initiated');
  }
  
  /**
   * Disconnect from WebSocket server
   * 
   * INTEGRATION NOTES:
   * - Mark as intentional to prevent auto-reconnect
   * - Clean up all event listeners
   * - Clear message handlers to prevent memory leaks
   */
  disconnect() {
    console.log('[WS INTEGRATION] Disconnecting WebSocket');
    
    if (this.socket) {
      this.isIntentionalDisconnect = true;
      
      // Remove all listeners to prevent memory leaks
      this.socket.removeAllListeners();
      
      // Close the connection
      this.socket.disconnect();
      this.socket = null;
      
      // Clear all message handlers
      this.messageHandlers.clear();
      
      // INTEGRATION: Clear any pending timeouts
      this.pendingMoveTimeouts.forEach(timeout => clearTimeout(timeout));
      this.pendingMoveTimeouts.clear();
      
      console.log('[WS INTEGRATION] Disconnected and cleaned up');
    }
  }
  
  /**
   * Set up WebSocket event listeners
   * 
   * INTEGRATION ARCHITECTURE:
   * - Socket.io events are translated to application events
   * - Each event type has specific error handling
   * - Events are emitted to registered handlers
   * 
   * EVENT CATEGORIES:
   * 1. Connection lifecycle events
   * 2. Game state events
   * 3. Player action events
   * 4. Error events
   */
  private setupEventListeners() {
    if (!this.socket) {
      console.error('[WS INTEGRATION ERROR] Cannot set up listeners - no socket');
      return;
    }
    
    // INTEGRATION POINT: Connection lifecycle events
    this.socket.on('connect', () => {
      this.connectionAttempts = 0;
      const connectionTime = Date.now() - this.lastConnectionTime;
      
      console.log(`[WS INTEGRATION] Connected successfully (took ${connectionTime}ms)`);
      console.log(`[WS INTEGRATION] Socket ID: ${this.socket?.id}`);
      
      // Emit connection established event
      this.emit('connection:established', {
        socketId: this.socket?.id,
        connectionTime
      });
      
      // Request latest game state after connection
      this.socket?.emit('request_state', {});
    });
    
    this.socket.on('disconnect', (reason) => {
      console.warn(`[WS INTEGRATION] Disconnected: ${reason}`);
      
      // INTEGRATION CHECK: Determine if reconnection should be attempted
      const shouldReconnect = !this.isIntentionalDisconnect && 
                             reason !== 'io server disconnect';
      
      this.emit('connection:lost', { 
        reason,
        willReconnect: shouldReconnect,
        wasIntentional: this.isIntentionalDisconnect
      });
      
      // Log specific disconnect reasons for debugging
      switch (reason) {
        case 'io server disconnect':
          console.error('[WS INTEGRATION] Server forced disconnect');
          break;
        case 'io client disconnect':
          console.log('[WS INTEGRATION] Client initiated disconnect');
          break;
        case 'ping timeout':
          console.error('[WS INTEGRATION] Connection timed out');
          break;
        case 'transport close':
          console.error('[WS INTEGRATION] Transport layer closed');
          break;
        case 'transport error':
          console.error('[WS INTEGRATION] Transport error occurred');
          break;
      }
    });
    
    this.socket.on('error', (error: any) => {
      console.error('[WS INTEGRATION ERROR]', error);
      
      // Parse error types for better handling
      let errorType = 'UNKNOWN_ERROR';
      let errorMessage = 'An unknown error occurred';
      
      if (error.type) {
        errorType = error.type;
        errorMessage = error.message || errorMessage;
      } else if (typeof error === 'string') {
        errorMessage = error;
      }
      
      this.emit('connection:error', { 
        error,
        errorType,
        errorMessage,
        timestamp: new Date().toISOString()
      });
    });
    
    // INTEGRATION POINT: Reconnection events
    this.socket.on('reconnect_attempt', (attemptNumber) => {
      this.connectionAttempts = attemptNumber;
      console.log(`[WS INTEGRATION] Reconnection attempt ${attemptNumber}`);
      
      this.emit('connection:reconnecting', {
        attempt: attemptNumber,
        maxAttempts: 5
      });
    });
    
    this.socket.on('reconnect_failed', () => {
      console.error('[WS INTEGRATION] Reconnection failed after all attempts');
      
      this.emit('connection:failed', {
        attempts: this.connectionAttempts,
        message: 'Could not reconnect to server'
      });
    });
    
    // INTEGRATION POINT: Game state events
    // These are critical for keeping UI in sync with server
    this.socket.on('game:state', (data) => {
      console.log('[WS INTEGRATION] Received game state update');
      
      try {
        // Validate game state structure
        if (!data.game || !data.your_color) {
          throw new Error('Invalid game state data');
        }
        
        this.emit('game:state', data);
      } catch (error) {
        console.error('[WS INTEGRATION ERROR] Invalid game state:', error);
        this.emit('error:invalid_data', {
          event: 'game:state',
          error: error.message
        });
      }
    });
    
    this.socket.on('turn:start', (data) => {
      console.log(`[WS INTEGRATION] Turn ${data.turn_number} started`);
      
      // INTEGRATION NOTE: Turn start includes timing info
      this.emit('turn:start', {
        ...data,
        localStartTime: Date.now() // For client-side timer sync
      });
    });
    
    this.socket.on('turn:resolution', (data) => {
      console.log(`[WS INTEGRATION] Turn ${data.turn_number} resolved`);
      
      // INTEGRATION NOTE: Resolution includes all moves and combat results
      try {
        // Validate resolution data
        if (!data.moves || !data.results) {
          throw new Error('Invalid turn resolution data');
        }
        
        this.emit('turn:resolution', data);
      } catch (error) {
        console.error('[WS INTEGRATION ERROR] Invalid turn resolution:', error);
      }
    });
    
    this.socket.on('game:end', (data) => {
      console.log(`[WS INTEGRATION] Game ended - Winner: ${data.winner}`);
      
      // INTEGRATION NOTE: Game end stops all timers and disables controls
      this.emit('game:end', data);
      
      // Consider disconnecting after game ends
      setTimeout(() => {
        if (this.socket?.connected) {
          console.log('[WS INTEGRATION] Auto-disconnecting after game end');
          this.disconnect();
        }
      }, 5000);
    });
    
    this.socket.on('player:connected', (data) => {
      console.log(`[WS INTEGRATION] Player connected: ${data.player_id}`);
      this.emit('player:connected', data);
    });
    
    this.socket.on('player:disconnected', (data) => {
      console.log(`[WS INTEGRATION] Player disconnected: ${data.player_id}`);
      
      // INTEGRATION NOTE: Show reconnection timer for disconnected player
      this.emit('player:disconnected', {
        ...data,
        reconnectTimeout: 60000 // 60 seconds to reconnect
      });
    });
    
    this.socket.on('chat:message', (data) => {
      console.log(`[WS INTEGRATION] Chat from ${data.sender}`);
      
      // INTEGRATION NOTE: Validate chat messages
      if (data.message && data.message.length <= 500) {
        this.emit('chat:message', data);
      } else {
        console.warn('[WS INTEGRATION] Invalid chat message received');
      }
    });
    
    // INTEGRATION POINT: Move response events
    // Critical for move validation feedback
    this.socket.on('move:accepted', (data) => {
      console.log(`[WS INTEGRATION] Moves accepted: ${data.moves_count} moves`);
      
      // INTEGRATION: Clear timeout for this request
      if (data.request_id && this.pendingMoveTimeouts.has(data.request_id)) {
        clearTimeout(this.pendingMoveTimeouts.get(data.request_id)!);
        this.pendingMoveTimeouts.delete(data.request_id);
      }
      
      this.emit('move:accepted', {
        ...data,
        timestamp: Date.now()
      });
    });
    
    this.socket.on('move:rejected', (data) => {
      console.error(`[WS INTEGRATION] Moves rejected: ${data.reason}`);
      
      // INTEGRATION: Clear timeout for this request
      if (data.request_id && this.pendingMoveTimeouts.has(data.request_id)) {
        clearTimeout(this.pendingMoveTimeouts.get(data.request_id)!);
        this.pendingMoveTimeouts.delete(data.request_id);
      }
      
      // INTEGRATION NOTE: Rejection should trigger UI rollback
      this.emit('move:rejected', {
        ...data,
        needsRollback: true
      });
    });
    
    // INTEGRATION POINT: Time synchronization events
    this.socket.on('time:update', (data) => {
      // Critical for turn timer accuracy
      this.emit('time:update', {
        ...data,
        latency: Date.now() - this.lastPingTime
      });
    });
    
    // INTEGRATION POINT: Error events from server
    this.socket.on('error:message', (data) => {
      console.error(`[WS INTEGRATION] Server error: ${data.code} - ${data.message}`);
      
      // Handle specific error codes
      switch (data.code) {
        case 'GAME_NOT_FOUND':
          // Redirect to lobby
          this.emit('error:game_not_found', data);
          break;
        case 'UNAUTHORIZED_USER':
          // Re-authenticate
          this.emit('error:unauthorized', data);
          break;
        case 'INVALID_MOVE':
          // Show move error
          this.emit('error:invalid_move', data);
          break;
        default:
          this.emit('error:server', data);
      }
    });
  }
  
  private lastPingTime: number = 0;
  
  /**
   * Subscribe to WebSocket events
   * 
   * INTEGRATION PATTERN:
   * - Components register handlers for specific events
   * - Multiple handlers can listen to same event
   * - Handlers must be removed to prevent memory leaks
   * 
   * @param event - Event name to listen for
   * @param handler - Callback function for event
   */
  on(event: string, handler: MessageHandler) {
    if (!this.messageHandlers.has(event)) {
      this.messageHandlers.set(event, new Set());
    }
    
    this.messageHandlers.get(event)!.add(handler);
    
    console.log(`[WS INTEGRATION] Handler registered for event: ${event}`);
  }
  
  /**
   * Unsubscribe from WebSocket events
   * 
   * CRITICAL: Must be called in component cleanup
   * to prevent memory leaks and stale handlers
   * 
   * @param event - Event name to stop listening
   * @param handler - Handler function to remove
   */
  off(event: string, handler: MessageHandler) {
    const handlers = this.messageHandlers.get(event);
    if (handlers) {
      handlers.delete(handler);
      
      // Clean up empty handler sets
      if (handlers.size === 0) {
        this.messageHandlers.delete(event);
      }
      
      console.log(`[WS INTEGRATION] Handler removed for event: ${event}`);
    }
  }
  
  /**
   * Emit event to all registered handlers
   * 
   * INTEGRATION NOTES:
   * - Handlers are called synchronously
   * - Errors in handlers are caught to prevent cascading failures
   * - Events are logged for debugging
   * 
   * @param event - Event name to emit
   * @param data - Event data to pass to handlers
   */
  private emit(event: string, data: any) {
    const handlers = this.messageHandlers.get(event);
    
    if (handlers && handlers.size > 0) {
      console.log(`[WS INTEGRATION] Emitting ${event} to ${handlers.size} handlers`);
      
      handlers.forEach(handler => {
        try {
          handler(data);
        } catch (error) {
          // CRITICAL: Prevent one handler error from affecting others
          console.error(`[WS INTEGRATION ERROR] Handler error for ${event}:`, error);
        }
      });
    } else {
      // Log unhandled events for debugging
      if (!event.startsWith('time:')) { // Don't log frequent time updates
        console.debug(`[WS INTEGRATION] No handlers for event: ${event}`);
      }
    }
  }
  
  /**
   * Submit moves for current turn
   * 
   * INTEGRATION FLOW:
   * 1. Validate socket connection
   * 2. Add request ID for tracking
   * 3. Send moves to server
   * 4. Server validates and responds with accepted/rejected
   * 
   * ERROR CASES:
   * - No connection: Moves queued or rejected
   * - Invalid moves: Server returns specific errors
   * - Timeout: Client should retry or show error
   * 
   * @param moves - Array of moves to submit
   */
  submitMoves(moves: Move[]) {
    if (!this.socket?.connected) {
      console.error('[WS INTEGRATION ERROR] Cannot submit moves - not connected');
      this.emit('error:not_connected', {
        action: 'submitMoves',
        message: 'Not connected to server'
      });
      return;
    }
    
    const requestId = `move-${Date.now()}`;
    
    console.log(`[WS INTEGRATION] Submitting ${moves.length} moves (ID: ${requestId})`);
    
    // INTEGRATION POINT: Send moves with metadata
    this.socket.emit('move:submit', { 
      moves,
      request_id: requestId,
      client_time: Date.now()
    });
    
    // INTEGRATION: Set timeout for move response (3 seconds)
    const moveTimeout = setTimeout(() => {
      // If no response received, emit timeout
      console.error(`[WS TIMEOUT] Move response timeout for ${requestId}`);
      this.emit('move:timeout', { 
        requestId,
        message: 'Server did not respond to move submission within 3 seconds'
      });
    }, 3000);
    
    // Store timeout ID to clear it when response arrives
    this.pendingMoveTimeouts.set(requestId, moveTimeout);
  }
  
  /**
   * Undo a specific move
   * 
   * INTEGRATION NOTES:
   * - Only allowed before opponent submits
   * - Server validates timing
   * - UI should update optimistically
   * 
   * @param pieceId - ID of piece whose move to undo
   */
  undoMove(pieceId: string) {
    if (!this.socket?.connected) {
      console.error('[WS INTEGRATION ERROR] Cannot undo move - not connected');
      return;
    }
    
    console.log(`[WS INTEGRATION] Undoing move for piece: ${pieceId}`);
    
    this.socket.emit('move:undo', { 
      piece_id: pieceId,
      request_id: `undo-${Date.now()}`
    });
  }
  
  /**
   * Confirm turn resolution received
   * 
   * INTEGRATION NOTES:
   * - Acknowledges turn results
   * - Triggers next turn start
   * - Important for synchronization
   */
  confirmTurn() {
    if (!this.socket?.connected) return;
    
    console.log('[WS INTEGRATION] Confirming turn');
    
    this.socket.emit('turn:confirm', {
      client_time: Date.now()
    });
  }
  
  /**
   * Send chat message
   * 
   * INTEGRATION NOTES:
   * - Messages are ephemeral (not persisted)
   * - 500 character limit enforced
   * - Broadcast to all players in game
   * 
   * @param message - Chat message to send
   */
  sendChat(message: string) {
    if (!this.socket?.connected) {
      console.error('[WS INTEGRATION ERROR] Cannot send chat - not connected');
      return;
    }
    
    // CLIENT VALIDATION: Enforce message limits
    if (!message || message.length > 500) {
      console.error('[WS INTEGRATION ERROR] Invalid chat message length');
      this.emit('error:invalid_chat', {
        message: 'Chat message must be 1-500 characters'
      });
      return;
    }
    
    console.log('[WS INTEGRATION] Sending chat message');
    
    this.socket.emit('chat:send', { message });
  }
  
  /**
   * Resign from current game
   * 
   * CRITICAL INTEGRATION:
   * - Immediately ends game
   * - Cannot be undone
   * - Updates game state and notifies opponent
   */
  resign() {
    if (!this.socket?.connected) {
      console.error('[WS INTEGRATION ERROR] Cannot resign - not connected');
      return;
    }
    
    console.log('[WS INTEGRATION] Sending resignation');
    
    this.socket.emit('game:resign', {
      confirm: true, // Prevent accidental resignations
      timestamp: Date.now()
    });
  }
  
  /**
   * Request current game state
   * 
   * INTEGRATION USE CASES:
   * - After reconnection
   * - On page refresh  
   * - When state seems out of sync
   */
  requestState() {
    if (!this.socket?.connected) {
      console.error('[WS INTEGRATION ERROR] Cannot request state - not connected');
      return;
    }
    
    console.log('[WS INTEGRATION] Requesting game state');
    
    this.socket.emit('request_state', {
      request_id: `state-${Date.now()}`
    });
  }
  
  /**
   * Send keepalive ping
   * 
   * INTEGRATION NOTES:
   * - Prevents connection timeout
   * - Measures latency
   * - Should be called periodically
   */
  ping() {
    if (!this.socket?.connected) return;
    
    this.lastPingTime = Date.now();
    this.socket.emit('ping', { timestamp: this.lastPingTime });
  }
}

export const wsService = new WebSocketService();