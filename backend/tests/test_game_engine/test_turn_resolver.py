import pytest
from app.core.game_engine import (
    Board, Piece, Position, Move, TurnResolver, TurnMoves,
    PieceType, PlayerColor, Direction, GameStatus
)


class TestTurnResolver:
    """Test turn resolution logic"""
    
    def test_basic_turn_resolution(self):
        """Test resolving a basic turn with simple moves"""
        board = Board()
        
        # Set up pieces
        white_piece = Piece(
            id="w1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(8, 4)
        )
        black_piece = Piece(
            id="b1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(1, 4)
        )
        
        board.pieces.update({"w1": white_piece, "b1": black_piece})
        
        # Create moves
        turn_moves = TurnMoves(turn_number=1)
        turn_moves.white_moves["w1"] = Move(
            piece_id="w1",
            from_position=Position(8, 4),
            to_position=Position(7, 4),
            facing=Direction.NORTH
        )
        turn_moves.black_moves["b1"] = Move(
            piece_id="b1",
            from_position=Position(1, 4),
            to_position=Position(2, 4),
            facing=Direction.SOUTH
        )
        
        # Resolve turn
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        assert result.turn_number == 1
        assert len(result.movements) == 2
        assert result.movements["w1"].final_position == Position(7, 4)
        assert result.movements["b1"].final_position == Position(2, 4)
        assert result.winner is None
    
    def test_turn_with_collision(self):
        """Test turn resolution with collision"""
        board = Board()
        
        # Two pieces trying to move to same square
        piece1 = Piece(id="p1", type=PieceType.INFANTRY, owner=PlayerColor.WHITE, position=Position(5, 4))
        piece2 = Piece(id="p2", type=PieceType.ARCHER, owner=PlayerColor.BLACK, position=Position(5, 6))
        
        board.pieces.update({"p1": piece1, "p2": piece2})
        
        turn_moves = TurnMoves(turn_number=1)
        turn_moves.white_moves["p1"] = Move("p1", Position(5, 4), Position(5, 5), Direction.EAST)
        turn_moves.black_moves["p2"] = Move("p2", Position(5, 6), Position(5, 5), Direction.WEST)
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Infantry should win collision
        assert result.movements["p1"].final_position == Position(5, 5)
        assert result.movements["p2"].was_pushed_back is True
    
    def test_turn_with_combat(self):
        """Test turn resolution with combat"""
        board = Board()
        
        # Adjacent opposing pieces
        attacker = Piece(
            id="att",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5),
            facing=Direction.NORTH
        )
        defender = Piece(
            id="def",
            type=PieceType.ARCHER,
            owner=PlayerColor.BLACK,
            position=Position(4, 5),
            facing=Direction.NORTH  # Rear exposed
        )
        
        board.pieces.update({"att": attacker, "def": defender})
        
        # No moves, just combat resolution
        turn_moves = TurnMoves(turn_number=1)
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Should have combat with archer captured
        assert len(result.combats) > 0
        assert any(c.captured_piece_id == "def" for c in result.combats)
        assert not result.new_board_state.pieces["def"].is_alive
    
    def test_siege_engine_charging(self):
        """Test siege engine charge progression"""
        board = Board()
        
        siege = Piece(
            id="siege",
            type=PieceType.SIEGE_ENGINE,
            owner=PlayerColor.WHITE,
            position=Position(9, 4),
            siege_charge_turns=0
        )
        board.pieces["siege"] = siege
        
        # Empty turn to advance charge
        turn_moves = TurnMoves(turn_number=1)
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Siege engine should have incremented charge
        assert result.new_board_state.pieces["siege"].siege_charge_turns == 1
    
    def test_infantry_stationary_bonus(self):
        """Test infantry getting defense bonus when stationary"""
        board = Board()
        
        # Stationary infantry
        infantry = Piece(
            id="inf",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5)
        )
        # Moving attacker
        attacker = Piece(
            id="att",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(6, 5)
        )
        
        board.pieces.update({"inf": infantry, "att": attacker})
        
        # Only attacker moves
        turn_moves = TurnMoves(turn_number=1)
        turn_moves.black_moves["att"] = Move("att", Position(6, 5), Position(7, 5), Direction.SOUTH)
        
        # Before resolution
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Infantry should be marked as stationary
        white_inf = next(p for p in result.new_board_state.pieces.values() if p.id == "inf")
        assert white_inf.stationary_this_turn is True
    
    def test_war_elephant_push_effect(self):
        """Test war elephant pushing adjacent pieces"""
        board = Board()
        
        elephant = Piece(
            id="elephant",
            type=PieceType.WAR_ELEPHANT,
            owner=PlayerColor.WHITE,
            position=Position(5, 5)
        )
        # Place enemies around elephant
        enemies = [
            Piece(id="e1", owner=PlayerColor.BLACK, position=Position(4, 5)),
            Piece(id="e2", owner=PlayerColor.BLACK, position=Position(5, 6))
        ]
        
        board.pieces["elephant"] = elephant
        for enemy in enemies:
            board.pieces[enemy.id] = enemy
        
        # Move elephant
        turn_moves = TurnMoves(turn_number=1)
        turn_moves.white_moves["elephant"] = Move(
            "elephant", Position(5, 5), Position(5, 4), Direction.WEST
        )
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Should have special effects for pushing
        assert len(result.special_effects) > 0
        assert any("push" in effect.lower() for effect in result.special_effects)
    
    def test_victory_by_king_capture(self):
        """Test game ending when king is captured"""
        board = Board()
        
        # White king exposed to black attacker
        white_king = Piece(
            id="wk",
            type=PieceType.KING,
            owner=PlayerColor.WHITE,
            position=Position(5, 5),
            facing=Direction.NORTH
        )
        black_attacker = Piece(
            id="ba",
            type=PieceType.HEAVY_CAVALRY,
            owner=PlayerColor.BLACK,
            position=Position(6, 5),
            facing=Direction.NORTH
        )
        # Black king safe
        black_king = Piece(
            id="bk",
            type=PieceType.KING,
            owner=PlayerColor.BLACK,
            position=Position(0, 4)
        )
        
        board.pieces.update({
            "wk": white_king,
            "ba": black_attacker,
            "bk": black_king
        })
        
        # Empty moves - just resolve combat
        turn_moves = TurnMoves(turn_number=1)
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Black should win
        assert result.winner == PlayerColor.BLACK
        assert "king captured" in result.victory_reason.lower()
    
    def test_invalid_moves_filtered(self):
        """Test that invalid moves are filtered out"""
        board = Board()
        
        # Piece that will try invalid move
        piece = Piece(
            id="p1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5)
        )
        board.pieces["p1"] = piece
        
        turn_moves = TurnMoves(turn_number=1)
        # Try to move too far
        turn_moves.white_moves["p1"] = Move(
            "p1", Position(5, 5), Position(5, 8), Direction.EAST
        )
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Invalid move should be filtered, piece stays in place
        assert result.new_board_state.pieces["p1"].position == Position(5, 5)
    
    def test_fortification_destruction(self):
        """Test fortifications being destroyed by special units"""
        board = Board()
        
        # Siege engine on fortification
        siege = Piece(
            id="siege",
            type=PieceType.SIEGE_ENGINE,
            owner=PlayerColor.WHITE,
            position=Position(5, 5)
        )
        board.pieces["siege"] = siege
        board.terrain[(5, 5)] = TerrainTile(Position(5, 5), TerrainType.FORTIFICATION)
        
        # Empty turn
        turn_moves = TurnMoves(turn_number=1)
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Fortification should be destroyed
        assert (5, 5) not in result.new_board_state.terrain
    
    def test_complete_turn_flow(self):
        """Test a complete complex turn"""
        board = Board()
        
        # Set up a complex scenario
        pieces = [
            # White pieces
            Piece(id="w_king", type=PieceType.KING, owner=PlayerColor.WHITE, 
                  position=Position(9, 4)),
            Piece(id="w_inf", type=PieceType.INFANTRY, owner=PlayerColor.WHITE,
                  position=Position(7, 4)),
            Piece(id="w_cav", type=PieceType.LIGHT_CAVALRY, owner=PlayerColor.WHITE,
                  position=Position(8, 2)),
            
            # Black pieces  
            Piece(id="b_king", type=PieceType.KING, owner=PlayerColor.BLACK,
                  position=Position(0, 4)),
            Piece(id="b_arch", type=PieceType.ARCHER, owner=PlayerColor.BLACK,
                  position=Position(2, 4)),
            Piece(id="b_inf", type=PieceType.INFANTRY, owner=PlayerColor.BLACK,
                  position=Position(5, 5))
        ]
        
        for piece in pieces:
            board.pieces[piece.id] = piece
        
        # Complex moves
        turn_moves = TurnMoves(turn_number=1)
        
        # White moves
        turn_moves.white_moves["w_inf"] = Move(
            "w_inf", Position(7, 4), Position(6, 4), Direction.NORTH
        )
        turn_moves.white_moves["w_cav"] = Move(
            "w_cav", Position(8, 2), Position(6, 4), Direction.NORTHEAST
        )  # Collision with infantry!
        
        # Black moves
        turn_moves.black_moves["b_arch"] = Move(
            "b_arch", Position(2, 4), Position(3, 5), Direction.SOUTHEAST
        )
        
        result = TurnResolver.resolve_turn(board, turn_moves)
        
        # Verify resolution
        assert result.turn_number == 1
        assert len(result.movements) == 3
        # One piece should be pushed back due to collision
        assert any(m.was_pushed_back for m in result.movements.values())
        # Game continues (both kings alive)
        assert result.winner is None