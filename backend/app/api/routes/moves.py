from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime

from ...core.models.game import MovesSubmissionRequest, MoveModel
from ...core.game_engine import (
    Board, Move, Position, Direction, PlayerColor,
    GameStatus, TurnMoves, TurnResolver
)
from ...core.services.game_service import GameService
from ...core.services.redis_service import RedisService
from .auth import get_current_user, UserInfo

router = APIRouter()


@router.post("/{game_id}/moves")
async def submit_moves(
    game_id: str,
    request: MovesSubmissionRequest,
    current_user: UserInfo = Depends(get_current_user)
):
    """Submit moves for the current turn"""
    # Get game
    game = await GameService.get_game(game_id)
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )
    
    # Verify game is active
    if game.status != GameStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Game is not active"
        )
    
    # Determine player color
    if current_user.uid == game.white_player_id:
        player_color = PlayerColor.WHITE
    elif current_user.uid == game.black_player_id:
        player_color = PlayerColor.BLACK
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a player in this game"
        )
    
    # Verify it's planning phase
    turn_state = await GameService.get_turn_state(game_id)
    if not turn_state or turn_state.get("phase") != "planning":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not in planning phase"
        )
    
    # Convert moves to engine format
    engine_moves = {}
    for move in request.moves:
        engine_moves[move.piece_id] = Move(
            piece_id=move.piece_id,
            from_position=Position(move.from_position.row, move.from_position.col),
            to_position=Position(move.to_position.row, move.to_position.col),
            facing=Direction(move.facing)
        )
    
    # Store moves in Redis
    await RedisService.store_player_moves(
        game_id=game_id,
        turn_number=game.current_turn,
        player_color=player_color,
        moves=engine_moves
    )
    
    # Check if both players have submitted moves
    stored_moves = await RedisService.get_turn_moves(game_id, game.current_turn)
    
    if stored_moves and stored_moves.get("white") and stored_moves.get("black"):
        # Both players submitted - trigger turn resolution
        await GameService.trigger_turn_resolution(game_id)
    
    return {
        "message": "Moves submitted successfully",
        "moves_count": len(request.moves),
        "waiting_for_opponent": not (stored_moves and stored_moves.get("white") and stored_moves.get("black"))
    }


@router.get("/{game_id}/moves/status")
async def get_moves_status(
    game_id: str,
    current_user: UserInfo = Depends(get_current_user)
):
    """Get current turn move submission status"""
    game = await GameService.get_game(game_id)
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )
    
    # Verify user is a player
    if current_user.uid not in [game.white_player_id, game.black_player_id]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a player in this game"
        )
    
    # Get turn state
    turn_state = await GameService.get_turn_state(game_id)
    if not turn_state:
        return {
            "phase": "unknown",
            "turn_number": game.current_turn,
            "moves_submitted": False
        }
    
    # Get submitted moves status
    stored_moves = await RedisService.get_turn_moves(game_id, game.current_turn)
    
    player_color = PlayerColor.WHITE if current_user.uid == game.white_player_id else PlayerColor.BLACK
    opponent_color = PlayerColor.BLACK if player_color == PlayerColor.WHITE else PlayerColor.WHITE
    
    return {
        "phase": turn_state.get("phase"),
        "turn_number": game.current_turn,
        "time_remaining": turn_state.get("time_remaining"),
        "your_moves_submitted": bool(stored_moves and stored_moves.get(player_color.value)),
        "opponent_moves_submitted": bool(stored_moves and stored_moves.get(opponent_color.value))
    }


@router.delete("/{game_id}/moves/{piece_id}")
async def undo_move(
    game_id: str,
    piece_id: str,
    current_user: UserInfo = Depends(get_current_user)
):
    """Undo a specific piece's move"""
    game = await GameService.get_game(game_id)
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )
    
    # Determine player color
    if current_user.uid == game.white_player_id:
        player_color = PlayerColor.WHITE
    elif current_user.uid == game.black_player_id:
        player_color = PlayerColor.BLACK
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a player in this game"
        )
    
    # Get current moves
    stored_moves = await RedisService.get_turn_moves(game_id, game.current_turn)
    if not stored_moves or not stored_moves.get(player_color.value):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No moves found to undo"
        )
    
    # Remove the specific move
    player_moves = stored_moves[player_color.value]
    if piece_id in player_moves:
        del player_moves[piece_id]
        
        # Update stored moves
        await RedisService.store_player_moves(
            game_id=game_id,
            turn_number=game.current_turn,
            player_color=player_color,
            moves=player_moves
        )
        
        return {"message": f"Move for piece {piece_id} undone"}
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Move not found for this piece"
        )