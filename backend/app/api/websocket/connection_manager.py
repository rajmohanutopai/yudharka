from typing import Dict, Set, Optional
from fastapi import WebSocket
import json
import logging
from ...core.services.redis_service import DateTimeEncoder

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for game sessions"""
    
    def __init__(self):
        # Maps user_id to websocket
        self.active_connections: Dict[str, WebSocket] = {}
        # Maps game_id to set of user_ids
        self.game_connections: Dict[str, Set[str]] = {}
        # Maps user_id to game_id
        self.user_games: Dict[str, str] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str, game_id: str):
        """Accept new WebSocket connection"""
        # Note: WebSocket should already be accepted before calling this method
        
        # Remove any existing connection for this user
        if user_id in self.active_connections:
            await self.disconnect(user_id)
        
        # Store connection
        self.active_connections[user_id] = websocket
        self.user_games[user_id] = game_id
        
        # Add to game connections
        if game_id not in self.game_connections:
            self.game_connections[game_id] = set()
        self.game_connections[game_id].add(user_id)
        
        logger.info(f"User {user_id} connected to game {game_id}")
        
        # Notify other players
        await self.send_to_game(game_id, {
            "type": "player:connected",
            "user_id": user_id
        }, exclude_user=user_id)
    
    async def disconnect(self, user_id: str):
        """Remove WebSocket connection"""
        if user_id not in self.active_connections:
            return
        
        # Get game_id before removing
        game_id = self.user_games.get(user_id)
        
        # Remove from active connections
        del self.active_connections[user_id]
        
        # Remove from game connections
        if game_id and game_id in self.game_connections:
            self.game_connections[game_id].discard(user_id)
            if not self.game_connections[game_id]:
                del self.game_connections[game_id]
        
        # Remove from user games
        if user_id in self.user_games:
            del self.user_games[user_id]
        
        logger.info(f"User {user_id} disconnected from game {game_id}")
        
        # Notify other players
        if game_id:
            await self.send_to_game(game_id, {
                "type": "player:disconnected",
                "user_id": user_id
            }, exclude_user=user_id)
    
    async def send_personal_message(self, user_id: str, message: dict):
        """Send message to specific user"""
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            try:
                await websocket.send_text(json.dumps(message, cls=DateTimeEncoder))
            except Exception as e:
                logger.error(f"Error sending message to {user_id}: {e}")
                await self.disconnect(user_id)
    
    async def send_to_game(self, game_id: str, message: dict, exclude_user: Optional[str] = None):
        """Send message to all users in a game"""
        if game_id not in self.game_connections:
            return
        
        # Send to all users in the game
        for user_id in self.game_connections[game_id]:
            if user_id != exclude_user:
                await self.send_personal_message(user_id, message)
    
    async def broadcast_turn_start(self, game_id: str, turn_number: int, deadline: int):
        """Broadcast turn start to all players"""
        await self.send_to_game(game_id, {
            "type": "turn:start",
            "turn_number": turn_number,
            "deadline": deadline
        })
    
    async def broadcast_turn_resolution(self, game_id: str, turn_result: dict):
        """Broadcast turn resolution results"""
        await self.send_to_game(game_id, {
            "type": "turn:resolution",
            "result": turn_result
        })
    
    async def broadcast_game_end(self, game_id: str, winner: str, reason: str):
        """Broadcast game end"""
        await self.send_to_game(game_id, {
            "type": "game:end",
            "winner": winner,
            "reason": reason
        })
    
    def get_game_players(self, game_id: str) -> Set[str]:
        """Get all connected players for a game"""
        return self.game_connections.get(game_id, set())
    
    def is_user_connected(self, user_id: str) -> bool:
        """Check if user is connected"""
        return user_id in self.active_connections


# Global connection manager instance
connection_manager = ConnectionManager()