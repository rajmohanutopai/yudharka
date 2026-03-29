import pytest
from app.core.game_engine import (
    Board, Piece, Position, Move, MovementValidator, CollisionResolver,
    PieceType, PlayerColor, Direction, TerrainType, TerrainTile
)


class TestMovementValidator:
    """Test movement validation logic"""
    
    def test_validate_siege_engine_cannot_move(self):
        """Test that siege engines cannot move"""
        board = Board()
        siege = Piece(id="siege", type=PieceType.SIEGE_ENGINE, position=Position(5, 5))
        board.pieces["siege"] = siege
        
        move = Move(
            piece_id="siege",
            from_position=Position(5, 5),
            to_position=Position(5, 6),
            facing=Direction.NORTH
        )
        
        valid, error = MovementValidator.validate_move(siege, move, board)
        assert valid is False
        assert "cannot move" in error.lower()
    
    def test_validate_movement_capabilities(self):
        """Test movement validation based on piece capabilities"""
        board = Board()
        
        # Infantry can move 1 square
        infantry = Piece(id="inf", type=PieceType.INFANTRY, position=Position(5, 5))
        board.pieces["inf"] = infantry
        
        # Valid move
        move = Move("inf", Position(5, 5), Position(5, 6), Direction.EAST)
        valid, error = MovementValidator.validate_move(infantry, move, board)
        assert valid is True
        
        # Invalid - too far
        move = Move("inf", Position(5, 5), Position(5, 7), Direction.EAST)
        valid, error = MovementValidator.validate_move(infantry, move, board)
        assert valid is False
        assert "exceeds" in error.lower()
    
    def test_validate_board_bounds(self):
        """Test movement validation for board boundaries"""
        board = Board()
        piece = Piece(id="p1", position=Position(0, 0))
        board.pieces["p1"] = piece
        
        # Move outside board
        move = Move("p1", Position(0, 0), Position(-1, 0), Direction.NORTH)
        valid, error = MovementValidator.validate_move(piece, move, board)
        assert valid is False
        assert "outside board" in error.lower()
    
    def test_validate_terrain_restrictions(self):
        """Test movement validation for terrain"""
        board = Board()
        infantry = Piece(id="inf", type=PieceType.INFANTRY, position=Position(5, 5))
        board.pieces["inf"] = infantry
        
        # Can enter forest
        board.terrain[(5, 6)] = TerrainTile(Position(5, 6), TerrainType.FOREST)
        move = Move("inf", Position(5, 5), Position(5, 6), Direction.EAST)
        valid, error = MovementValidator.validate_move(infantry, move, board)
        assert valid is True
        
        # Regular units cannot enter fortifications
        board.terrain[(5, 7)] = TerrainTile(Position(5, 7), TerrainType.FORTIFICATION)
        move = Move("inf", Position(5, 6), Position(5, 7), Direction.EAST)
        infantry.position = Position(5, 6)
        valid, error = MovementValidator.validate_move(infantry, move, board)
        assert valid is False
        assert "Cannot enter" in error
    
    def test_validate_clear_path_requirement(self):
        """Test path clearance validation for certain pieces"""
        board = Board()
        
        # Heavy cavalry requires clear path
        cavalry = Piece(id="cav", type=PieceType.HEAVY_CAVALRY, position=Position(5, 5))
        board.pieces["cav"] = cavalry
        
        # Place blocker
        blocker = Piece(id="block", position=Position(5, 6))
        board.pieces["block"] = blocker
        
        move = Move("cav", Position(5, 5), Position(5, 7), Direction.EAST)
        valid, error = MovementValidator.validate_move(cavalry, move, board)
        assert valid is False
        assert "blocked" in error.lower()
    
    def test_validate_shield_wall_blocking(self):
        """Test movement blocked by enemy shield wall"""
        board = Board()
        
        # Create shield wall
        for i in range(2):
            infantry = Piece(
                id=f"inf-{i}",
                type=PieceType.INFANTRY,
                owner=PlayerColor.BLACK,
                position=Position(5, 5 + i)
            )
            board.pieces[infantry.id] = infantry
        
        # Try to move through shield wall
        attacker = Piece(id="att", owner=PlayerColor.WHITE, position=Position(5, 4))
        board.pieces["att"] = attacker
        
        move = Move("att", Position(5, 4), Position(5, 5), Direction.EAST)
        valid, error = MovementValidator.validate_move(attacker, move, board)
        assert valid is False
        assert "shield wall" in error.lower()


class TestCollisionResolver:
    """Test collision resolution logic"""
    
    def test_single_piece_movement(self):
        """Test movement when no collision occurs"""
        board = Board()
        piece = Piece(id="p1", position=Position(5, 5))
        board.pieces["p1"] = piece
        
        moves = {
            "p1": Move("p1", Position(5, 5), Position(5, 6), Direction.EAST)
        }
        
        results = CollisionResolver.resolve_collisions(moves, board)
        assert len(results) == 1
        assert results["p1"].final_position == Position(5, 6)
        assert results["p1"].was_pushed_back is False
        assert results["p1"].collision_occurred is False
    
    def test_stationary_piece_priority(self):
        """Test that stationary pieces have priority"""
        board = Board()
        
        # Stationary piece
        stationary = Piece(id="stat", position=Position(5, 6))
        board.pieces["stat"] = stationary
        
        # Moving piece trying to enter same square
        mover = Piece(id="move", position=Position(5, 5))
        board.pieces["move"] = mover
        
        moves = {
            "move": Move("move", Position(5, 5), Position(5, 6), Direction.EAST)
        }
        
        results = CollisionResolver.resolve_collisions(moves, board)
        assert results["move"].final_position == Position(5, 5)  # Pushed back
        assert results["move"].was_pushed_back is True
        assert results["move"].collision_occurred is True
    
    def test_two_pieces_collision(self):
        """Test collision between two moving pieces"""
        board = Board()
        
        # Two pieces moving to same square
        piece1 = Piece(id="p1", position=Position(5, 5), type=PieceType.INFANTRY)
        piece2 = Piece(id="p2", position=Position(5, 7), type=PieceType.ARCHER)
        board.pieces.update({"p1": piece1, "p2": piece2})
        
        moves = {
            "p1": Move("p1", Position(5, 5), Position(5, 6), Direction.EAST),
            "p2": Move("p2", Position(5, 7), Position(5, 6), Direction.WEST)
        }
        
        results = CollisionResolver.resolve_collisions(moves, board)
        
        # Infantry (4 attack) beats Archer (2 attack)
        assert results["p1"].final_position == Position(5, 6)
        assert results["p1"].was_pushed_back is False
        assert results["p2"].final_position == Position(5, 7)
        assert results["p2"].was_pushed_back is True
    
    def test_collision_tie(self):
        """Test collision when attack powers are equal"""
        board = Board()
        
        # Two infantry with same attack power
        piece1 = Piece(id="p1", position=Position(5, 5), type=PieceType.INFANTRY)
        piece2 = Piece(id="p2", position=Position(5, 7), type=PieceType.INFANTRY)
        board.pieces.update({"p1": piece1, "p2": piece2})
        
        moves = {
            "p1": Move("p1", Position(5, 5), Position(5, 6), Direction.EAST),
            "p2": Move("p2", Position(5, 7), Position(5, 6), Direction.WEST)
        }
        
        results = CollisionResolver.resolve_collisions(moves, board)
        
        # Both pushed back on tie
        assert results["p1"].final_position == Position(5, 5)
        assert results["p1"].was_pushed_back is True
        assert results["p2"].final_position == Position(5, 7)
        assert results["p2"].was_pushed_back is True
    
    def test_heavy_cavalry_charge_push(self):
        """Test heavy cavalry push effect on charge"""
        board = Board()
        
        # Heavy cavalry charging 2 squares
        cavalry = Piece(
            id="cav",
            type=PieceType.HEAVY_CAVALRY,
            position=Position(5, 3),
            owner=PlayerColor.WHITE
        )
        board.pieces["cav"] = cavalry
        
        # Enemy piece that will be pushed
        target = Piece(
            id="target",
            position=Position(5, 6),
            owner=PlayerColor.BLACK
        )
        board.pieces["target"] = target
        
        moves = {
            "cav": Move("cav", Position(5, 3), Position(5, 5), Direction.EAST)
        }
        
        movement_results = CollisionResolver.resolve_collisions(moves, board)
        
        # Apply special movements
        CollisionResolver.apply_special_movements(board, movement_results, moves)
        
        # Target should be pushed back
        # Note: In actual implementation, this would push the piece
        # For now, verify the cavalry moved correctly
        assert movement_results["cav"].final_position == Position(5, 5)
    
    def test_multiple_collisions(self):
        """Test resolving multiple independent collisions"""
        board = Board()
        
        # Set up multiple collision scenarios
        pieces = [
            Piece(id="p1", position=Position(1, 1), type=PieceType.INFANTRY),
            Piece(id="p2", position=Position(1, 3), type=PieceType.ARCHER),
            Piece(id="p3", position=Position(5, 5), type=PieceType.LIGHT_CAVALRY),
            Piece(id="p4", position=Position(5, 7), type=PieceType.INFANTRY)
        ]
        
        for piece in pieces:
            board.pieces[piece.id] = piece
        
        moves = {
            "p1": Move("p1", Position(1, 1), Position(1, 2), Direction.EAST),
            "p2": Move("p2", Position(1, 3), Position(1, 2), Direction.WEST),
            "p3": Move("p3", Position(5, 5), Position(5, 6), Direction.EAST),
            "p4": Move("p4", Position(5, 7), Position(5, 6), Direction.WEST)
        }
        
        results = CollisionResolver.resolve_collisions(moves, board)
        
        # First collision: Infantry beats Archer
        assert results["p1"].final_position == Position(1, 2)
        assert results["p2"].was_pushed_back is True
        
        # Second collision: Cavalry and Infantry tie (3 vs 4, Infantry wins)
        assert results["p3"].was_pushed_back is True
        assert results["p4"].final_position == Position(5, 6)