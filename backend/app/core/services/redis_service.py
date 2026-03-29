import redis.asyncio as redis
from typing import Dict, Optional, Any
import json
import os
from datetime import datetime, timedelta, timezone
import logging
import asyncio
from functools import wraps
from google.cloud.firestore_v1._helpers import DatetimeWithNanoseconds

from ..game_engine import Move, PlayerColor
from ..utils.constants import (
    REDIS_TIMEOUT, REDIS_INIT_TIMEOUT, REDIS_HEALTH_CHECK_TIMEOUT,
    REDIS_WRITE_TIMEOUT, REDIS_SCAN_TIMEOUT,
    GAME_STATE_TTL, TURN_MOVES_TTL, TURN_TIMER_TTL,
    LOG_REDIS, LOG_TIMEOUT, LOG_ERROR, ERROR_TIMEOUT
)

logger = logging.getLogger(__name__)


class DateTimeEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle Firestore DatetimeWithNanoseconds"""
    def default(self, obj):
        if isinstance(obj, (datetime, DatetimeWithNanoseconds)):
            return obj.isoformat()
        return super().default(obj)


def with_timeout(timeout: float = REDIS_TIMEOUT):
    """Decorator to add timeout to async functions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
            except asyncio.TimeoutError:
                logger.error(f"[REDIS TIMEOUT] {func.__name__} exceeded {timeout}s timeout")
                raise Exception(f"Redis operation timed out after {timeout} seconds")
        return wrapper
    return decorator


class RedisService:
    """Service for Redis operations"""
    
    _redis_client: Optional[redis.Redis] = None
    
    @classmethod
    @with_timeout(3.0)  # 3 second timeout for initialization
    async def initialize(cls):
        """Initialize Redis connection"""
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        logger.info(f"[REDIS INIT] Connecting to {redis_url}")
        
        cls._redis_client = await redis.from_url(
            redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=2.0,  # 2 second connection timeout
            socket_timeout=2.0  # 2 second socket timeout
        )
        
        # Test connection with ping
        try:
            await asyncio.wait_for(cls._redis_client.ping(), timeout=1.0)
            logger.info("[REDIS INIT] Connection initialized successfully")
        except asyncio.TimeoutError:
            logger.warning("[REDIS INIT] Connection test timed out - Redis may be slow")
    
    @classmethod
    async def close(cls):
        """Close Redis connection"""
        if cls._redis_client:
            await cls._redis_client.close()
            logger.info("Redis connection closed")
    
    @classmethod
    @with_timeout(1.0)  # 1 second timeout for health check
    async def health_check(cls) -> bool:
        """Check Redis connection health"""
        try:
            if cls._redis_client:
                await cls._redis_client.ping()
                return True
        except Exception as e:
            logger.error(f"[REDIS] Health check failed: {e}")
        return False
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def get_game_state(cls, game_id: str) -> Optional[Dict[str, Any]]:
        """Get cached game state"""
        key = f"game:{game_id}:state"
        logger.debug(f"[REDIS] Getting game state for {game_id}")
        data = await cls._redis_client.get(key)
        return json.loads(data) if data else None
    
    @classmethod
    @with_timeout(1.5)  # 1.5 second timeout for writes
    async def set_game_state(cls, game_id: str, state: Dict[str, Any], ttl: int = 900):
        """Cache game state (15 min default TTL)"""
        key = f"game:{game_id}:state"
        logger.debug(f"[REDIS] Setting game state for {game_id}")
        await cls._redis_client.setex(
            key,
            ttl,
            json.dumps(state, cls=DateTimeEncoder)
        )
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def store_player_moves(cls, game_id: str, turn_number: int, 
                               player_color: PlayerColor, moves: Dict[str, Move]):
        """Store player moves for a turn"""
        key = f"game:{game_id}:moves:{turn_number}"
        logger.debug(f"[REDIS] Storing moves for {game_id} turn {turn_number}")
        
        # Get existing moves
        existing = await cls._redis_client.get(key)
        turn_moves = json.loads(existing) if existing else {"white": {}, "black": {}}
        
        # Convert moves to storable format
        move_data = {}
        for piece_id, move in moves.items():
            move_data[piece_id] = {
                "piece_id": move.piece_id,
                "from_position": {"row": move.from_position.row, "col": move.from_position.col},
                "to_position": {"row": move.to_position.row, "col": move.to_position.col},
                "facing": move.facing.value
            }
        
        # Update moves
        turn_moves[player_color.value] = move_data
        turn_moves[f"{player_color.value}_submitted_at"] = datetime.now(timezone.utc).isoformat()
        
        # Store with TTL
        await cls._redis_client.setex(
            key,
            300,  # 5 minute TTL for moves
            json.dumps(turn_moves, cls=DateTimeEncoder)
        )
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def get_turn_moves(cls, game_id: str, turn_number: int) -> Optional[Dict[str, Any]]:
        """Get all moves for a turn"""
        key = f"game:{game_id}:moves:{turn_number}"
        logger.debug(f"[REDIS] Getting moves for {game_id} turn {turn_number}")
        data = await cls._redis_client.get(key)
        return json.loads(data) if data else None
    
    @classmethod
    @with_timeout(1.5)  # 1.5 second timeout
    async def set_turn_timer(cls, game_id: str, turn_number: int, duration_seconds: int):
        """Set turn timer"""
        key = f"game:{game_id}:timer"
        logger.debug(f"[REDIS] Setting turn timer for {game_id} turn {turn_number}")
        timer_data = {
            "turn_number": turn_number,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(seconds=duration_seconds)).isoformat(),
            "phase": "planning"
        }
        await cls._redis_client.setex(
            key,
            duration_seconds + 60,  # Extra time for buffer
            json.dumps(timer_data, cls=DateTimeEncoder)
        )
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def get_turn_state(cls, game_id: str) -> Optional[Dict[str, Any]]:
        """Get current turn state including timer"""
        key = f"game:{game_id}:timer"
        logger.debug(f"[REDIS] Getting turn state for {game_id}")
        data = await cls._redis_client.get(key)
        
        if not data:
            return None
        
        timer_data = json.loads(data)
        ends_at = datetime.fromisoformat(timer_data["ends_at"])
        now = datetime.now(timezone.utc)
        
        time_remaining = max(0, int((ends_at - now).total_seconds()))
        
        return {
            "turn_number": timer_data["turn_number"],
            "phase": timer_data["phase"],
            "time_remaining": time_remaining,
            "started_at": timer_data["started_at"],
            "ends_at": timer_data["ends_at"]
        }
    
    @classmethod
    @with_timeout(1.5)  # 1.5 second timeout
    async def mark_player_ready(cls, game_id: str, turn_number: int, player_color: PlayerColor):
        """Mark player as ready for turn resolution"""
        key = f"game:{game_id}:ready:{turn_number}"
        logger.debug(f"[REDIS] Marking {player_color.value} ready for {game_id} turn {turn_number}")
        await cls._redis_client.sadd(key, player_color.value)
        await cls._redis_client.expire(key, 300)  # 5 minute expiry
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def get_ready_players(cls, game_id: str, turn_number: int) -> set:
        """Get set of players ready for turn resolution"""
        key = f"game:{game_id}:ready:{turn_number}"
        logger.debug(f"[REDIS] Getting ready players for {game_id} turn {turn_number}")
        return await cls._redis_client.smembers(key) or set()
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def add_to_matchmaking_queue(cls, user_id: str, elo_range: str):
        """Add user to matchmaking queue"""
        key = f"matchmaking:queue:{elo_range}"
        logger.debug(f"[REDIS] Adding {user_id} to matchmaking queue {elo_range}")
        await cls._redis_client.sadd(key, user_id)
        
        # Set user matchmaking status
        user_key = f"matchmaking:user:{user_id}"
        await cls._redis_client.setex(
            user_key,
            300,  # 5 minute timeout
            json.dumps({
                "elo_range": elo_range,
                "joined_at": datetime.now(timezone.utc).isoformat()
            })
        )
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def remove_from_matchmaking_queue(cls, user_id: str):
        """Remove user from matchmaking queue"""
        logger.debug(f"[REDIS] Removing {user_id} from matchmaking queue")
        # Get user's queue info
        user_key = f"matchmaking:user:{user_id}"
        data = await cls._redis_client.get(user_key)
        
        if data:
            user_data = json.loads(data)
            queue_key = f"matchmaking:queue:{user_data['elo_range']}"
            await cls._redis_client.srem(queue_key, user_id)
            await cls._redis_client.delete(user_key)
    
    @classmethod
    @with_timeout()  # 2 second default timeout
    async def get_matchmaking_queue(cls, elo_range: str) -> set:
        """Get users in matchmaking queue for elo range"""
        key = f"matchmaking:queue:{elo_range}"
        logger.debug(f"[REDIS] Getting matchmaking queue for {elo_range}")
        return await cls._redis_client.smembers(key) or set()
    
    @classmethod
    @with_timeout(1.5)  # 1.5 second timeout
    async def store_websocket_connection(cls, user_id: str, game_id: str):
        """Store WebSocket connection info"""
        key = f"ws:connections:{user_id}"
        logger.debug(f"[REDIS] Storing WebSocket connection for {user_id}")
        await cls._redis_client.setex(
            key,
            3600,  # 1 hour TTL
            json.dumps({
                "game_id": game_id,
                "connected_at": datetime.now(timezone.utc).isoformat()
            })
        )
    
    @classmethod
    @with_timeout(1.5)  # 1.5 second timeout
    async def remove_websocket_connection(cls, user_id: str):
        """Remove WebSocket connection info"""
        key = f"ws:connections:{user_id}"
        logger.debug(f"[REDIS] Removing WebSocket connection for {user_id}")
        await cls._redis_client.delete(key)
    
    @classmethod
    @with_timeout(3.0)  # 3 second timeout for scan operations
    async def get_active_games_count(cls) -> int:
        """Get count of active games"""
        pattern = "game:*:state"
        logger.debug(f"[REDIS] Counting active games")
        keys = []
        async for key in cls._redis_client.scan_iter(match=pattern):
            keys.append(key)
        return len(keys)