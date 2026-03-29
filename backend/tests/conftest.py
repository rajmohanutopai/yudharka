import pytest
import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import Mock, patch
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from httpx import AsyncClient
# import fakeredis.aioredis  # Commented out for now

from app.main import app
from app.core.services.redis_service import RedisService
from app.core.services.broadcast_service import BroadcastService
from app.core.game_engine import (
    Board, Piece, Position, PieceType, PlayerColor, Direction,
    TerrainType, TerrainTile
)
from app.core.models.game import GameModel, BoardStateModel


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def mock_redis():
    """Mock Redis for testing"""
    # Create a mock redis client
    mock_redis_client = Mock()
    mock_redis_client.get = Mock(return_value=None)
    mock_redis_client.set = Mock(return_value=None)
    mock_redis_client.delete = Mock(return_value=None)
    mock_redis_client.exists = Mock(return_value=False)
    mock_redis_client.expire = Mock(return_value=None)
    mock_redis_client.hget = Mock(return_value=None)
    mock_redis_client.hset = Mock(return_value=None)
    mock_redis_client.hdel = Mock(return_value=None)
    
    # Patch the Redis client
    with patch.object(RedisService, '_redis_client', mock_redis_client):
        yield mock_redis_client


@pytest.fixture
def mock_firestore():
    """Mock Firestore for testing"""
    with patch('app.core.services.firestore_service.FirestoreService') as mock_fs:
        mock_instance = Mock()
        mock_fs.return_value = mock_instance
        
        # Mock common methods
        mock_instance.save_game = Mock(return_value=None)
        mock_instance.get_game = Mock(return_value=None)
        mock_instance.get_active_games = Mock(return_value=[])
        
        yield mock_instance


@pytest.fixture
def mock_firebase_auth():
    """Mock Firebase authentication"""
    with patch('app.api.routes.auth.firebase_auth') as mock_auth:
        mock_auth.verify_id_token.return_value = {
            'uid': 'test-user-123',
            'email': 'test@example.com',
            'name': 'Test User'
        }
        yield mock_auth


@pytest.fixture
def mock_connection_manager():
    """Mock WebSocket connection manager"""
    mock_cm = Mock()
    mock_cm.connect = Mock(return_value=None)
    mock_cm.disconnect = Mock(return_value=None)
    mock_cm.send_personal_message = Mock(return_value=None)
    mock_cm.send_to_game = Mock(return_value=None)
    mock_cm.broadcast_turn_start = Mock(return_value=None)
    mock_cm.broadcast_turn_resolution = Mock(return_value=None)
    mock_cm.broadcast_game_end = Mock(return_value=None)
    
    BroadcastService.set_connection_manager(mock_cm)
    
    yield mock_cm


@pytest.fixture
def test_client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create an async test client for the FastAPI app"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
def sample_board():
    """Create a sample board for testing"""
    board = Board()
    
    # Add some pieces
    pieces = [
        Piece(
            id="king-white",
            type=PieceType.KING,
            owner=PlayerColor.WHITE,
            position=Position(0, 4),
            facing=Direction.NORTH
        ),
        Piece(
            id="king-black",
            type=PieceType.KING,
            owner=PlayerColor.BLACK,
            position=Position(9, 4),
            facing=Direction.SOUTH
        ),
        Piece(
            id="infantry-white-1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(1, 3),
            facing=Direction.NORTH
        ),
        Piece(
            id="infantry-black-1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(8, 3),
            facing=Direction.SOUTH
        ),
        Piece(
            id="archer-white",
            type=PieceType.ARCHER,
            owner=PlayerColor.WHITE,
            position=Position(1, 5),
            facing=Direction.NORTH
        ),
        Piece(
            id="cavalry-white",
            type=PieceType.LIGHT_CAVALRY,
            owner=PlayerColor.WHITE,
            position=Position(2, 2),
            facing=Direction.NORTH
        )
    ]
    
    for piece in pieces:
        board.pieces[piece.id] = piece
    
    # Add some terrain
    board.terrain[(5, 5)] = TerrainTile(Position(5, 5), TerrainType.FOREST)
    board.terrain[(6, 6)] = TerrainTile(Position(6, 6), TerrainType.HILL)
    
    return board


@pytest.fixture
def sample_game():
    """Create a sample game model for testing"""
    return GameModel(
        id="test-game-123",
        white_player_id="player-white-123",
        black_player_id="player-black-123",
        status="active",
        current_turn=1,
        board_state=BoardStateModel(pieces=[], terrain=[]),
        turn_time_seconds=30,
        created_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def auth_headers():
    """Create authentication headers for testing"""
    return {"Authorization": "Bearer test-token-123"}


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton states between tests"""
    # Reset Redis client
    RedisService._redis_client = None
    
    # Reset broadcast service
    BroadcastService._connection_manager = None
    
    yield