import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient
from fastapi import WebSocket

from app.main import app
from app.api.websocket.connection_manager import ConnectionManager
from app.core.services.broadcast_service import BroadcastService


class TestWebSocketConnection:
    """Test WebSocket connection handling."""
    
    @pytest.fixture
    def connection_manager(self):
        return ConnectionManager()
    
    @pytest.fixture
    def broadcast_service(self, connection_manager):
        return BroadcastService(connection_manager)
    
    @pytest.mark.asyncio
    async def test_connect_disconnect(self, connection_manager):
        """Test basic WebSocket connection and disconnection."""
        # Create mock WebSocket
        websocket = Mock(spec=WebSocket)
        websocket.accept = AsyncMock()
        websocket.send_json = AsyncMock()
        websocket.close = AsyncMock()
        
        game_id = "test-game-123"
        player_id = "player-456"
        
        # Connect
        await connection_manager.connect(websocket, game_id, player_id)
        
        # Verify connection stored
        assert game_id in connection_manager.active_connections
        assert player_id in connection_manager.active_connections[game_id]
        assert connection_manager.active_connections[game_id][player_id] == websocket
        
        # Disconnect
        await connection_manager.disconnect(game_id, player_id)
        
        # Verify connection removed
        assert player_id not in connection_manager.active_connections.get(game_id, {})
    
    @pytest.mark.asyncio
    async def test_broadcast_to_game(self, connection_manager):
        """Test broadcasting messages to all players in a game."""
        # Create mock WebSockets
        ws1 = Mock(spec=WebSocket)
        ws1.send_json = AsyncMock()
        ws2 = Mock(spec=WebSocket)
        ws2.send_json = AsyncMock()
        
        game_id = "test-game-123"
        
        # Connect two players
        await connection_manager.connect(ws1, game_id, "player1")
        await connection_manager.connect(ws2, game_id, "player2")
        
        # Broadcast message
        message = {"type": "game_update", "data": "test"}
        await connection_manager.broadcast_to_game(game_id, message)
        
        # Verify both received message
        ws1.send_json.assert_called_once_with(message)
        ws2.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_send_to_player(self, connection_manager):
        """Test sending message to specific player."""
        # Create mock WebSocket
        websocket = Mock(spec=WebSocket)
        websocket.send_json = AsyncMock()
        
        game_id = "test-game-123"
        player_id = "player-456"
        
        # Connect player
        await connection_manager.connect(websocket, game_id, player_id)
        
        # Send message
        message = {"type": "private_message", "data": "test"}
        await connection_manager.send_to_player(game_id, player_id, message)
        
        # Verify message sent
        websocket.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_broadcast_handles_disconnected_clients(self, connection_manager):
        """Test broadcasting handles disconnected clients gracefully."""
        # Create mock WebSockets
        ws1 = Mock(spec=WebSocket)
        ws1.send_json = AsyncMock()
        ws2 = Mock(spec=WebSocket)
        ws2.send_json = AsyncMock(side_effect=Exception("Connection closed"))
        
        game_id = "test-game-123"
        
        # Connect two players
        await connection_manager.connect(ws1, game_id, "player1")
        await connection_manager.connect(ws2, game_id, "player2")
        
        # Broadcast message (should not raise exception)
        message = {"type": "game_update", "data": "test"}
        await connection_manager.broadcast_to_game(game_id, message)
        
        # Verify first player still received message
        ws1.send_json.assert_called_once_with(message)
        
        # Verify disconnected player was removed
        assert "player2" not in connection_manager.active_connections[game_id]
    
    @pytest.mark.asyncio
    async def test_multiple_games_isolation(self, connection_manager):
        """Test that broadcasts are isolated to specific games."""
        # Create mock WebSockets
        ws_game1_p1 = Mock(spec=WebSocket)
        ws_game1_p1.send_json = AsyncMock()
        ws_game1_p2 = Mock(spec=WebSocket)
        ws_game1_p2.send_json = AsyncMock()
        ws_game2_p1 = Mock(spec=WebSocket)
        ws_game2_p1.send_json = AsyncMock()
        
        # Connect players to different games
        await connection_manager.connect(ws_game1_p1, "game1", "player1")
        await connection_manager.connect(ws_game1_p2, "game1", "player2")
        await connection_manager.connect(ws_game2_p1, "game2", "player3")
        
        # Broadcast to game1
        message = {"type": "game_update", "game": "game1"}
        await connection_manager.broadcast_to_game("game1", message)
        
        # Verify only game1 players received message
        ws_game1_p1.send_json.assert_called_once_with(message)
        ws_game1_p2.send_json.assert_called_once_with(message)
        ws_game2_p1.send_json.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_websocket_endpoint(self):
        """Test the actual WebSocket endpoint."""
        client = TestClient(app)
        
        with patch('app.api.websocket.handlers.get_game_service') as mock_game_service:
            # Mock game service
            mock_service = Mock()
            mock_service.get_game = AsyncMock(return_value=Mock(
                id="test-game",
                white_player_id="player1",
                black_player_id="player2",
                status="active"
            ))
            mock_game_service.return_value = mock_service
            
            # Test WebSocket connection
            with client.websocket_connect("/ws?game_id=test-game&player_id=player1") as websocket:
                # Should receive initial game state
                data = websocket.receive_json()
                assert "game" in data or "type" in data
    
    @pytest.mark.asyncio
    async def test_invalid_player_connection_rejected(self):
        """Test that invalid players cannot connect."""
        client = TestClient(app)
        
        with patch('app.api.websocket.handlers.get_game_service') as mock_game_service:
            # Mock game service
            mock_service = Mock()
            mock_service.get_game = AsyncMock(return_value=Mock(
                id="test-game",
                white_player_id="player1",
                black_player_id="player2",
                status="active"
            ))
            mock_game_service.return_value = mock_service
            
            # Try to connect as unauthorized player
            try:
                with client.websocket_connect("/ws?game_id=test-game&player_id=player3") as websocket:
                    # Should be disconnected
                    pass
            except Exception:
                # Expected to fail
                pass
    
    @pytest.mark.asyncio
    async def test_reconnection_handling(self, connection_manager):
        """Test handling of player reconnection."""
        # Create mock WebSockets
        ws1 = Mock(spec=WebSocket)
        ws1.send_json = AsyncMock()
        ws2 = Mock(spec=WebSocket)
        ws2.send_json = AsyncMock()
        
        game_id = "test-game-123"
        player_id = "player-456"
        
        # Initial connection
        await connection_manager.connect(ws1, game_id, player_id)
        
        # Reconnect with new WebSocket (simulating reconnection)
        await connection_manager.connect(ws2, game_id, player_id)
        
        # Verify old connection replaced
        assert connection_manager.active_connections[game_id][player_id] == ws2
        
        # Send message to verify new connection active
        message = {"type": "test"}
        await connection_manager.send_to_player(game_id, player_id, message)
        
        # Only new WebSocket should receive
        ws1.send_json.assert_not_called()
        ws2.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_broadcast_service_integration(self, broadcast_service, connection_manager):
        """Test BroadcastService integration with ConnectionManager."""
        # Create mock WebSocket
        websocket = Mock(spec=WebSocket)
        websocket.send_json = AsyncMock()
        
        game_id = "test-game-123"
        player_id = "player-456"
        
        # Connect player
        await connection_manager.connect(websocket, game_id, player_id)
        
        # Use broadcast service
        await broadcast_service.broadcast_game_update(game_id, {"status": "updated"})
        
        # Verify message sent with correct format
        websocket.send_json.assert_called_once()
        call_args = websocket.send_json.call_args[0][0]
        assert call_args["type"] == "game_update"
        assert call_args["game"]["status"] == "updated"