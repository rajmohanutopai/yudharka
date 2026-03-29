import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useParams } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import GameBoard from './components/Board/GameBoard';
import { useGameStore } from './stores/gameStore';
import { apiService } from './services/api';
import { wsService } from './services/websocket';
import { AuthProvider, useAuthContext } from './components/Auth/AuthProvider';
import { ProtectedRoute } from './components/Auth/ProtectedRoute';
import { Login } from './components/Auth/Login';
import { SignUp } from './components/Auth/SignUp';
import { VerifyEmail } from './components/Auth/VerifyEmail';
import { ForgotPassword } from './components/Auth/ForgotPassword';
import { UserProfile } from './components/Auth/UserProfile';
import './App.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 1,
    },
  },
});

const GameView: React.FC<{ gameId: string }> = ({ gameId }) => {
  const { setGame, setTimeRemaining } = useGameStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [debugInfo, setDebugInfo] = useState<string>('Initializing...');
  
  useEffect(() => {
    // Add a timeout to detect stuck loading
    const loadTimeout = setTimeout(() => {
      if (loading) {
        setError('Loading timeout - check browser console for details');
        setLoading(false);
      }
    }, 10000); // 10 second timeout
    
    const loadGame = async () => {
      try {
        console.log('[APP INTEGRATION] Starting game load for:', gameId);
        setDebugInfo('Starting game load...');
        
        // Load game state
        let gameState;
        try {
          setDebugInfo('Loading game...');
          gameState = await apiService.getGame(gameId);
          console.log('[APP] Game loaded successfully');
          setDebugInfo('Game loaded successfully');
        } catch (apiError: any) {
          console.error('[APP ERROR] API call failed:', apiError.message);
          if (apiError.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please ensure the backend is running.');
          } else if (apiError.message.includes('404')) {
            throw new Error(`Game '${gameId}' not found. You may need to create it first.`);
          } else {
            throw apiError;
          }
        }
        
        setGame(gameState.game, gameState.your_color);
        
        // Connect WebSocket
        try {
          await wsService.connect(gameId);

          wsService.on('connection:established', (data) => {
            console.log('[APP] WebSocket connected:', data);
            setDebugInfo('WebSocket connected');
          });

          wsService.on('connection:error', (data) => {
            console.error('[APP] WebSocket error:', data);
            setError(`WebSocket error: ${data.errorMessage}`);
          });

          wsService.on('game:state', (data) => {
            setGame(data.game, data.your_color);
          });

          wsService.on('turn:start', (data) => {
            console.log('[APP] Turn started:', data);
          });

          wsService.on('turn:resolution', (data) => {
            console.log('[APP] Turn resolved:', data);
          });
        } catch (wsError) {
          console.error('[APP ERROR] WebSocket connection failed:', wsError);
          setDebugInfo('WebSocket connection failed');
        }
        
        setLoading(false);
      } catch (err) {
        console.error('[APP INTEGRATION ERROR] Failed to load game:', err);
        setError(err instanceof Error ? err.message : 'Failed to load game');
        setLoading(false);
      }
    };
    
    loadGame();
    
    return () => {
      clearTimeout(loadTimeout);
      wsService.disconnect();
    };
  }, [gameId, setGame]);
  
  if (loading) {
    return (
      <div className="loading">
        <h2>Loading game...</h2>
        <p>{debugInfo}</p>
        <p style={{ fontSize: '0.8em', marginTop: '2rem' }}>
          If this takes too long, check:
          <br />1. Backend is running on port 8015
          <br />2. Browser console for errors (F12)
          <br />3. Network tab for failed requests
        </p>
      </div>
    );
  }
  
  if (error) {
    return (
      <div className="error-container">
        <h2>Connection Error</h2>
        <p className="error-message">{error}</p>
        <div className="error-help">
          <h3>Troubleshooting:</h3>
          <ul>
            <li>Ensure the backend server is running on port 8015</li>
            <li>Run: <code>cd backend && ./run_backend.sh</code></li>
            <li>Check for CORS errors in browser console</li>
            <li>Verify Redis is running: <code>redis-cli ping</code></li>
          </ul>
          <button onClick={() => window.location.reload()}>Retry</button>
        </div>
      </div>
    );
  }
  
  return (
    <div className="game-view">
      <div className="game-header">
        <h1>Yudharka</h1>
        <div className="game-info">
          Game ID: {gameId}
        </div>
        <UserProfile compact={true} />
      </div>
      
      <div className="game-content">
        <div className="game-board-section">
          <GameBoard />
        </div>
        
        <div className="game-sidebar">
          <div className="turn-timer">
            <h3>Turn Timer</h3>
            <div className="timer-display">30s</div>
          </div>
          
          <div className="move-controls">
            <button className="submit-moves">Submit Moves</button>
            <button className="clear-moves">Clear All</button>
          </div>
          
          <div className="game-status">
            <h3>Game Status</h3>
            <p>Planning Phase</p>
          </div>
        </div>
      </div>
    </div>
  );
};

const GameViewWrapper: React.FC = () => {
  const { gameId } = useParams<{ gameId: string }>();
  if (!gameId) return <Navigate to="/" />;
  return <GameView gameId={gameId} />;
};

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Router>
          <div className="App">
            <Routes>
              {/* Public routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<SignUp />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/verify-email" element={<VerifyEmail />} />
              
              {/* Protected routes */}
              <Route path="/" element={
                <ProtectedRoute>
                  <Navigate to="/lobby" />
                </ProtectedRoute>
              } />
              <Route path="/game/:gameId" element={
                <ProtectedRoute requireEmailVerification={true}>
                  <GameViewWrapper />
                </ProtectedRoute>
              } />
            </Routes>
          </div>
        </Router>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;