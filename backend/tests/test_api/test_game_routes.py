import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timezone

from app.core.models.game import GameModel, GameCreateRequest, BoardStateModel
from app.core.game_engine import GameStatus, PlayerColor


class TestGameRoutes:
    """Test game-related API endpoints"""
    
    @pytest.mark.asyncio
    async def test_create_game(self, test_client, mock_firebase_auth, mock_firestore):
        """Test creating a new game"""
        with patch('app.core.services.game_service.GameService.create_game') as mock_create:
            mock_create.return_value = GameModel(
                id="new-game-123",
                white_player_id="test-user-123",
                black_player_id="opponent-123",
                status=GameStatus.SETUP,
                current_turn=0,
                board_state=BoardStateModel(pieces=[], terrain=[]),
                created_at=datetime.now(timezone.utc)
            )
            
            response = test_client.post(
                "/api/games",
                json={
                    "white_player_id": "test-user-123",
                    "black_player_id": "opponent-123",
                    "turn_time_seconds": 30
                },
                headers={"Authorization": "Bearer test-token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == "new-game-123"
            assert data["status"] == "setup"
    
    @pytest.mark.asyncio
    async def test_create_game_unauthorized(self, test_client, mock_firebase_auth):
        """Test creating game when not one of the players"""
        response = test_client.post(
            "/api/games",
            json={
                "white_player_id": "other-user-1",
                "black_player_id": "other-user-2",
                "turn_time_seconds": 30
            },
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 403
        assert "must be one of the players" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_get_game(self, test_client, mock_firebase_auth, sample_game):
        """Test getting game state"""
        with patch('app.core.services.game_service.GameService.get_game') as mock_get:
            sample_game.white_player_id = "test-user-123"
            mock_get.return_value = sample_game
            
            with patch('app.core.services.game_service.GameService.get_turn_state') as mock_turn:
                mock_turn.return_value = {
                    "phase": "planning",
                    "time_remaining": 25
                }
                
                response = test_client.get(
                    "/api/games/test-game-123",
                    headers={"Authorization": "Bearer test-token"}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["game"]["id"] == "test-game-123"
                assert data["your_color"] == "white"
                assert data["time_remaining"] == 25
    
    @pytest.mark.asyncio
    async def test_get_game_not_found(self, test_client, mock_firebase_auth):
        """Test getting non-existent game"""
        with patch('app.core.services.game_service.GameService.get_game') as mock_get:
            mock_get.return_value = None
            
            response = test_client.get(
                "/api/games/non-existent",
                headers={"Authorization": "Bearer test-token"}
            )
            
            assert response.status_code == 404
            assert "not found" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_get_game_not_player(self, test_client, mock_firebase_auth, sample_game):
        """Test getting game when not a player"""
        with patch('app.core.services.game_service.GameService.get_game') as mock_get:
            sample_game.white_player_id = "other-1"
            sample_game.black_player_id = "other-2"
            mock_get.return_value = sample_game
            
            response = test_client.get(
                "/api/games/test-game-123",
                headers={"Authorization": "Bearer test-token"}
            )
            
            assert response.status_code == 403
            assert "not a player" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_start_game(self, test_client, mock_firebase_auth, sample_game):
        """Test starting a game"""
        with patch('app.core.services.game_service.GameService.get_game') as mock_get:
            sample_game.white_player_id = "test-user-123"
            sample_game.status = GameStatus.SETUP
            mock_get.return_value = sample_game
            
            with patch('app.core.services.game_service.GameService.update_game') as mock_update:
                with patch('app.core.services.game_service.GameService.start_turn_timer') as mock_timer:
                    response = test_client.post(
                        "/api/games/test-game-123/start",
                        headers={"Authorization": "Bearer test-token"}
                    )
                    
                    assert response.status_code == 200
                    assert response.json()["message"] == "Game started"
                    assert response.json()["current_turn"] == 1
                    
                    # Verify game was updated
                    mock_update.assert_called_once()
                    updated_game = mock_update.call_args[0][0]
                    assert updated_game.status == GameStatus.ACTIVE
                    assert updated_game.current_turn == 1
    
    @pytest.mark.asyncio
    async def test_start_game_wrong_phase(self, test_client, mock_firebase_auth, sample_game):
        """Test starting game that's already active"""
        with patch('app.core.services.game_service.GameService.get_game') as mock_get:
            sample_game.white_player_id = "test-user-123"
            sample_game.status = GameStatus.ACTIVE
            mock_get.return_value = sample_game
            
            response = test_client.post(
                "/api/games/test-game-123/start",
                headers={"Authorization": "Bearer test-token"}
            )
            
            assert response.status_code == 400
            assert "not in setup phase" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_resign_game(self, test_client, mock_firebase_auth, sample_game):
        """Test resigning from a game"""
        with patch('app.core.services.game_service.GameService.get_game') as mock_get:
            sample_game.white_player_id = "test-user-123"
            sample_game.status = GameStatus.ACTIVE
            mock_get.return_value = sample_game
            
            with patch('app.core.services.game_service.GameService.update_game') as mock_update:
                response = test_client.post(
                    "/api/games/test-game-123/resign",
                    headers={"Authorization": "Bearer test-token"}
                )
                
                assert response.status_code == 200
                assert "resigned" in response.json()["message"]
                assert "Black wins" in response.json()["message"]
                
                # Verify game was updated
                mock_update.assert_called_once()
                updated_game = mock_update.call_args[0][0]
                assert updated_game.status == GameStatus.COMPLETED
                assert updated_game.winner == PlayerColor.BLACK
                assert "resigned" in updated_game.victory_reason