from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from uuid import uuid4

from .enums import PieceType, Direction, PlayerColor


@dataclass
class Position:
    row: int
    col: int

    def __hash__(self):
        return hash((self.row, self.col))

    def __eq__(self, other):
        return self.row == other.row and self.col == other.col

    def to_tuple(self) -> Tuple[int, int]:
        return (self.row, self.col)

    @classmethod
    def from_tuple(cls, pos: Tuple[int, int]) -> "Position":
        return cls(row=pos[0], col=pos[1])


@dataclass
class DefenseValues:
    front: int
    side: int
    rear: int


@dataclass
class PieceStats:
    attack_points: int
    defense_values: DefenseValues
    movement_range: int
    can_move_diagonally: bool = True
    can_move_orthogonally: bool = True
    ranged_attack: Optional[int] = None  # Range for ranged attacks


PIECE_STATS: Dict[PieceType, PieceStats] = {
    PieceType.KING: PieceStats(
        attack_points=3,
        defense_values=DefenseValues(front=3, side=2, rear=1),
        movement_range=1
    ),
    PieceType.INFANTRY: PieceStats(
        attack_points=4,
        defense_values=DefenseValues(front=4, side=2, rear=1),
        movement_range=1
    ),
    PieceType.LIGHT_CAVALRY: PieceStats(
        attack_points=3,
        defense_values=DefenseValues(front=3, side=2, rear=1),
        movement_range=3
    ),
    PieceType.HEAVY_CAVALRY: PieceStats(
        attack_points=6,
        defense_values=DefenseValues(front=5, side=3, rear=2),
        movement_range=2,
        can_move_diagonally=False  # Only orthogonal movement
    ),
    PieceType.ARCHER: PieceStats(
        attack_points=2,  # Melee attack
        defense_values=DefenseValues(front=2, side=1, rear=1),
        movement_range=2,
        can_move_orthogonally=False,  # Only diagonal movement
        ranged_attack=2  # Can shoot 2 squares orthogonally
    ),
    PieceType.SIEGE_ENGINE: PieceStats(
        attack_points=8,
        defense_values=DefenseValues(front=2, side=2, rear=2),
        movement_range=0,  # Cannot move after placement
        ranged_attack=4  # Minimum range for attacks
    ),
    PieceType.WAR_ELEPHANT: PieceStats(
        attack_points=7,
        defense_values=DefenseValues(front=6, side=5, rear=3),
        movement_range=1
    )
}


@dataclass
class Piece:
    id: str = field(default_factory=lambda: str(uuid4()))
    type: PieceType = PieceType.INFANTRY
    owner: PlayerColor = PlayerColor.WHITE
    position: Position = field(default_factory=lambda: Position(0, 0))
    facing: Direction = Direction.NORTH
    has_moved: bool = False
    is_alive: bool = True
    
    # Special state for specific pieces
    siege_charge_turns: int = 0  # For Siege Engine
    damage_taken: int = 0  # For War Elephant
    stationary_this_turn: bool = False  # For Infantry defense bonus

    def get_stats(self) -> PieceStats:
        return PIECE_STATS[self.type]

    def get_attack_points(self, is_ranged: bool = False) -> int:
        stats = self.get_stats()
        if is_ranged and self.type == PieceType.ARCHER:
            return 3  # Ranged attack for archer
        return stats.attack_points

    def get_defense_points(self, attack_direction: Direction) -> int:
        stats = self.get_stats()
        defense_angle = self._calculate_defense_angle(attack_direction)
        
        base_defense = {
            "front": stats.defense_values.front,
            "side": stats.defense_values.side,
            "rear": stats.defense_values.rear
        }[defense_angle]
        
        # Infantry stationary bonus
        if self.type == PieceType.INFANTRY and self.stationary_this_turn:
            base_defense += 2
            
        return base_defense

    def _calculate_defense_angle(self, attack_direction: Direction) -> str:
        """Calculate whether attack is from front, side, or rear"""
        direction_map = {
            Direction.NORTH: 0,
            Direction.NORTHEAST: 1,
            Direction.EAST: 2,
            Direction.SOUTHEAST: 3,
            Direction.SOUTH: 4,
            Direction.SOUTHWEST: 5,
            Direction.WEST: 6,
            Direction.NORTHWEST: 7
        }
        
        facing_value = direction_map[self.facing]
        attack_value = direction_map[attack_direction]
        
        # Calculate relative angle (0-7)
        relative_angle = (attack_value - facing_value) % 8
        
        if relative_angle in [0, 1, 7]:  # Front 
            return "front"
        elif relative_angle in [2, 6]:  # Side
            return "side"
        else:  # 3, 4, 5 - Rear
            return "rear"

    def can_move_to(self, target: Position) -> bool:
        """Basic movement validation - doesn't check board state"""
        if self.type == PieceType.SIEGE_ENGINE:
            return False  # Cannot move after placement
            
        stats = self.get_stats()
        dr = abs(target.row - self.position.row)
        dc = abs(target.col - self.position.col)
        
        # Check movement range
        if max(dr, dc) > stats.movement_range:
            return False
            
        # Check movement type
        is_diagonal = dr == dc and dr > 0
        is_orthogonal = (dr == 0 and dc > 0) or (dc == 0 and dr > 0)
        
        if is_diagonal and not stats.can_move_diagonally:
            return False
        if is_orthogonal and not stats.can_move_orthogonally:
            return False
            
        return True

    def calculate_facing_after_move(self, target: Position) -> Direction:
        """Calculate which direction piece should face after moving"""
        dr = target.row - self.position.row
        dc = target.col - self.position.col
        
        if dr == 0 and dc == 0:
            return self.facing
            
        # Normalize to get direction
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
        
        return direction_map.get((dr, dc), self.facing)