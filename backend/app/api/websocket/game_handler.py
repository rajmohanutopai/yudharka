from fastapi import WebSocket
from typing import Dict, Any, Optional
import logging
import traceback
import json
from datetime import datetime

from ...core.services.game_service import GameService
from ...core.services.redis_service import RedisService, DateTimeEncoder
from ...core.game_engine import Move, Position, Direction, PlayerColor
from .connection_manager import connection_manager

# Configure detailed logging for WebSocket integration debugging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class GameHandler:
    """
    Handles game-specific WebSocket messages.
    
    INTEGRATION ARCHITECTURE:
    - This handler is created per WebSocket connection
    - Manages state synchronization between client and server
    - Coordinates with Redis for temporary state and Firestore for persistence
    
    CRITICAL INTEGRATION POINTS:
    1. Game state retrieval and caching
    2. Move validation and storage
    3. Turn synchronization between players
    4. Real-time broadcasting to all game participants
    
    ERROR SCENARIOS TO HANDLE:
    - Race conditions in simultaneous move submission
    - Network disconnections during critical operations
    - State inconsistencies between Redis and Firestore
    - Invalid move sequences
    - Timer synchronization issues
    """
    
    def __init__(self, game_id: str, user_id: str):
        self.game_id = game_id
        self.user_id = user_id
        self.game = None
        self.player_color = None
        logger.info(f"[INTEGRATION] GameHandler initialized - Game: {game_id}, User: {user_id}")
    
    async def send_game_state(self, websocket: WebSocket):
        """
        Send current game state to the player.
        
        INTEGRATION FLOW:
        1. Fetch game from GameService (checks Redis cache first, then Firestore)
        2. Determine player's color based on user_id
        3. Get current turn state including submitted moves
        4. Send comprehensive state to client
        
        ERROR HANDLING:
        - Game not found: Client should redirect to lobby
        - Network errors: Client should retry with exponential backoff
        - Serialization errors: Log full details for debugging
        """
        try:
            logger.debug(f"[INTEGRATION] Fetching game state for {self.game_id}")
            
            # CRITICAL: This may hit Redis or Firestore depending on cache state
            self.game = await GameService.get_game(self.game_id)
            
            if not self.game:
                logger.error(f"[INTEGRATION ERROR] Game {self.game_id} not found in storage")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Game not found",
                    "code": "GAME_NOT_FOUND",
                    "game_id": self.game_id
                }, cls=DateTimeEncoder))
                return
        
            # INTEGRATION POINT: Player authorization check
            # Verify user is actually part of this game
            if self.user_id == self.game.white_player_id:
                self.player_color = PlayerColor.WHITE
            elif self.user_id == self.game.black_player_id:
                self.player_color = PlayerColor.BLACK
            else:
                logger.error(f"[INTEGRATION ERROR] User {self.user_id} not authorized for game {self.game_id}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "User not authorized for this game",
                    "code": "UNAUTHORIZED_USER"
                }, cls=DateTimeEncoder))
                return
            
            logger.debug(f"[INTEGRATION] Player {self.user_id} identified as {self.player_color.value}")
            
            # INTEGRATION POINT: Get turn state from Redis
            # This includes any moves already submitted this turn
            turn_state = await GameService.get_turn_state(self.game_id)
            logger.debug(f"[INTEGRATION] Turn state retrieved: {turn_state}")
            
            # INTEGRATION POINT: Send comprehensive state to client
            # Client uses this to render board and enable/disable controls
            state_message = {
                "type": "game:state",
                "game": self.game.model_dump() if hasattr(self.game, 'model_dump') else self.game.dict(),
                "your_color": self.player_color.value,
                "turn_state": turn_state,
                "server_time": datetime.utcnow().isoformat(),  # For time sync
                "connection_id": id(websocket)  # For debugging
            }
            
            # Use custom encoder for datetime serialization
            await websocket.send_text(json.dumps(state_message, cls=DateTimeEncoder))
            logger.info(f"[INTEGRATION] Game state sent to {self.user_id}")
            
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to send game state: {str(e)}\n{traceback.format_exc()}")
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": "Failed to retrieve game state",
                "code": "STATE_RETRIEVAL_ERROR"
            }, cls=DateTimeEncoder))
    
    async def handle_message(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Handle incoming WebSocket message.
        
        MESSAGE TYPES AND INTEGRATION:
        - move:submit - Validates and stores moves in Redis
        - move:undo - Removes specific move from Redis
        - turn:confirm - Marks player ready for turn resolution
        - chat:send - Broadcasts to all connected players
        - game:resign - Updates game state and notifies all players
        
        ERROR HANDLING:
        - Each handler should catch and log specific errors
        - Return user-friendly error messages
        - Never expose internal state in error responses
        """
        msg_type = message.get("type")
        request_id = message.get("request_id", "unknown")  # For request tracking
        
        logger.debug(f"[INTEGRATION] Handling message - Type: {msg_type}, RequestID: {request_id}")
        
        handlers = {
            "move:submit": self._handle_move_submit,
            "move:undo": self._handle_move_undo,
            "turn:confirm": self._handle_turn_confirm,
            "chat:send": self._handle_chat_send,
            "game:resign": self._handle_resign
        }
        
        handler = handlers.get(msg_type)
        if handler:
            try:
                # Add request tracking to all responses
                response = await handler(message)
                if response:
                    response["request_id"] = request_id
                    response["timestamp"] = datetime.utcnow().isoformat()
                return response
            except Exception as e:
                logger.error(f"[INTEGRATION ERROR] Handler {msg_type} failed: {str(e)}\n{traceback.format_exc()}")
                return {
                    "type": "error",
                    "message": f"Failed to process {msg_type}",
                    "code": "HANDLER_ERROR",
                    "request_id": request_id
                }
        else:
            logger.warning(f"[INTEGRATION] Unknown message type: {msg_type}")
            return {
                "type": "error",
                "message": f"Unknown message type: {msg_type}",
                "code": "UNKNOWN_MESSAGE_TYPE",
                "request_id": request_id
            }
    
    async def _handle_move_submit(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle move submission.
        
        INTEGRATION FLOW:
        1. Parse and validate move data
        2. Store moves in Redis for current turn
        3. Check if both players have submitted
        4. Trigger turn resolution if complete
        
        CRITICAL CHECKS:
        - Moves must be for current turn only
        - Player can only move their own pieces
        - Duplicate submissions should be handled
        - Race conditions when both players submit simultaneously
        """
        moves_data = message.get("moves", [])
        
        logger.info(f"[INTEGRATION] Player {self.user_id} submitting {len(moves_data)} moves")
        
        # VALIDATION: Ensure game state is current
        if not self.game:
            logger.error("[INTEGRATION ERROR] No game state loaded")
            return {
                "type": "error",
                "message": "Game state not loaded",
                "code": "NO_GAME_STATE"
            }
        
        # INTEGRATION POINT: Convert and validate moves
        moves = {}
        for idx, move_data in enumerate(moves_data):
            try:
                # Detailed validation logging
                logger.debug(f"[INTEGRATION] Processing move {idx}: {move_data}")
                
                # Validate required fields
                required_fields = ["piece_id", "from_position", "to_position", "facing"]
                for field in required_fields:
                    if field not in move_data:
                        raise ValueError(f"Missing required field: {field}")
                
                move = Move(
                    piece_id=move_data["piece_id"],
                    from_position=Position(
                        move_data["from_position"]["row"],
                        move_data["from_position"]["col"]
                    ),
                    to_position=Position(
                        move_data["to_position"]["row"],
                        move_data["to_position"]["col"]
                    ),
                    facing=Direction(move_data["facing"])
                )
                
                # VALIDATION: Check piece ownership
                # This prevents players from moving opponent's pieces
                piece = self.game.board.get_piece(move.piece_id)
                if piece and piece.owner != self.player_color:
                    logger.error(f"[INTEGRATION ERROR] Player {self.user_id} attempted to move opponent's piece {move.piece_id}")
                    return {
                        "type": "error",
                        "message": f"Cannot move opponent's piece: {move.piece_id}",
                        "code": "INVALID_PIECE_OWNERSHIP"
                    }
                
                moves[move.piece_id] = move
                
            except Exception as e:
                logger.error(f"[INTEGRATION ERROR] Invalid move data at index {idx}: {str(e)}")
                return {
                    "type": "error",
                    "message": f"Invalid move format at position {idx}: {str(e)}",
                    "code": "INVALID_MOVE_FORMAT",
                    "move_index": idx
                }
        
        # INTEGRATION POINT: Store moves in Redis
        # This is critical - Redis acts as temporary storage during turn
        try:
            logger.debug(f"[INTEGRATION] Storing {len(moves)} moves in Redis")
            await RedisService.store_player_moves(
                game_id=self.game_id,
                turn_number=self.game.current_turn,
                player_color=self.player_color,
                moves=moves
            )
            logger.info(f"[INTEGRATION] Moves stored successfully for {self.player_color.value}")
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to store moves in Redis: {str(e)}")
            return {
                "type": "error",
                "message": "Failed to store moves",
                "code": "REDIS_STORE_ERROR"
            }
        
        # INTEGRATION POINT: Check if both players have submitted
        # This is where race conditions can occur
        try:
            stored_moves = await RedisService.get_turn_moves(
                self.game_id, 
                self.game.current_turn
            )
            
            logger.debug(f"[INTEGRATION] Current stored moves: {stored_moves}")
            
            both_submitted = (
                stored_moves and 
                stored_moves.get("white") and 
                stored_moves.get("black")
            )
            
            if both_submitted:
                # CRITICAL INTEGRATION: Trigger turn resolution
                # This must be atomic to prevent double resolution
                logger.info(f"[INTEGRATION] Both players submitted - triggering turn resolution for game {self.game_id}")
                
                try:
                    await GameService.trigger_turn_resolution(self.game_id)
                    logger.info(f"[INTEGRATION] Turn resolution triggered successfully")
                except Exception as e:
                    logger.error(f"[INTEGRATION ERROR] Failed to trigger turn resolution: {str(e)}")
                    # Don't return error - moves are still stored
            else:
                logger.info(f"[INTEGRATION] Waiting for opponent - White: {bool(stored_moves.get('white'))}, Black: {bool(stored_moves.get('black'))}")
            
            return {
                "type": "move:accepted",
                "moves_count": len(moves),
                "waiting_for_opponent": not both_submitted,
                "turn_number": self.game.current_turn
            }
            
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to check submission status: {str(e)}")
            # Moves are stored, so return success anyway
            return {
                "type": "move:accepted",
                "moves_count": len(moves),
                "waiting_for_opponent": True,
                "warning": "Could not verify opponent status"
            }
    
    async def _handle_move_undo(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle move undo.
        
        INTEGRATION CONSIDERATIONS:
        - Only allow undo before opponent submits
        - Ensure atomic updates to Redis
        - Broadcast undo to update UI state
        """
        piece_id = message.get("piece_id")
        
        logger.debug(f"[INTEGRATION] Move undo request for piece {piece_id}")
        
        if not piece_id:
            logger.error("[INTEGRATION ERROR] Move undo missing piece_id")
            return {
                "type": "error",
                "message": "piece_id required",
                "code": "MISSING_PIECE_ID"
            }
        
        try:
            # INTEGRATION POINT: Get current moves from Redis
            stored_moves = await RedisService.get_turn_moves(
                self.game_id,
                self.game.current_turn
            )
            
            logger.debug(f"[INTEGRATION] Current moves for undo: {stored_moves}")
            
            # CHECK: Ensure opponent hasn't submitted yet
            opponent_color = "black" if self.player_color == PlayerColor.WHITE else "white"
            if stored_moves and stored_moves.get(opponent_color):
                logger.warning(f"[INTEGRATION] Cannot undo - opponent already submitted")
                return {
                    "type": "error",
                    "message": "Cannot undo moves after opponent has submitted",
                    "code": "OPPONENT_ALREADY_SUBMITTED"
                }
            
            if not stored_moves or not stored_moves.get(self.player_color.value):
                logger.info(f"[INTEGRATION] No moves to undo for {self.player_color.value}")
                return {
                    "type": "error",
                    "message": "No moves to undo",
                    "code": "NO_MOVES_TO_UNDO"
                }
            
            # INTEGRATION POINT: Remove the specific move
            player_moves = stored_moves[self.player_color.value]
            if piece_id in player_moves:
                del player_moves[piece_id]
                
                logger.debug(f"[INTEGRATION] Updating moves after undo - remaining: {len(player_moves)}")
                
                # CRITICAL: Update stored moves atomically
                await RedisService.store_player_moves(
                    game_id=self.game_id,
                    turn_number=self.game.current_turn,
                    player_color=self.player_color,
                    moves=player_moves
                )
                
                logger.info(f"[INTEGRATION] Move undone successfully for piece {piece_id}")
                
                return {
                    "type": "move:undone",
                    "piece_id": piece_id,
                    "remaining_moves": len(player_moves)
                }
            else:
                logger.warning(f"[INTEGRATION] Move not found for piece {piece_id}")
                return {
                    "type": "error",
                    "message": "Move not found for this piece",
                    "code": "MOVE_NOT_FOUND"
                }
                
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to undo move: {str(e)}\n{traceback.format_exc()}")
            return {
                "type": "error",
                "message": "Failed to undo move",
                "code": "UNDO_ERROR"
            }
    
    async def _handle_turn_confirm(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle turn confirmation.
        
        INTEGRATION NOTES:
        - Used to acknowledge turn results
        - Can trigger next turn start
        - Important for synchronization
        """
        logger.debug(f"[INTEGRATION] Turn confirmation from {self.user_id}")
        
        try:
            # INTEGRATION POINT: Mark player as ready for next turn
            await RedisService.mark_player_ready(
                self.game_id,
                self.game.current_turn,
                self.player_color
            )
            
            logger.info(f"[INTEGRATION] Player {self.player_color.value} marked ready")
            
            # TODO: Check if both players ready and start next turn
            
            return {
                "type": "turn:confirmed",
                "turn_number": self.game.current_turn
            }
            
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to confirm turn: {str(e)}")
            return {
                "type": "error",
                "message": "Failed to confirm turn",
                "code": "TURN_CONFIRM_ERROR"
            }
    
    async def _handle_chat_send(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle chat message.
        
        INTEGRATION NOTES:
        - Messages are ephemeral (not stored)
        - Broadcast to all connected clients for this game
        - Consider adding chat history in Redis with TTL
        """
        chat_message = message.get("message", "")
        
        # VALIDATION: Basic chat message validation
        if not chat_message or len(chat_message) > 500:
            logger.warning(f"[INTEGRATION] Invalid chat message length: {len(chat_message)}")
            return {
                "type": "error",
                "message": "Chat message must be 1-500 characters",
                "code": "INVALID_CHAT_MESSAGE"
            }
        
        logger.debug(f"[INTEGRATION] Broadcasting chat from {self.user_id}")
        
        try:
            # INTEGRATION POINT: Broadcast to all players in game
            await connection_manager.send_to_game(
                self.game_id,
                {
                    "type": "chat:message",
                    "sender": self.user_id,
                    "color": self.player_color.value,
                    "message": chat_message,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
            logger.info(f"[INTEGRATION] Chat message broadcast successfully")
            
            # Return None - sender receives message via broadcast
            return None
            
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to broadcast chat: {str(e)}")
            return {
                "type": "error",
                "message": "Failed to send chat message",
                "code": "CHAT_BROADCAST_ERROR"
            }
    
    async def _handle_resign(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle resignation.
        
        CRITICAL INTEGRATION:
        - Must update game state atomically
        - Clear any pending moves in Redis
        - Notify all connected clients
        - Update player statistics
        """
        logger.info(f"[INTEGRATION] Player {self.user_id} ({self.player_color.value}) resigning")
        
        try:
            # INTEGRATION POINT: Update game state
            self.game.status = "completed"
            self.game.winner = (
                PlayerColor.BLACK if self.player_color == PlayerColor.WHITE 
                else PlayerColor.WHITE
            )
            self.game.victory_reason = f"{self.player_color.value} resigned"
            self.game.completed_at = datetime.utcnow()
            
            # CRITICAL: Persist game state
            await GameService.update_game(self.game)
            logger.info(f"[INTEGRATION] Game state updated - winner: {self.game.winner.value}")
            
            # INTEGRATION POINT: Clean up Redis state
            try:
                await RedisService.cleanup_game(self.game_id)
                logger.debug(f"[INTEGRATION] Redis state cleaned up for game {self.game_id}")
            except Exception as e:
                logger.error(f"[INTEGRATION ERROR] Failed to cleanup Redis: {str(e)}")
                # Continue - this is not critical
            
            # INTEGRATION POINT: Broadcast game end to all players
            await connection_manager.broadcast_game_end(
                self.game_id,
                self.game.winner.value,
                self.game.victory_reason
            )
            logger.info(f"[INTEGRATION] Game end broadcast sent")
            
            return {
                "type": "game:resigned",
                "winner": self.game.winner.value,
                "reason": self.game.victory_reason
            }
            
        except Exception as e:
            logger.error(f"[INTEGRATION ERROR] Failed to process resignation: {str(e)}\n{traceback.format_exc()}")
            return {
                "type": "error",
                "message": "Failed to process resignation",
                "code": "RESIGNATION_ERROR"
            }