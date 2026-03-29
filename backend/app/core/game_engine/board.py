from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field

from .pieces import Piece, Position
from .enums import TerrainType, PlayerColor, PieceType


@dataclass
class TerrainTile:
    position: Position
    type: TerrainType


@dataclass
class Board:
    size: int = 10  # 10x10 board
    pieces: Dict[str, Piece] = field(default_factory=dict)
    terrain: Dict[Tuple[int, int], TerrainTile] = field(default_factory=dict)
    
    def is_valid_position(self, pos: Position) -> bool:
        """Check if position is within board bounds"""
        return 0 <= pos.row < self.size and 0 <= pos.col < self.size
    
    def get_piece_at(self, pos: Position) -> Optional[Piece]:
        """Get piece at given position"""
        for piece in self.pieces.values():
            if piece.is_alive and piece.position == pos:
                return piece
        return None
    
    def get_terrain_at(self, pos: Position) -> TerrainType:
        """Get terrain at given position"""
        tile = self.terrain.get(pos.to_tuple())
        return tile.type if tile else TerrainType.PLAINS
    
    def get_pieces_by_owner(self, owner: PlayerColor) -> List[Piece]:
        """Get all alive pieces for a player"""
        return [p for p in self.pieces.values() if p.owner == owner and p.is_alive]
    
    def get_adjacent_pieces(self, pos: Position, owner: Optional[PlayerColor] = None) -> List[Piece]:
        """Get all pieces adjacent to a position"""
        adjacent = []
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                adj_pos = Position(pos.row + dr, pos.col + dc)
                if self.is_valid_position(adj_pos):
                    piece = self.get_piece_at(adj_pos)
                    if piece and (owner is None or piece.owner == owner):
                        adjacent.append(piece)
        return adjacent
    
    def is_path_clear(self, start: Position, end: Position, 
                     check_destination: bool = False) -> bool:
        """Check if path between two positions is clear of pieces"""
        dr = end.row - start.row
        dc = end.col - start.col
        
        # Get step direction
        step_r = 0 if dr == 0 else dr // abs(dr)
        step_c = 0 if dc == 0 else dc // abs(dc)
        
        # Check each square in path
        current = Position(start.row + step_r, start.col + step_c)
        while current != end:
            if self.get_piece_at(current) is not None:
                return False
            current.row += step_r
            current.col += step_c
        
        # Check destination if requested
        if check_destination and self.get_piece_at(end) is not None:
            return False
            
        return True
    
    def has_line_of_sight(self, start: Position, end: Position) -> bool:
        """Check if there's line of sight for ranged attacks"""
        # Must be orthogonal
        if start.row != end.row and start.col != end.col:
            return False
            
        dr = end.row - start.row
        dc = end.col - start.col
        
        # Check if shooter is on a hill
        shooter_on_hill = self.get_terrain_at(start) == TerrainType.HILL
        
        # Get step direction
        step_r = 0 if dr == 0 else dr // abs(dr)
        step_c = 0 if dc == 0 else dc // abs(dc)
        
        # Check each square in path
        current = Position(start.row + step_r, start.col + step_c)
        first_square = True
        
        while current != end:
            terrain = self.get_terrain_at(current)
            piece = self.get_piece_at(current)
            
            # Forest blocks line of sight
            if terrain == TerrainType.FOREST:
                return False
                
            # Pieces block line of sight (unless shooter on hill and it's first square)
            if piece and not (shooter_on_hill and first_square):
                return False
                
            current.row += step_r
            current.col += step_c
            first_square = False
            
        return True
    
    def get_infantry_shield_walls(self, owner: PlayerColor) -> List[Set[str]]:
        """Get groups of 2+ adjacent infantry forming shield walls"""
        infantry = [p for p in self.get_pieces_by_owner(owner) 
                   if p.type == PieceType.INFANTRY]
        
        if len(infantry) < 2:
            return []
        
        # Find connected components of infantry
        visited = set()
        shield_walls = []
        
        def dfs(piece: Piece, group: Set[str]):
            if piece.id in visited:
                return
            visited.add(piece.id)
            group.add(piece.id)
            
            # Check adjacent infantry
            for adj in self.get_adjacent_pieces(piece.position, owner):
                if adj.type == PieceType.INFANTRY and adj.id not in visited:
                    dfs(adj, group)
        
        for inf in infantry:
            if inf.id not in visited:
                group = set()
                dfs(inf, group)
                if len(group) >= 2:
                    shield_walls.append(group)
                    
        return shield_walls
    
    def is_fortification_destroyed(self, pos: Position) -> bool:
        """Check if fortification at position can be destroyed"""
        terrain = self.get_terrain_at(pos)
        if terrain != TerrainType.FORTIFICATION:
            return False
            
        # Check for siege engine or war elephant
        piece = self.get_piece_at(pos)
        if piece and piece.type in [PieceType.SIEGE_ENGINE, PieceType.WAR_ELEPHANT]:
            return True
            
        return False
    
    def clone(self) -> "Board":
        """Create a deep copy of the board"""
        new_board = Board(size=self.size)
        new_board.pieces = {
            pid: Piece(
                id=p.id,
                type=p.type,
                owner=p.owner,
                position=Position(p.position.row, p.position.col),
                facing=p.facing,
                has_moved=p.has_moved,
                is_alive=p.is_alive,
                siege_charge_turns=p.siege_charge_turns,
                damage_taken=p.damage_taken,
                stationary_this_turn=p.stationary_this_turn
            )
            for pid, p in self.pieces.items()
        }
        new_board.terrain = {
            pos: TerrainTile(Position.from_tuple(pos), t.type)
            for pos, t in self.terrain.items()
        }
        return new_board