from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional
import logging
import json

from .connection_manager import connection_manager
from .game_handler import GameHandler
from ...core.services.game_service import GameService
from firebase_admin import auth as firebase_auth

# Import to ensure Firebase is initialized
from ...core import firebase_init

router = APIRouter()
logger = logging.getLogger(__name__)


@router.websocket("/games/{game_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    game_id: str,
    token: Optional[str] = Query(None)
):
    """WebSocket endpoint for real-time game communication"""
    user_id = None
    
    try:
        # Authenticate user
        if not token:
            await websocket.close(code=4001, reason="Authentication required")
            return

        try:
            decoded_token = firebase_auth.verify_id_token(token)
            user_id = decoded_token['uid']
        except Exception as e:
            logger.error(f"Token verification failed: {e}")
            await websocket.close(code=4001, reason="Invalid token")
            return

        # Verify user is part of the game
        game = await GameService.get_game(game_id)
        if not game:
            await websocket.close(code=4004, reason="Game not found")
            return

        if user_id not in [game.white_player_id, game.black_player_id]:
            await websocket.close(code=4003, reason="Not a player in this game")
            return
        
        # Accept WebSocket connection
        await websocket.accept()
        
        # Connect to game
        await connection_manager.connect(websocket, user_id, game_id)
        
        # Send initial game state
        game_handler = GameHandler(game_id, user_id)
        await game_handler.send_game_state(websocket)
        
        # Handle incoming messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Process message based on type
            response = await game_handler.handle_message(message)
            
            if response:
                await websocket.send_json(response)
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        if user_id:
            await connection_manager.disconnect(user_id)


# Export router for main app
websocket_router = router