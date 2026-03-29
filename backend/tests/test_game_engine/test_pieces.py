import pytest
from app.core.game_engine import (
    Piece, Position, PieceType, PlayerColor, Direction,
    PIECE_STATS
)


class TestPiece:
    """Test the Piece class and related functionality"""
    
    def test_piece_creation(self):
        """Test creating a piece with default values"""
        piece = Piece()
        assert piece.id is not None
        assert piece.type == PieceType.INFANTRY
        assert piece.owner == PlayerColor.WHITE
        assert piece.position == Position(0, 0)
        assert piece.facing == Direction.NORTH
        assert piece.is_alive is True
        assert piece.has_moved is False
    
    def test_piece_with_custom_values(self):
        """Test creating a piece with custom values"""
        piece = Piece(
            id="custom-123",
            type=PieceType.KING,
            owner=PlayerColor.BLACK,
            position=Position(5, 5),
            facing=Direction.SOUTH
        )
        assert piece.id == "custom-123"
        assert piece.type == PieceType.KING
        assert piece.owner == PlayerColor.BLACK
        assert piece.position == Position(5, 5)
        assert piece.facing == Direction.SOUTH
    
    def test_get_stats(self):
        """Test getting piece stats"""
        piece = Piece(type=PieceType.HEAVY_CAVALRY)
        stats = piece.get_stats()
        assert stats.attack_points == 6
        assert stats.defense_values.front == 5
        assert stats.defense_values.side == 3
        assert stats.defense_values.rear == 2
        assert stats.movement_range == 2
        assert stats.can_move_diagonally is False
        assert stats.can_move_orthogonally is True
    
    def test_get_attack_points(self):
        """Test getting attack points for different piece types"""
        # Regular melee attack
        infantry = Piece(type=PieceType.INFANTRY)
        assert infantry.get_attack_points(is_ranged=False) == 4
        
        # Archer ranged vs melee
        archer = Piece(type=PieceType.ARCHER)
        assert archer.get_attack_points(is_ranged=False) == 2
        assert archer.get_attack_points(is_ranged=True) == 3
        
        # Siege engine
        siege = Piece(type=PieceType.SIEGE_ENGINE)
        assert siege.get_attack_points(is_ranged=False) == 8
    
    def test_get_defense_points_directional(self):
        """Test defense points based on attack direction"""
        piece = Piece(type=PieceType.KING, facing=Direction.NORTH)
        
        # Front attacks
        assert piece.get_defense_points(Direction.SOUTH) == 3
        assert piece.get_defense_points(Direction.SOUTHEAST) == 3
        assert piece.get_defense_points(Direction.SOUTHWEST) == 3
        
        # Side attacks
        assert piece.get_defense_points(Direction.EAST) == 2
        assert piece.get_defense_points(Direction.WEST) == 2
        
        # Rear attacks
        assert piece.get_defense_points(Direction.NORTH) == 1
        assert piece.get_defense_points(Direction.NORTHEAST) == 1
        assert piece.get_defense_points(Direction.NORTHWEST) == 1
    
    def test_infantry_stationary_bonus(self):
        """Test infantry defense bonus when stationary"""
        infantry = Piece(type=PieceType.INFANTRY, facing=Direction.NORTH)
        
        # Without stationary bonus
        infantry.stationary_this_turn = False
        assert infantry.get_defense_points(Direction.SOUTH) == 4
        
        # With stationary bonus
        infantry.stationary_this_turn = True
        assert infantry.get_defense_points(Direction.SOUTH) == 6
    
    def test_can_move_to_basic(self):
        """Test basic movement validation"""
        # Infantry can move 1 square in any direction
        infantry = Piece(type=PieceType.INFANTRY, position=Position(5, 5))
        assert infantry.can_move_to(Position(6, 5)) is True  # South
        assert infantry.can_move_to(Position(4, 5)) is True  # North
        assert infantry.can_move_to(Position(5, 6)) is True  # East
        assert infantry.can_move_to(Position(5, 4)) is True  # West
        assert infantry.can_move_to(Position(6, 6)) is True  # Southeast
        assert infantry.can_move_to(Position(7, 5)) is False  # Too far
    
    def test_siege_engine_cannot_move(self):
        """Test that siege engines cannot move"""
        siege = Piece(type=PieceType.SIEGE_ENGINE, position=Position(5, 5))
        assert siege.can_move_to(Position(5, 6)) is False
        assert siege.can_move_to(Position(6, 5)) is False
    
    def test_heavy_cavalry_movement(self):
        """Test heavy cavalry orthogonal-only movement"""
        cavalry = Piece(type=PieceType.HEAVY_CAVALRY, position=Position(5, 5))
        # Can move orthogonally
        assert cavalry.can_move_to(Position(7, 5)) is True  # 2 south
        assert cavalry.can_move_to(Position(3, 5)) is True  # 2 north
        assert cavalry.can_move_to(Position(5, 7)) is True  # 2 east
        assert cavalry.can_move_to(Position(5, 3)) is True  # 2 west
        # Cannot move diagonally
        assert cavalry.can_move_to(Position(7, 7)) is False
        assert cavalry.can_move_to(Position(6, 6)) is False
    
    def test_archer_movement(self):
        """Test archer diagonal-only movement"""
        archer = Piece(type=PieceType.ARCHER, position=Position(5, 5))
        # Can move diagonally
        assert archer.can_move_to(Position(7, 7)) is True  # 2 southeast
        assert archer.can_move_to(Position(3, 3)) is True  # 2 northwest
        assert archer.can_move_to(Position(6, 6)) is True  # 1 southeast
        # Cannot move orthogonally
        assert archer.can_move_to(Position(7, 5)) is False
        assert archer.can_move_to(Position(5, 7)) is False
    
    def test_light_cavalry_range(self):
        """Test light cavalry 3-square movement range"""
        cavalry = Piece(type=PieceType.LIGHT_CAVALRY, position=Position(5, 5))
        assert cavalry.can_move_to(Position(8, 5)) is True  # 3 squares
        assert cavalry.can_move_to(Position(2, 5)) is True  # 3 squares
        assert cavalry.can_move_to(Position(8, 8)) is True  # 3 diagonal
        assert cavalry.can_move_to(Position(9, 5)) is False  # 4 squares, too far
    
    def test_calculate_facing_after_move(self):
        """Test calculating piece facing after movement"""
        piece = Piece(position=Position(5, 5))
        
        # Orthogonal moves
        assert piece.calculate_facing_after_move(Position(4, 5)) == Direction.NORTH
        assert piece.calculate_facing_after_move(Position(6, 5)) == Direction.SOUTH
        assert piece.calculate_facing_after_move(Position(5, 6)) == Direction.EAST
        assert piece.calculate_facing_after_move(Position(5, 4)) == Direction.WEST
        
        # Diagonal moves
        assert piece.calculate_facing_after_move(Position(4, 6)) == Direction.NORTHEAST
        assert piece.calculate_facing_after_move(Position(6, 6)) == Direction.SOUTHEAST
        assert piece.calculate_facing_after_move(Position(6, 4)) == Direction.SOUTHWEST
        assert piece.calculate_facing_after_move(Position(4, 4)) == Direction.NORTHWEST
        
        # No move
        assert piece.calculate_facing_after_move(Position(5, 5)) == piece.facing
    
    def test_special_piece_attributes(self):
        """Test special attributes for specific piece types"""
        # Siege engine charge
        siege = Piece(type=PieceType.SIEGE_ENGINE)
        assert siege.siege_charge_turns == 0
        
        # War elephant damage
        elephant = Piece(type=PieceType.WAR_ELEPHANT)
        assert elephant.damage_taken == 0
        
        # Infantry stationary state
        infantry = Piece(type=PieceType.INFANTRY)
        assert infantry.stationary_this_turn is False


class TestPieceStats:
    """Test piece stats configuration"""
    
    def test_all_pieces_have_stats(self):
        """Ensure all piece types have defined stats"""
        for piece_type in PieceType:
            assert piece_type in PIECE_STATS
            stats = PIECE_STATS[piece_type]
            assert stats.attack_points >= 0
            assert stats.defense_values.front >= stats.defense_values.rear
            assert stats.movement_range >= 0