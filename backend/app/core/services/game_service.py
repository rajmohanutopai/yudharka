from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import asyncio
import logging

from ..models.game import GameModel
from ..game_engine import (
    Board, TurnMoves, TurnResolver, PlayerColor,
    Move, Position, Direction
)
from .redis_service import RedisService
from .firestore_service import FirestoreService
from .broadcast_service import BroadcastService

logger = logging.getLogger(__name__)


class GameService:
    """Service for game operations"""
    
    @classmethod
    async def create_game(cls, game: GameModel) -> GameModel:
        """Create a new game"""
        # Save to Firestore
        await FirestoreService.save_game(game)
        
        # Cache in Redis
        await RedisService.set_game_state(game.id, game.model_dump() if hasattr(game, 'model_dump') else game.dict())
        
        logger.info(f"Created game {game.id}")
        return game
    
    @classmethod
    async def get_game(cls, game_id: str) -> Optional[GameModel]:
        """Get game by ID"""
        logger.info(f"[GAME SERVICE] Getting game: {game_id}")
        
        # Try Redis first
        logger.debug(f"[GAME SERVICE] Checking Redis cache for game {game_id}")
        try:
            cached = await RedisService.get_game_state(game_id)
            if cached:
                logger.info(f"[GAME SERVICE] Game {game_id} found in Redis cache")
                return GameModel(**cached)
            else:
                logger.info(f"[GAME SERVICE] Game {game_id} not in Redis cache")
        except Exception as e:
            logger.error(f"[GAME SERVICE] Redis error: {str(e)}")
        
        # Fallback to Firestore
        logger.info(f"[GAME SERVICE] Fetching game {game_id} from Firestore")
        try:
            game = await FirestoreService.get_game(game_id)
            if game:
                logger.info(f"[GAME SERVICE] Game {game_id} found in Firestore, caching in Redis")
                # Update cache
                await RedisService.set_game_state(game_id, game.model_dump() if hasattr(game, 'model_dump') else game.dict())
            else:
                logger.warning(f"[GAME SERVICE] Game {game_id} not found in Firestore")
            
            return game
        except Exception as e:
            logger.error(f"[GAME SERVICE ERROR] Failed to get game from Firestore: {str(e)}")
            raise
    
    @classmethod
    async def update_game(cls, game: GameModel):
        """Update game state"""
        # Update both Redis and Firestore
        await RedisService.set_game_state(game.id, game.model_dump() if hasattr(game, 'model_dump') else game.dict())
        await FirestoreService.save_game(game)
    
    @classmethod
    async def get_turn_state(cls, game_id: str) -> Optional[Dict[str, Any]]:
        """Get current turn state"""
        return await RedisService.get_turn_state(game_id)
    
    @classmethod
    async def start_turn_timer(cls, game_id: str, duration_seconds: int):
        """Start timer for a new turn"""
        game = await cls.get_game(game_id)
        if not game:
            return
        
        # Set timer in Redis
        await RedisService.set_turn_timer(game_id, game.current_turn, duration_seconds)
        
        # Broadcast turn start
        await BroadcastService.broadcast_turn_start(
            game_id,
            game.current_turn,
            int((datetime.now(timezone.utc).timestamp() + duration_seconds) * 1000)
        )
        
        # Schedule turn resolution
        asyncio.create_task(cls._schedule_turn_resolution(game_id, duration_seconds))
    
    @classmethod
    async def _schedule_turn_resolution(cls, game_id: str, delay_seconds: int):
        """Schedule automatic turn resolution after timer expires"""
        await asyncio.sleep(delay_seconds)
        await cls.trigger_turn_resolution(game_id)
    
    @classmethod
    async def trigger_turn_resolution(cls, game_id: str):
        """Trigger turn resolution"""
        game = await cls.get_game(game_id)
        if not game or game.status != "active":
            return
        
        # Get moves from Redis
        stored_moves = await RedisService.get_turn_moves(game_id, game.current_turn)
        if not stored_moves:
            logger.warning(f"No moves found for game {game_id} turn {game.current_turn}")
            return
        
        # Convert to game engine format
        turn_moves = TurnMoves(turn_number=game.current_turn)
        
        # Process white moves
        if stored_moves.get("white"):
            for piece_id, move_data in stored_moves["white"].items():
                move = Move(
                    piece_id=piece_id,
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
                turn_moves.white_moves[piece_id] = move
        
        # Process black moves
        if stored_moves.get("black"):
            for piece_id, move_data in stored_moves["black"].items():
                move = Move(
                    piece_id=piece_id,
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
                turn_moves.black_moves[piece_id] = move
        
        # Convert game model to engine board
        board = cls._game_model_to_board(game)
        
        # Resolve turn
        turn_result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Update game state
        game.board_state = cls._board_to_model(turn_result.new_board_state)
        game.current_turn += 1
        
        # Check for game end
        if turn_result.winner:
            game.status = "completed"
            game.winner = turn_result.winner
            game.victory_reason = turn_result.victory_reason
            game.completed_at = datetime.now(timezone.utc)
        
        # Save updated game
        await cls.update_game(game)
        
        # Broadcast results
        result_data = {
            "turn_number": turn_result.turn_number,
            "movements": [
                {
                    "piece_id": piece_id,
                    "final_position": {
                        "row": result.final_position.row,
                        "col": result.final_position.col
                    },
                    "was_pushed_back": result.was_pushed_back
                }
                for piece_id, result in turn_result.movements.items()
            ],
            "combats": [
                {
                    "attacker_id": combat.combat.attacker_id,
                    "defender_id": combat.combat.defender_id,
                    "captured_piece_id": combat.captured_piece_id,
                    "war_elephant_switched": combat.war_elephant_switched
                }
                for combat in turn_result.combats
            ],
            "special_effects": turn_result.special_effects,
            "new_board_state": game.board_state.model_dump() if hasattr(game.board_state, 'model_dump') else game.board_state.dict()
        }
        
        await BroadcastService.broadcast_turn_resolution(game_id, result_data)
        
        # Handle game end
        if turn_result.winner:
            await BroadcastService.broadcast_game_end(
                game_id,
                turn_result.winner.value,
                turn_result.victory_reason
            )
        else:
            # Start next turn
            await cls.start_turn_timer(game_id, game.turn_time_seconds)
    
    @classmethod
    def _game_model_to_board(cls, game: GameModel) -> Board:
        """Convert game model to engine board"""
        board = Board()
        
        # Add pieces
        for piece_model in game.board_state.pieces:
            from ..game_engine import Piece, PieceType, PlayerColor, Direction
            
            piece = Piece(
                id=piece_model.id,
                type=PieceType(piece_model.type),
                owner=PlayerColor(piece_model.owner),
                position=Position(piece_model.position.row, piece_model.position.col),
                facing=Direction(piece_model.facing),
                is_alive=piece_model.is_alive,
                siege_charge_turns=piece_model.siege_charge_turns,
                damage_taken=piece_model.damage_taken
            )
            board.pieces[piece.id] = piece
        
        # Add terrain
        for terrain_model in game.board_state.terrain:
            from ..game_engine import TerrainTile, TerrainType
            
            pos_tuple = (terrain_model.position.row, terrain_model.position.col)
            board.terrain[pos_tuple] = TerrainTile(
                position=Position(terrain_model.position.row, terrain_model.position.col),
                type=TerrainType(terrain_model.type)
            )
        
        return board
    
    @classmethod
    def _board_to_model(cls, board: Board) -> Dict[str, Any]:
        """Convert engine board to model format"""
        return {
            "pieces": [
                {
                    "id": piece.id,
                    "type": piece.type.value,
                    "owner": piece.owner.value,
                    "position": {"row": piece.position.row, "col": piece.position.col},
                    "facing": piece.facing.value,
                    "is_alive": piece.is_alive,
                    "siege_charge_turns": piece.siege_charge_turns,
                    "damage_taken": piece.damage_taken
                }
                for piece in board.pieces.values()
            ],
            "terrain": [
                {
                    "position": {"row": tile.position.row, "col": tile.position.col},
                    "type": tile.type.value
                }
                for tile in board.terrain.values()
            ]
        }