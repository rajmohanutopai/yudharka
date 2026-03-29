import pytest
from app.core.game_engine import (
    Board, Piece, Position, PieceType, PlayerColor, 
    Direction, TerrainType, TerrainTile
)


class TestBoard:
    """Test the Board class functionality"""
    
    def test_board_creation(self):
        """Test creating an empty board"""
        board = Board()
        assert board.size == 10
        assert len(board.pieces) == 0
        assert len(board.terrain) == 0
    
    def test_is_valid_position(self):
        """Test position validation"""
        board = Board()
        
        # Valid positions
        assert board.is_valid_position(Position(0, 0)) is True
        assert board.is_valid_position(Position(9, 9)) is True
        assert board.is_valid_position(Position(5, 5)) is True
        
        # Invalid positions
        assert board.is_valid_position(Position(-1, 5)) is False
        assert board.is_valid_position(Position(5, -1)) is False
        assert board.is_valid_position(Position(10, 5)) is False
        assert board.is_valid_position(Position(5, 10)) is False
    
    def test_get_piece_at(self):
        """Test getting piece at position"""
        board = Board()
        piece = Piece(id="test-1", position=Position(5, 5))
        board.pieces["test-1"] = piece
        
        # Should find the piece
        found = board.get_piece_at(Position(5, 5))
        assert found is not None
        assert found.id == "test-1"
        
        # Should not find piece at empty position
        assert board.get_piece_at(Position(5, 6)) is None
        
        # Should not find dead piece
        piece.is_alive = False
        assert board.get_piece_at(Position(5, 5)) is None
    
    def test_get_terrain_at(self):
        """Test getting terrain at position"""
        board = Board()
        
        # Default terrain is plains
        assert board.get_terrain_at(Position(5, 5)) == TerrainType.PLAINS
        
        # Add forest terrain
        board.terrain[(5, 5)] = TerrainTile(Position(5, 5), TerrainType.FOREST)
        assert board.get_terrain_at(Position(5, 5)) == TerrainType.FOREST
    
    def test_get_pieces_by_owner(self):
        """Test getting all pieces for a player"""
        board = Board()
        
        # Add white pieces
        white1 = Piece(id="w1", owner=PlayerColor.WHITE)
        white2 = Piece(id="w2", owner=PlayerColor.WHITE)
        black1 = Piece(id="b1", owner=PlayerColor.BLACK)
        dead = Piece(id="dead", owner=PlayerColor.WHITE, is_alive=False)
        
        board.pieces.update({
            "w1": white1,
            "w2": white2,
            "b1": black1,
            "dead": dead
        })
        
        white_pieces = board.get_pieces_by_owner(PlayerColor.WHITE)
        assert len(white_pieces) == 2
        assert all(p.owner == PlayerColor.WHITE for p in white_pieces)
        assert all(p.is_alive for p in white_pieces)
        
        black_pieces = board.get_pieces_by_owner(PlayerColor.BLACK)
        assert len(black_pieces) == 1
        assert black_pieces[0].id == "b1"
    
    def test_get_adjacent_pieces(self):
        """Test getting pieces adjacent to a position"""
        board = Board()
        
        # Place pieces around position (5, 5)
        positions = [
            (4, 4), (4, 5), (4, 6),
            (5, 4),         (5, 6),
            (6, 4), (6, 5), (6, 6)
        ]
        
        for i, (row, col) in enumerate(positions):
            piece = Piece(
                id=f"piece-{i}",
                position=Position(row, col),
                owner=PlayerColor.WHITE if i % 2 == 0 else PlayerColor.BLACK
            )
            board.pieces[piece.id] = piece
        
        # Get all adjacent pieces
        adjacent = board.get_adjacent_pieces(Position(5, 5))
        assert len(adjacent) == 8
        
        # Get only white pieces
        white_adjacent = board.get_adjacent_pieces(Position(5, 5), PlayerColor.WHITE)
        assert len(white_adjacent) == 4
        assert all(p.owner == PlayerColor.WHITE for p in white_adjacent)
    
    def test_is_path_clear(self):
        """Test path clearance checking"""
        board = Board()
        
        # Place blocking piece
        blocker = Piece(id="blocker", position=Position(5, 5))
        board.pieces["blocker"] = blocker
        
        # Orthogonal paths
        assert board.is_path_clear(Position(5, 3), Position(5, 4)) is True  # Clear
        assert board.is_path_clear(Position(5, 3), Position(5, 6)) is False  # Blocked
        
        # Diagonal paths
        assert board.is_path_clear(Position(3, 3), Position(4, 4)) is True  # Clear
        assert board.is_path_clear(Position(3, 3), Position(7, 7)) is False  # Blocked
        
        # Check destination
        assert board.is_path_clear(Position(5, 4), Position(5, 5), check_destination=True) is False
        assert board.is_path_clear(Position(5, 4), Position(5, 5), check_destination=False) is True
    
    def test_has_line_of_sight(self):
        """Test line of sight for ranged attacks"""
        board = Board()
        
        # Test orthogonal requirement
        assert board.has_line_of_sight(Position(5, 5), Position(5, 8)) is True
        assert board.has_line_of_sight(Position(5, 5), Position(8, 8)) is False  # Diagonal
        
        # Test blocking by pieces
        blocker = Piece(id="blocker", position=Position(5, 6))
        board.pieces["blocker"] = blocker
        assert board.has_line_of_sight(Position(5, 5), Position(5, 8)) is False
        
        # Test blocking by forest
        board.terrain[(5, 7)] = TerrainTile(Position(5, 7), TerrainType.FOREST)
        board.pieces.clear()  # Remove blocker
        assert board.has_line_of_sight(Position(5, 5), Position(5, 8)) is False
        
        # Test hill advantage
        board.terrain[(5, 5)] = TerrainTile(Position(5, 5), TerrainType.HILL)
        board.pieces["blocker"] = blocker  # Add blocker back
        assert board.has_line_of_sight(Position(5, 5), Position(5, 8)) is True  # Can shoot over first square
    
    def test_infantry_shield_walls(self):
        """Test detecting infantry shield wall formations"""
        board = Board()
        
        # Create a line of 3 infantry
        for i in range(3):
            infantry = Piece(
                id=f"inf-{i}",
                type=PieceType.INFANTRY,
                owner=PlayerColor.WHITE,
                position=Position(5, 4 + i)
            )
            board.pieces[infantry.id] = infantry
        
        walls = board.get_infantry_shield_walls(PlayerColor.WHITE)
        assert len(walls) == 1
        assert len(walls[0]) == 3
        
        # Add isolated infantry
        isolated = Piece(
            id="isolated",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(8, 8)
        )
        board.pieces["isolated"] = isolated
        
        walls = board.get_infantry_shield_walls(PlayerColor.WHITE)
        assert len(walls) == 1  # Still only one wall
        
        # Break the wall
        board.pieces["inf-1"].position = Position(7, 5)
        walls = board.get_infantry_shield_walls(PlayerColor.WHITE)
        assert len(walls) == 0  # No walls (groups of only 1 infantry each)
    
    def test_is_fortification_destroyed(self):
        """Test fortification destruction check"""
        board = Board()
        fort_pos = Position(5, 5)
        
        # Add fortification
        board.terrain[(5, 5)] = TerrainTile(fort_pos, TerrainType.FORTIFICATION)
        
        # Not destroyed without special units
        assert board.is_fortification_destroyed(fort_pos) is False
        
        # Add regular unit - still not destroyed
        infantry = Piece(id="inf", type=PieceType.INFANTRY, position=fort_pos)
        board.pieces["inf"] = infantry
        assert board.is_fortification_destroyed(fort_pos) is False
        
        # Add siege engine - destroyed
        board.pieces.clear()
        siege = Piece(id="siege", type=PieceType.SIEGE_ENGINE, position=fort_pos)
        board.pieces["siege"] = siege
        assert board.is_fortification_destroyed(fort_pos) is True
        
        # War elephant also destroys
        board.pieces.clear()
        elephant = Piece(id="elephant", type=PieceType.WAR_ELEPHANT, position=fort_pos)
        board.pieces["elephant"] = elephant
        assert board.is_fortification_destroyed(fort_pos) is True
    
    def test_board_clone(self):
        """Test creating a deep copy of the board"""
        board = Board()
        
        # Add pieces
        piece1 = Piece(id="p1", position=Position(5, 5))
        piece2 = Piece(id="p2", position=Position(6, 6))
        board.pieces.update({"p1": piece1, "p2": piece2})
        
        # Add terrain
        board.terrain[(7, 7)] = TerrainTile(Position(7, 7), TerrainType.HILL)
        
        # Clone the board
        cloned = board.clone()
        
        # Verify clone has same data
        assert len(cloned.pieces) == 2
        assert len(cloned.terrain) == 1
        assert cloned.pieces["p1"].position == Position(5, 5)
        assert cloned.get_terrain_at(Position(7, 7)) == TerrainType.HILL
        
        # Verify deep copy (modifying clone doesn't affect original)
        cloned.pieces["p1"].position = Position(0, 0)
        assert board.pieces["p1"].position == Position(5, 5)
        
        cloned.terrain[(8, 8)] = TerrainTile(Position(8, 8), TerrainType.RIVER)
        assert (8, 8) not in board.terrain