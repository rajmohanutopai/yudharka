from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from .board import Board
from .pieces import Piece, Position
from .movement import Move, MovementValidator, CollisionResolver, MovementResult
from .combat import CombatResolver, Combat, CombatResult
from .enums import PlayerColor, PieceType, Direction, TerrainType


@dataclass
class TurnMoves:
    white_moves: Dict[str, Move] = field(default_factory=dict)
    black_moves: Dict[str, Move] = field(default_factory=dict)
    turn_number: int = 1
    submitted_at: Dict[PlayerColor, Optional[datetime]] = field(default_factory=dict)


@dataclass
class TurnResult:
    turn_number: int
    movements: Dict[str, MovementResult]
    combats: List[CombatResult]
    special_effects: List[str]
    new_board_state: Board
    winner: Optional[PlayerColor] = None
    victory_reason: Optional[str] = None


@dataclass
class SpecialEffect:
    description: str
    piece_id: str
    effect_type: str


class TurnResolver:
    """Handles simultaneous turn resolution"""
    
    @staticmethod
    def resolve_turn(board: Board, turn_moves: TurnMoves) -> TurnResult:
        """Main turn resolution logic"""
        # Create a working copy of the board
        working_board = board.clone()
        
        # Combine all moves
        all_moves = {**turn_moves.white_moves, **turn_moves.black_moves}
        
        # 1. Validate all moves
        valid_moves = TurnResolver._validate_all_moves(all_moves, working_board)
        
        # 2. Update piece states before movement
        TurnResolver._update_pre_movement_states(working_board, valid_moves)
        
        # 3. Resolve movement and collisions
        movement_results = CollisionResolver.resolve_collisions(valid_moves, working_board)
        
        # 4. Apply movements to board
        TurnResolver._apply_movements(working_board, movement_results, valid_moves)
        
        # 5. Apply special movement effects
        CollisionResolver.apply_special_movements(working_board, movement_results, valid_moves)
        
        # 6. Process special abilities (War Elephant push, etc.)
        special_effects = TurnResolver._process_special_abilities(working_board)
        
        # 7. Identify and resolve combats
        combats = CombatResolver.identify_combats(working_board)
        combat_results = CombatResolver.resolve_combats(combats, working_board)
        
        # 8. Update piece states after combat
        TurnResolver._update_post_combat_states(working_board, turn_moves)
        
        # 9. Check victory conditions
        winner, victory_reason = TurnResolver._check_victory_conditions(working_board)
        
        return TurnResult(
            turn_number=turn_moves.turn_number,
            movements=movement_results,
            combats=combat_results,
            special_effects=[e.description for e in special_effects],
            new_board_state=working_board,
            winner=winner,
            victory_reason=victory_reason
        )
    
    @staticmethod
    def _validate_all_moves(moves: Dict[str, Move], board: Board) -> Dict[str, Move]:
        """Validate all submitted moves"""
        valid_moves = {}
        
        for piece_id, move in moves.items():
            if piece_id not in board.pieces:
                continue
                
            piece = board.pieces[piece_id]
            if not piece.is_alive:
                continue
            
            # Validate move
            is_valid, _ = MovementValidator.validate_move(piece, move, board)
            if is_valid:
                valid_moves[piece_id] = move
        
        return valid_moves
    
    @staticmethod
    def _update_pre_movement_states(board: Board, moves: Dict[str, Move]) -> None:
        """Update piece states before movement"""
        # Mark all pieces as potentially moving
        for piece in board.pieces.values():
            piece.stationary_this_turn = piece.id not in moves
            
        # Update siege engine charge
        for piece in board.pieces.values():
            if piece.type == PieceType.SIEGE_ENGINE and piece.is_alive:
                if piece.siege_charge_turns < 3:
                    piece.siege_charge_turns += 1
    
    @staticmethod
    def _apply_movements(board: Board, movement_results: Dict[str, MovementResult],
                        moves: Dict[str, Move]) -> None:
        """Apply movement results to board"""
        for piece_id, result in movement_results.items():
            if piece_id not in board.pieces:
                continue
                
            piece = board.pieces[piece_id]
            if not result.was_pushed_back:
                # Update position
                piece.position = result.final_position
                piece.has_moved = True
                
                # Update facing
                if piece_id in moves:
                    piece.facing = moves[piece_id].facing
    
    @staticmethod
    def _process_special_abilities(board: Board) -> List[SpecialEffect]:
        """Process special abilities like War Elephant push"""
        effects = []
        
        for piece in board.pieces.values():
            if not piece.is_alive:
                continue
                
            # War Elephant push effect
            if piece.type == PieceType.WAR_ELEPHANT and piece.has_moved:
                adjacent = board.get_adjacent_pieces(piece.position)
                for adj_piece in adjacent:
                    if adj_piece.owner != piece.owner:
                        # Push enemy piece away
                        push_dir = TurnResolver._get_push_direction(
                            piece.position, adj_piece.position
                        )
                        new_pos = Position(
                            adj_piece.position.row + push_dir[0],
                            adj_piece.position.col + push_dir[1]
                        )
                        
                        if board.is_valid_position(new_pos) and not board.get_piece_at(new_pos):
                            adj_piece.position = new_pos
                            effects.append(SpecialEffect(
                                description=f"War Elephant pushes {adj_piece.type.value}",
                                piece_id=piece.id,
                                effect_type="war_elephant_push"
                            ))
        
        return effects
    
    @staticmethod
    def _update_post_combat_states(board: Board, turn_moves: TurnMoves) -> None:
        """Update piece states after combat resolution"""
        # Reset has_moved flag for next turn
        for piece in board.pieces.values():
            piece.has_moved = False
            
        # Update terrain (destroy fortifications if needed)
        positions_to_check = []
        for piece in board.pieces.values():
            if piece.is_alive and piece.type in [PieceType.SIEGE_ENGINE, PieceType.WAR_ELEPHANT]:
                positions_to_check.append(piece.position)
        
        for pos in positions_to_check:
            if board.is_fortification_destroyed(pos):
                # Remove fortification
                pos_tuple = pos.to_tuple()
                if pos_tuple in board.terrain:
                    del board.terrain[pos_tuple]
    
    @staticmethod
    def _check_victory_conditions(board: Board) -> Tuple[Optional[PlayerColor], Optional[str]]:
        """Check if game has ended"""
        # Check if any king is captured
        white_king = None
        black_king = None
        
        for piece in board.pieces.values():
            if piece.type == PieceType.KING and piece.is_alive:
                if piece.owner == PlayerColor.WHITE:
                    white_king = piece
                elif piece.owner == PlayerColor.BLACK:
                    black_king = piece
        
        if not white_king:
            return PlayerColor.BLACK, "White king captured"
        if not black_king:
            return PlayerColor.WHITE, "Black king captured"
        
        # Check for stalemate (no valid moves)
        # This would require more complex logic to implement fully
        
        return None, None
    
    @staticmethod
    def _get_push_direction(from_pos: Position, to_pos: Position) -> Tuple[int, int]:
        """Get direction to push a piece"""
        dr = to_pos.row - from_pos.row
        dc = to_pos.col - from_pos.col
        
        # Normalize
        if dr != 0:
            dr = dr // abs(dr)
        if dc != 0:
            dc = dc // abs(dc)
            
        return (dr, dc)