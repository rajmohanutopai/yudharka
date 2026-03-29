from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass

from .pieces import Piece, Position
from .board import Board
from .enums import TerrainType, PieceType, Direction


@dataclass
class Move:
    piece_id: str
    from_position: Position
    to_position: Position
    facing: Direction
    
    
@dataclass
class MovementResult:
    piece_id: str
    final_position: Position
    was_pushed_back: bool = False
    collision_occurred: bool = False


class MovementValidator:
    """Validates individual piece movements"""
    
    @staticmethod
    def validate_move(piece: Piece, move: Move, board: Board) -> Tuple[bool, Optional[str]]:
        """Validate if a move is legal according to piece rules"""
        # Check if piece can move
        if piece.type == PieceType.SIEGE_ENGINE:
            return False, "Siege engines cannot move after placement"
        
        # Check basic movement capability
        if not piece.can_move_to(move.to_position):
            return False, "Move exceeds piece movement capabilities"
        
        # Check board bounds
        if not board.is_valid_position(move.to_position):
            return False, "Move goes outside board bounds"
        
        # Check terrain restrictions
        terrain = board.get_terrain_at(move.to_position)
        if not MovementValidator._can_enter_terrain(piece, terrain):
            return False, f"Cannot enter {terrain.value} terrain"
        
        # Check path for pieces that need clear paths
        if MovementValidator._requires_clear_path(piece):
            if not board.is_path_clear(move.from_position, move.to_position):
                return False, "Path is blocked"
        
        # Check river crossing cost
        if terrain == TerrainType.RIVER:
            # For simplicity in MVP, we'll handle this in turn resolution
            pass
        
        # Check shield wall blocking
        if MovementValidator._is_blocked_by_shield_wall(piece, move.to_position, board):
            return False, "Movement blocked by enemy shield wall"
        
        return True, None
    
    @staticmethod
    def _can_enter_terrain(piece: Piece, terrain: TerrainType) -> bool:
        """Check if piece can enter specific terrain"""
        # All pieces can enter most terrain
        if terrain in [TerrainType.PLAINS, TerrainType.HIDDEN, 
                      TerrainType.FOREST, TerrainType.HILL]:
            return True
        
        # Only certain pieces can enter/destroy fortifications
        if terrain == TerrainType.FORTIFICATION:
            return piece.type in [PieceType.SIEGE_ENGINE, PieceType.WAR_ELEPHANT]
        
        # Rivers can be crossed but cost extra movement
        if terrain == TerrainType.RIVER:
            return True
            
        return True
    
    @staticmethod
    def _requires_clear_path(piece: Piece) -> bool:
        """Check if piece requires clear path for movement"""
        # Heavy cavalry charges in straight lines
        if piece.type == PieceType.HEAVY_CAVALRY:
            return True
        # Most pieces can move around obstacles
        return False
    
    @staticmethod
    def _is_blocked_by_shield_wall(piece: Piece, target: Position, 
                                  board: Board) -> bool:
        """Check if movement is blocked by enemy shield wall"""
        enemy_color = piece.owner.value == "white" and "black" or "white"
        
        # Get enemy shield walls
        for wall_group in board.get_infantry_shield_walls(enemy_color):
            wall_positions = {
                board.pieces[pid].position 
                for pid in wall_group
            }
            
            # Check if trying to move through shield wall
            if target in wall_positions:
                # Can't move through enemy shield wall
                return True
                
        return False


class CollisionResolver:
    """Resolves collisions when multiple pieces try to occupy same square"""
    
    @staticmethod
    def resolve_collisions(moves: Dict[str, Move], board: Board) -> Dict[str, MovementResult]:
        """Resolve all movement collisions for a turn"""
        results = {}
        
        # Group moves by destination
        destinations: Dict[Tuple[int, int], List[str]] = {}
        for piece_id, move in moves.items():
            dest = move.to_position.to_tuple()
            if dest not in destinations:
                destinations[dest] = []
            destinations[dest].append(piece_id)
        
        # Process each destination
        for dest_tuple, piece_ids in destinations.items():
            dest_pos = Position.from_tuple(dest_tuple)
            
            # Check for stationary piece at destination
            stationary_piece = board.get_piece_at(dest_pos)
            if stationary_piece and stationary_piece.id not in moves:
                # Stationary piece holds position, all moving pieces pushed back
                for pid in piece_ids:
                    piece = board.pieces[pid]
                    results[pid] = MovementResult(
                        piece_id=pid,
                        final_position=piece.position,  # Stay at original position
                        was_pushed_back=True,
                        collision_occurred=True
                    )
            elif len(piece_ids) == 1:
                # No collision, piece moves normally
                pid = piece_ids[0]
                results[pid] = MovementResult(
                    piece_id=pid,
                    final_position=dest_pos,
                    was_pushed_back=False,
                    collision_occurred=False
                )
            else:
                # Multiple pieces trying to move to same square
                results.update(
                    CollisionResolver._resolve_multi_collision(
                        piece_ids, moves, board
                    )
                )
        
        return results
    
    @staticmethod
    def _resolve_multi_collision(piece_ids: List[str], moves: Dict[str, Move], 
                               board: Board) -> Dict[str, MovementResult]:
        """Resolve collision between multiple moving pieces"""
        results = {}
        
        # Calculate attack values for each piece
        piece_attacks = []
        for pid in piece_ids:
            piece = board.pieces[pid]
            move = moves[pid]
            
            # Calculate attack direction to destination
            # (In a collision, pieces attack each other)
            attack_power = piece.get_attack_points()
            piece_attacks.append((pid, attack_power))
        
        # Sort by attack power
        piece_attacks.sort(key=lambda x: x[1], reverse=True)
        
        # Check for ties at highest attack
        max_attack = piece_attacks[0][1]
        tied_pieces = [p for p in piece_attacks if p[1] == max_attack]
        
        if len(tied_pieces) == 1:
            # Clear winner
            winner_id = tied_pieces[0][0]
            winner_move = moves[winner_id]
            
            results[winner_id] = MovementResult(
                piece_id=winner_id,
                final_position=winner_move.to_position,
                was_pushed_back=False,
                collision_occurred=True
            )
            
            # Others pushed back
            for pid, _ in piece_attacks:
                if pid != winner_id:
                    piece = board.pieces[pid]
                    results[pid] = MovementResult(
                        piece_id=pid,
                        final_position=piece.position,
                        was_pushed_back=True,
                        collision_occurred=True
                    )
        else:
            # Tie - all pieces pushed back
            for pid in piece_ids:
                piece = board.pieces[pid]
                results[pid] = MovementResult(
                    piece_id=pid,
                    final_position=piece.position,
                    was_pushed_back=True,
                    collision_occurred=True
                )
        
        return results
    
    @staticmethod
    def apply_special_movements(board: Board, movement_results: Dict[str, MovementResult],
                              moves: Dict[str, Move]) -> None:
        """Apply special movement effects like cavalry charge push"""
        for piece_id, result in movement_results.items():
            if result.was_pushed_back or piece_id not in moves:
                continue
                
            piece = board.pieces[piece_id]
            move = moves[piece_id]
            
            # Heavy Cavalry charge push
            if piece.type == PieceType.HEAVY_CAVALRY:
                distance = max(
                    abs(move.to_position.row - move.from_position.row),
                    abs(move.to_position.col - move.from_position.col)
                )
                
                if distance == 2:
                    # Find direction of charge
                    dr = move.to_position.row - move.from_position.row
                    dc = move.to_position.col - move.from_position.col
                    if dr != 0:
                        dr = dr // abs(dr)
                    if dc != 0:
                        dc = dc // abs(dc)
                    
                    # Check for enemy piece to push
                    target_pos = Position(
                        move.to_position.row + dr,
                        move.to_position.col + dc
                    )
                    
                    if board.is_valid_position(target_pos):
                        target_piece = board.get_piece_at(target_pos)
                        if target_piece and target_piece.owner != piece.owner:
                            # Push the piece back
                            push_pos = Position(
                                target_pos.row + dr,
                                target_pos.col + dc
                            )
                            if board.is_valid_position(push_pos) and not board.get_piece_at(push_pos):
                                target_piece.position = push_pos