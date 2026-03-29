/**
 * Plain WebSocket implementation for test game
 * The backend uses FastAPI WebSocket, not Socket.io
 */

type MessageHandler = (data: any) => void;

export class PlainWebSocketService {
  private ws: WebSocket | null = null;
  private messageHandlers: Map<string, Set<MessageHandler>> = new Map();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  
  async connect(gameId: string, token: string) {
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8015';
    const endpoint = `${wsUrl}/ws/games/${gameId}`;

    console.log('[PlainWS] Connecting to:', endpoint);

    try {
      this.ws = new WebSocket(endpoint);

      this.ws.onopen = () => {
        console.log('[PlainWS] Connected successfully');
        this.reconnectAttempts = 0;
        // Authenticate via message after connection, not in URL
        this.send('authenticate', { token });
        this.emit('connection:established', { connected: true });
      };
      
      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log('[PlainWS] Received:', data);
          
          // Handle different message types
          if (data.type) {
            this.emit(data.type, data);
          }
          
          // Also emit generic message event
          this.emit('message', data);
        } catch (error) {
          console.error('[PlainWS] Failed to parse message:', error);
        }
      };
      
      this.ws.onerror = (error) => {
        console.error('[PlainWS] WebSocket error:', error);
        this.emit('connection:error', { error });
      };
      
      this.ws.onclose = (event) => {
        console.log('[PlainWS] WebSocket closed:', event.code, event.reason);
        this.emit('connection:lost', { 
          code: event.code, 
          reason: event.reason 
        });
        
        // Attempt reconnection if not intentional close
        if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.reconnectAttempts++;
          setTimeout(() => this.connect(gameId, token), 2000);
        }
      };
      
    } catch (error) {
      console.error('[PlainWS] Failed to create WebSocket:', error);
      this.emit('connection:error', { error });
    }
  }
  
  disconnect() {
    if (this.ws) {
      this.ws.close(1000, 'Client disconnect');
      this.ws = null;
    }
    this.messageHandlers.clear();
  }
  
  send(type: string, data: any) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.error('[PlainWS] Cannot send - not connected');
      return;
    }
    
    const message = JSON.stringify({ type, ...data });
    console.log('[PlainWS] Sending:', message);
    this.ws.send(message);
  }
  
  on(event: string, handler: MessageHandler) {
    if (!this.messageHandlers.has(event)) {
      this.messageHandlers.set(event, new Set());
    }
    this.messageHandlers.get(event)!.add(handler);
  }
  
  off(event: string, handler: MessageHandler) {
    const handlers = this.messageHandlers.get(event);
    if (handlers) {
      handlers.delete(handler);
      if (handlers.size === 0) {
        this.messageHandlers.delete(event);
      }
    }
  }
  
  private emit(event: string, data: any) {
    const handlers = this.messageHandlers.get(event);
    if (handlers) {
      handlers.forEach(handler => {
        try {
          handler(data);
        } catch (error) {
          console.error(`[PlainWS] Handler error for ${event}:`, error);
        }
      });
    }
  }
  
  // Game-specific methods
  submitMoves(moves: any[]) {
    this.send('move:submit', { moves });
  }
  
  requestState() {
    this.send('request_state', {});
  }
}

export const plainWsService = new PlainWebSocketService();