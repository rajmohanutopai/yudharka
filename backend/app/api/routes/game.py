from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from datetime import datetime, timezone
import uuid
import logging

from ...core.models.game import (
    GameModel, GameCreateRequest, GameStateResponse, BoardStateModel
)
from ...core.game_engine import (
    Board, Piece, Position, PieceType, PlayerColor, 
    GameStatus, Direction, TerrainType, TerrainTile
)
from ...core.services.game_service import GameService
from .auth import get_current_user, UserInfo
from ...core.utils.constants import (
    LOG_API, LOG_ERROR, ERROR_NOT_FOUND
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=GameModel)
async def create_game(
    request: GameCreateRequest,
    current_user: UserInfo = Depends(get_current_user)
):
    """Create a new game"""
    # Verify user is one of the players
    if current_user.uid not in [request.white_player_id, request.black_player_id]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be one of the players to create a game"
        )
    
    # Create initial board setup
    board = create_initial_board()
    
    # Convert to model
    board_state = BoardStateModel(
        pieces=[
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
        terrain=[]  # Will be added during setup phase
    )
    
    # Create game
    game = GameModel(
        id=str(uuid.uuid4()),
        white_player_id=request.white_player_id,
        black_player_id=request.black_player_id,
        status=GameStatus.SETUP,
        current_turn=0,
        board_state=board_state,
        turn_time_seconds=request.turn_time_seconds,
        created_at=datetime.now(timezone.utc)
    )
    
    # Save to database
    await GameService.create_game(game)
    
    return game


@router.get("/{game_id}", response_model=GameStateResponse)
async def get_game(
    game_id: str,
    current_user: UserInfo = Depends(get_current_user)
):
    """Get current game state"""
    game = await GameService.get_game(game_id)
    
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )
    
    # Determine player color
    if current_user.uid == game.white_player_id:
        your_color = PlayerColor.WHITE
    elif current_user.uid == game.black_player_id:
        your_color = PlayerColor.BLACK
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a player in this game"
        )
    
    # Calculate time remaining if game is active
    time_remaining = None
    can_submit_moves = False
    
    if game.status == GameStatus.ACTIVE:
        # Check if in planning phase and calculate time
        turn_state = await GameService.get_turn_state(game_id)
        if turn_state:
            time_remaining = turn_state.get("time_remaining")
            can_submit_moves = turn_state.get("phase") == "planning"
    
    return GameStateResponse(
        game=game,
        your_color=your_color,
        time_remaining=time_remaining,
        can_submit_moves=can_submit_moves
    )


@router.post("/{game_id}/start")
async def start_game(
    game_id: str,
    current_user: UserInfo = Depends(get_current_user)
):
    """Start the game (transition from setup to active)"""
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
            detail="Only players can start the game"
        )
    
    # Verify game is in setup phase
    if game.status != GameStatus.SETUP:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Game is not in setup phase"
        )
    
    # Update game status
    game.status = GameStatus.ACTIVE
    game.current_turn = 1
    game.started_at = datetime.now(timezone.utc)
    
    await GameService.update_game(game)
    
    # Start the first turn timer
    await GameService.start_turn_timer(game_id, game.turn_time_seconds)
    
    return {"message": "Game started", "current_turn": 1}


@router.post("/{game_id}/resign")
async def resign_game(
    game_id: str,
    current_user: UserInfo = Depends(get_current_user)
):
    """Resign from the game"""
    game = await GameService.get_game(game_id)
    
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )
    
    # Determine which player is resigning
    if current_user.uid == game.white_player_id:
        winner = PlayerColor.BLACK
        reason = "White resigned"
    elif current_user.uid == game.black_player_id:
        winner = PlayerColor.WHITE
        reason = "Black resigned"
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a player in this game"
        )
    
    # Update game
    game.status = GameStatus.COMPLETED
    game.winner = winner
    game.victory_reason = reason
    game.completed_at = datetime.now(timezone.utc)
    
    await GameService.update_game(game)
    
    return {"message": f"Game resigned. {winner.value} wins!"}


def create_initial_board() -> Board:
    """Create initial board setup with default piece positions"""
    board = Board()
    
    # White pieces (bottom two rows)
    white_pieces = [
        # Back row
        Piece(type=PieceType.WAR_ELEPHANT, owner=PlayerColor.WHITE, 
              position=Position(8, 0), facing=Direction.NORTH),
        Piece(type=PieceType.SIEGE_ENGINE, owner=PlayerColor.WHITE,
              position=Position(8, 2), facing=Direction.NORTH),
        
        # Front row
        Piece(type=PieceType.INFANTRY, owner=PlayerColor.WHITE,
              position=Position(9, 0), facing=Direction.NORTH),
        Piece(type=PieceType.ARCHER, owner=PlayerColor.WHITE,
              position=Position(9, 1), facing=Direction.NORTH),
        Piece(type=PieceType.HEAVY_CAVALRY, owner=PlayerColor.WHITE,
              position=Position(9, 2), facing=Direction.NORTH),
        Piece(type=PieceType.KING, owner=PlayerColor.WHITE,
              position=Position(9, 3), facing=Direction.NORTH),
        Piece(type=PieceType.LIGHT_CAVALRY, owner=PlayerColor.WHITE,
              position=Position(9, 4), facing=Direction.NORTH),
        Piece(type=PieceType.ARCHER, owner=PlayerColor.WHITE,
              position=Position(9, 5), facing=Direction.NORTH),
        Piece(type=PieceType.INFANTRY, owner=PlayerColor.WHITE,
              position=Position(9, 6), facing=Direction.NORTH),
    ]
    
    # Black pieces (top two rows)
    black_pieces = [
        # Front row
        Piece(type=PieceType.INFANTRY, owner=PlayerColor.BLACK,
              position=Position(0, 0), facing=Direction.SOUTH),
        Piece(type=PieceType.ARCHER, owner=PlayerColor.BLACK,
              position=Position(0, 1), facing=Direction.SOUTH),
        Piece(type=PieceType.HEAVY_CAVALRY, owner=PlayerColor.BLACK,
              position=Position(0, 2), facing=Direction.SOUTH),
        Piece(type=PieceType.KING, owner=PlayerColor.BLACK,
              position=Position(0, 3), facing=Direction.SOUTH),
        Piece(type=PieceType.LIGHT_CAVALRY, owner=PlayerColor.BLACK,
              position=Position(0, 4), facing=Direction.SOUTH),
        Piece(type=PieceType.ARCHER, owner=PlayerColor.BLACK,
              position=Position(0, 5), facing=Direction.SOUTH),
        Piece(type=PieceType.INFANTRY, owner=PlayerColor.BLACK,
              position=Position(0, 6), facing=Direction.SOUTH),
        
        # Back row
        Piece(type=PieceType.WAR_ELEPHANT, owner=PlayerColor.BLACK,
              position=Position(1, 0), facing=Direction.SOUTH),
        Piece(type=PieceType.SIEGE_ENGINE, owner=PlayerColor.BLACK,
              position=Position(1, 2), facing=Direction.SOUTH),
    ]
    
    # Add all pieces to board
    for piece in white_pieces + black_pieces:
        board.pieces[piece.id] = piece
    
    return board