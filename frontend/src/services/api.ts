import { Game, GameStateResponse, Move } from '../types/game';
import { firebaseAuthService } from './firebase-auth';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8015';

if (import.meta.env.PROD && API_URL && !API_URL.startsWith('https')) {
  console.error('API_URL must use HTTPS in production');
}

// INTEGRATION: Global timeout for all API requests
const API_TIMEOUT = 3000; // 3 seconds max for any request

class ApiService {
  private token: string | null = null;
  
  setToken(token: string) {
    this.token = token;
  }
  
  // Get fresh token before each request
  private async getAuthToken(): Promise<string | null> {
    // If token is explicitly set (for testing), use it
    if (this.token) {
      return this.token;
    }
    
    // Otherwise, get fresh token from Firebase
    return await firebaseAuthService.getIdToken();
  }
  
  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_URL}${endpoint}`;
    
    console.log(`[API INTEGRATION] Request: ${options.method || 'GET'} ${url}`);
    
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers
    };
    
    // Get fresh token for authentication
    const authToken = await this.getAuthToken();
    if (authToken) {
      headers['Authorization'] = `Bearer ${authToken}`;
    }
    
    // INTEGRATION: Create AbortController for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => {
      controller.abort();
      console.error(`[API TIMEOUT] Request to ${url} exceeded ${API_TIMEOUT}ms`);
    }, API_TIMEOUT);
    
    try {
      const response = await fetch(url, {
        ...options,
        headers,
        mode: 'cors', // Explicitly set CORS mode
        signal: controller.signal // Add timeout signal
      });
      
      // Clear timeout on successful response
      clearTimeout(timeoutId);
      
      console.log(`[API INTEGRATION] Response: ${response.status} ${response.statusText}`);
      
      if (!response.ok) {
        let errorDetail = 'Unknown error';
        try {
          const errorData = await response.json();
          errorDetail = errorData.detail || errorData.message || `HTTP ${response.status}`;
        } catch (e) {
          // If response is not JSON
          errorDetail = `HTTP ${response.status}: ${response.statusText}`;
        }
        
        console.error(`[API INTEGRATION ERROR] ${errorDetail}`);
        throw new Error(errorDetail);
      }
      
      const data = await response.json();
      console.log(`[API INTEGRATION] Success:`, data);
      return data;
      
    } catch (error: any) {
      // Clear timeout on error
      clearTimeout(timeoutId);
      
      // Network errors or other fetch failures
      console.error(`[API INTEGRATION ERROR] Network/Fetch error:`, {
        error,
        url,
        message: error.message,
        type: error.name
      });
      
      // Provide more helpful error messages
      if (error.name === 'AbortError') {
        throw new Error(`Request timeout: Server did not respond within ${API_TIMEOUT/1000} seconds`);
      } else if (error.message === 'Failed to fetch') {
        throw new Error(`Cannot connect to backend at ${API_URL}. Is the server running?`);
      }
      
      throw error;
    }
  }
  
  // Auth endpoints
  async verifyToken(): Promise<{ valid: boolean; user: any }> {
    return this.request('/api/auth/verify', { method: 'POST' });
  }
  
  async getCurrentUser(): Promise<any> {
    return this.request('/api/auth/me');
  }
  
  // Game endpoints
  async createGame(whitePlayerId: string, blackPlayerId: string): Promise<Game> {
    return this.request('/api/games', {
      method: 'POST',
      body: JSON.stringify({
        white_player_id: whitePlayerId,
        black_player_id: blackPlayerId,
        turn_time_seconds: 30
      })
    });
  }
  
  async getGame(gameId: string): Promise<GameStateResponse> {
    return this.request(`/api/games/${gameId}`);
  }
  
  async startGame(gameId: string): Promise<{ message: string; current_turn: number }> {
    return this.request(`/api/games/${gameId}/start`, { method: 'POST' });
  }
  
  async resignGame(gameId: string): Promise<{ message: string }> {
    return this.request(`/api/games/${gameId}/resign`, { method: 'POST' });
  }
  
  // Move endpoints
  async submitMoves(gameId: string, moves: Move[]): Promise<any> {
    return this.request(`/api/games/${gameId}/moves`, {
      method: 'POST',
      body: JSON.stringify({
        moves,
        player_id: 'current' // Backend will determine from token
      })
    });
  }
  
  async getMovesStatus(gameId: string): Promise<any> {
    return this.request(`/api/games/${gameId}/moves/status`);
  }
  
  async undoMove(gameId: string, pieceId: string): Promise<any> {
    return this.request(`/api/games/${gameId}/moves/${pieceId}`, {
      method: 'DELETE'
    });
  }
}

export const apiService = new ApiService();