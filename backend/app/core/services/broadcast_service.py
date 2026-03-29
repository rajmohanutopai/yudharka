from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class BroadcastService:
    """Service for broadcasting game events via WebSocket"""
    
    _connection_manager = None
    
    @classmethod
    def set_connection_manager(cls, connection_manager):
        """Set the connection manager instance"""
        cls._connection_manager = connection_manager
    
    @classmethod
    async def broadcast_turn_start(cls, game_id: str, turn_number: int, deadline: int):
        """Broadcast turn start to all players"""
        if cls._connection_manager:
            await cls._connection_manager.broadcast_turn_start(game_id, turn_number, deadline)
    
    @classmethod
    async def broadcast_turn_resolution(cls, game_id: str, turn_result: dict):
        """Broadcast turn resolution results"""
        if cls._connection_manager:
            await cls._connection_manager.broadcast_turn_resolution(game_id, turn_result)
    
    @classmethod
    async def broadcast_game_end(cls, game_id: str, winner: str, reason: str):
        """Broadcast game end"""
        if cls._connection_manager:
            await cls._connection_manager.broadcast_game_end(game_id, winner, reason)