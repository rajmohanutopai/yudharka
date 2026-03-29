from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass

from .pieces import Piece, Position
from .board import Board
from .enums import PieceType, Direction, TerrainType


@dataclass
class Combat:
    attacker_id: str
    defender_id: str
    is_ranged: bool = False
    attack_points: int = 0
    defense_points: int = 0
    attacker_wins: bool = False


@dataclass
class CombatResult:
    combat: Combat
    captured_piece_id: Optional[str] = None
    war_elephant_switched: bool = False


class CombatResolver:
    """Handles all combat resolution including directional attacks"""
    
    @staticmethod
    def identify_combats(board: Board, movement_applied: bool = True) -> List[Combat]:
        """Identify all combats that will occur this turn"""
        combats = []
        processed_pairs = set()
        
        for piece in board.pieces.values():
            if not piece.is_alive:
                continue
                
            # Check for melee attacks
            combats.extend(
                CombatResolver._get_melee_combats(piece, board, processed_pairs)
            )
            
            # Check for ranged attacks
            combats.extend(
                CombatResolver._get_ranged_combats(piece, board, processed_pairs)
            )
        
        return combats
    
    @staticmethod
    def _get_melee_combats(attacker: Piece, board: Board, 
                          processed_pairs: Set[Tuple[str, str]]) -> List[Combat]:
        """Get all melee combats for a piece"""
        combats = []
        
        # Check all adjacent squares
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                    
                target_pos = Position(
                    attacker.position.row + dr,
                    attacker.position.col + dc
                )
                
                if not board.is_valid_position(target_pos):
                    continue
                    
                defender = board.get_piece_at(target_pos)
                if not defender or defender.owner == attacker.owner:
                    continue
                
                # Avoid duplicate combats
                pair = tuple(sorted([attacker.id, defender.id]))
                if pair in processed_pairs:
                    continue
                processed_pairs.add(pair)
                
                # Calculate combat
                attack_dir = CombatResolver._get_attack_direction(
                    attacker.position, defender.position
                )
                defense_dir = CombatResolver._get_opposite_direction(attack_dir)
                
                attack_points = CombatResolver._calculate_attack_points(
                    attacker, board, is_ranged=False
                )
                defense_points = defender.get_defense_points(defense_dir)
                
                combats.append(Combat(
                    attacker_id=attacker.id,
                    defender_id=defender.id,
                    is_ranged=False,
                    attack_points=attack_points,
                    defense_points=defense_points,
                    attacker_wins=attack_points > defense_points
                ))
        
        return combats
    
    @staticmethod
    def _get_ranged_combats(attacker: Piece, board: Board,
                           processed_pairs: Set[Tuple[str, str]]) -> List[Combat]:
        """Get ranged combat for archers and siege engines"""
        combats = []
        
        # Only certain pieces can make ranged attacks
        if attacker.type == PieceType.ARCHER:
            # Archer ranged attack
            for direction in [Direction.NORTH, Direction.EAST, 
                            Direction.SOUTH, Direction.WEST]:
                target = CombatResolver._get_ranged_target(
                    attacker, board, direction, max_range=2
                )
                if target:
                    pair = tuple(sorted([attacker.id, target.id]))
                    if pair not in processed_pairs:
                        processed_pairs.add(pair)
                        
                        defense_dir = CombatResolver._get_opposite_direction(direction)
                        combats.append(Combat(
                            attacker_id=attacker.id,
                            defender_id=target.id,
                            is_ranged=True,
                            attack_points=3,  # Archer ranged attack
                            defense_points=target.get_defense_points(defense_dir),
                            attacker_wins=3 > target.get_defense_points(defense_dir)
                        ))
                        break  # Archer can only shoot one target
                        
        elif attacker.type == PieceType.SIEGE_ENGINE and attacker.siege_charge_turns >= 3:
            # Siege engine ranged attack
            for direction in [Direction.NORTH, Direction.EAST,
                            Direction.SOUTH, Direction.WEST]:
                target = CombatResolver._get_ranged_target(
                    attacker, board, direction, min_range=4
                )
                if target:
                    pair = tuple(sorted([attacker.id, target.id]))
                    if pair not in processed_pairs:
                        processed_pairs.add(pair)
                        
                        defense_dir = CombatResolver._get_opposite_direction(direction)
                        combats.append(Combat(
                            attacker_id=attacker.id,
                            defender_id=target.id,
                            is_ranged=True,
                            attack_points=8,  # Siege engine attack
                            defense_points=target.get_defense_points(defense_dir),
                            attacker_wins=True  # Siege engines always win
                        ))
                        break  # Siege engine shoots one target
        
        return combats
    
    @staticmethod
    def _get_ranged_target(attacker: Piece, board: Board, direction: Direction,
                          max_range: Optional[int] = None, 
                          min_range: Optional[int] = None) -> Optional[Piece]:
        """Find ranged target in given direction"""
        dr, dc = CombatResolver._direction_to_delta(direction)
        
        current_pos = Position(
            attacker.position.row + dr,
            attacker.position.col + dc
        )
        distance = 1
        
        while board.is_valid_position(current_pos):
            # Check range limits
            if max_range and distance > max_range:
                break
            if min_range and distance < min_range:
                current_pos.row += dr
                current_pos.col += dc
                distance += 1
                continue
            
            # Check for target
            target = board.get_piece_at(current_pos)
            if target and target.owner != attacker.owner:
                # Check line of sight
                if board.has_line_of_sight(attacker.position, current_pos):
                    return target
                else:
                    return None  # Blocked
            
            current_pos.row += dr
            current_pos.col += dc
            distance += 1
        
        return None
    
    @staticmethod
    def resolve_combats(combats: List[Combat], board: Board) -> List[CombatResult]:
        """Resolve all combats and determine casualties"""
        results = []
        captured_pieces = set()
        
        # Group combats by defender
        defender_combats: Dict[str, List[Combat]] = {}
        for combat in combats:
            if combat.defender_id not in defender_combats:
                defender_combats[combat.defender_id] = []
            defender_combats[combat.defender_id].append(combat)
        
        # Resolve each defender's combats
        for defender_id, attacks in defender_combats.items():
            defender = board.pieces[defender_id]
            
            # Sum all attack points against this defender
            total_attack = sum(c.attack_points for c in attacks)
            defense = attacks[0].defense_points  # Defense is same for all attacks
            
            if total_attack > defense:
                # Defender is captured
                captured_pieces.add(defender_id)
                
                # Handle War Elephant switching sides
                if defender.type == PieceType.WAR_ELEPHANT:
                    defender.damage_taken += 1
                    if defender.damage_taken >= 3:
                        # Switch sides instead of being captured
                        defender.owner = attacks[0].attacker_id  # Switch to attacker's side
                        defender.damage_taken = 0
                        results.append(CombatResult(
                            combat=attacks[0],
                            captured_piece_id=None,
                            war_elephant_switched=True
                        ))
                        captured_pieces.remove(defender_id)  # Not actually captured
                    else:
                        results.append(CombatResult(
                            combat=attacks[0],
                            captured_piece_id=defender_id
                        ))
                else:
                    results.append(CombatResult(
                        combat=attacks[0],
                        captured_piece_id=defender_id
                    ))
        
        # Mark captured pieces as not alive
        for piece_id in captured_pieces:
            board.pieces[piece_id].is_alive = False
        
        return results
    
    @staticmethod
    def _calculate_attack_points(attacker: Piece, board: Board, 
                               is_ranged: bool) -> int:
        """Calculate total attack points including terrain bonuses"""
        base_attack = attacker.get_attack_points(is_ranged)
        
        # Infantry gets +1 attack in forest
        if attacker.type == PieceType.INFANTRY:
            if board.get_terrain_at(attacker.position) == TerrainType.FOREST:
                base_attack += 1
        
        return base_attack
    
    @staticmethod
    def _get_attack_direction(from_pos: Position, to_pos: Position) -> Direction:
        """Get direction of attack from one position to another"""
        dr = to_pos.row - from_pos.row
        dc = to_pos.col - from_pos.col
        
        # Normalize
        if dr != 0:
            dr = dr // abs(dr)
        if dc != 0:
            dc = dc // abs(dc)
        
        direction_map = {
            (-1, 0): Direction.NORTH,
            (-1, 1): Direction.NORTHEAST,
            (0, 1): Direction.EAST,
            (1, 1): Direction.SOUTHEAST,
            (1, 0): Direction.SOUTH,
            (1, -1): Direction.SOUTHWEST,
            (0, -1): Direction.WEST,
            (-1, -1): Direction.NORTHWEST
        }
        
        return direction_map.get((dr, dc), Direction.NORTH)
    
    @staticmethod
    def _get_opposite_direction(direction: Direction) -> Direction:
        """Get opposite direction"""
        opposites = {
            Direction.NORTH: Direction.SOUTH,
            Direction.NORTHEAST: Direction.SOUTHWEST,
            Direction.EAST: Direction.WEST,
            Direction.SOUTHEAST: Direction.NORTHWEST,
            Direction.SOUTH: Direction.NORTH,
            Direction.SOUTHWEST: Direction.NORTHEAST,
            Direction.WEST: Direction.EAST,
            Direction.NORTHWEST: Direction.SOUTHEAST
        }
        return opposites[direction]
    
    @staticmethod
    def _direction_to_delta(direction: Direction) -> Tuple[int, int]:
        """Convert direction to row/col delta"""
        deltas = {
            Direction.NORTH: (-1, 0),
            Direction.NORTHEAST: (-1, 1),
            Direction.EAST: (0, 1),
            Direction.SOUTHEAST: (1, 1),
            Direction.SOUTH: (1, 0),
            Direction.SOUTHWEST: (1, -1),
            Direction.WEST: (0, -1),
            Direction.NORTHWEST: (-1, -1)
        }
        return deltas[direction]