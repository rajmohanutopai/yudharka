import pytest
from app.core.game_engine import (
    Board, Piece, Position, CombatResolver, Combat,
    PieceType, PlayerColor, Direction, TerrainType, TerrainTile
)


class TestCombatResolver:
    """Test combat resolution logic"""
    
    def test_identify_melee_combats(self):
        """Test identifying melee combat situations"""
        board = Board()
        
        # Place two adjacent opposing pieces
        white_piece = Piece(
            id="w1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5),
            facing=Direction.NORTH
        )
        black_piece = Piece(
            id="b1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(4, 5),
            facing=Direction.SOUTH
        )
        
        board.pieces.update({"w1": white_piece, "b1": black_piece})
        
        combats = CombatResolver.identify_combats(board)
        assert len(combats) == 1
        
        combat = combats[0]
        assert combat.is_ranged is False
        assert {combat.attacker_id, combat.defender_id} == {"w1", "b1"}
    
    def test_directional_combat(self):
        """Test combat with directional defense values"""
        board = Board()
        
        # Attacker facing north, defender facing north (rear attack)
        attacker = Piece(
            id="att",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5),
            facing=Direction.NORTH
        )
        defender = Piece(
            id="def",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(4, 5),
            facing=Direction.NORTH
        )
        
        board.pieces.update({"att": attacker, "def": defender})
        
        combats = CombatResolver.identify_combats(board)
        combat = next(c for c in combats if c.attacker_id == "att")
        
        # Infantry attack (4) vs rear defense (1)
        assert combat.attack_points == 4
        assert combat.defense_points == 1
        assert combat.attacker_wins is True
    
    def test_ranged_combat_archer(self):
        """Test archer ranged attacks"""
        board = Board()
        
        archer = Piece(
            id="archer",
            type=PieceType.ARCHER,
            owner=PlayerColor.WHITE,
            position=Position(5, 5),
            facing=Direction.NORTH
        )
        target = Piece(
            id="target",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(5, 7),  # 2 squares east
            facing=Direction.WEST
        )
        
        board.pieces.update({"archer": archer, "target": target})
        
        combats = CombatResolver.identify_combats(board)
        ranged_combats = [c for c in combats if c.is_ranged]
        
        assert len(ranged_combats) == 1
        combat = ranged_combats[0]
        assert combat.attacker_id == "archer"
        assert combat.attack_points == 3  # Archer ranged attack
        assert combat.defense_points == 4  # Infantry front defense
    
    def test_ranged_combat_siege_engine(self):
        """Test siege engine ranged attacks"""
        board = Board()
        
        siege = Piece(
            id="siege",
            type=PieceType.SIEGE_ENGINE,
            owner=PlayerColor.WHITE,
            position=Position(5, 1),
            siege_charge_turns=3  # Fully charged
        )
        target = Piece(
            id="target",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(5, 6),  # 5 squares away
            facing=Direction.WEST
        )
        
        board.pieces.update({"siege": siege, "target": target})
        
        combats = CombatResolver.identify_combats(board)
        siege_combats = [c for c in combats if c.attacker_id == "siege"]
        
        assert len(siege_combats) == 1
        combat = siege_combats[0]
        assert combat.is_ranged is True
        assert combat.attack_points == 8
        assert combat.attacker_wins is True  # Siege always wins
    
    def test_line_of_sight_blocking(self):
        """Test that ranged attacks require line of sight"""
        board = Board()
        
        archer = Piece(
            id="archer",
            type=PieceType.ARCHER,
            owner=PlayerColor.WHITE,
            position=Position(5, 5)
        )
        target = Piece(
            id="target",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(5, 8)
        )
        blocker = Piece(
            id="blocker",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 6)
        )
        
        board.pieces.update({
            "archer": archer,
            "target": target,
            "blocker": blocker
        })
        
        combats = CombatResolver.identify_combats(board)
        ranged_combats = [c for c in combats if c.is_ranged]
        
        # Should not identify ranged combat due to blocker
        assert len(ranged_combats) == 0
    
    def test_multiple_attackers(self):
        """Test multiple pieces attacking same defender"""
        board = Board()
        
        defender = Piece(
            id="def",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(5, 5),
            facing=Direction.NORTH
        )
        
        # Place attackers around defender
        attackers = [
            Piece(id="a1", type=PieceType.INFANTRY, owner=PlayerColor.WHITE,
                  position=Position(4, 5)),  # North
            Piece(id="a2", type=PieceType.ARCHER, owner=PlayerColor.WHITE,
                  position=Position(5, 6))   # East
        ]
        
        board.pieces["def"] = defender
        for attacker in attackers:
            board.pieces[attacker.id] = attacker
        
        combats = CombatResolver.identify_combats(board)
        
        # Should identify 2 combats against the defender
        defender_combats = [c for c in combats if c.defender_id == "def"]
        assert len(defender_combats) == 2
    
    def test_resolve_single_combat(self):
        """Test resolving a single combat"""
        board = Board()
        
        attacker = Piece(id="att", type=PieceType.INFANTRY, owner=PlayerColor.WHITE)
        defender = Piece(id="def", type=PieceType.ARCHER, owner=PlayerColor.BLACK)
        board.pieces.update({"att": attacker, "def": defender})
        
        combat = Combat(
            attacker_id="att",
            defender_id="def",
            is_ranged=False,
            attack_points=4,
            defense_points=2,
            attacker_wins=True
        )
        
        results = CombatResolver.resolve_combats([combat], board)
        
        assert len(results) == 1
        assert results[0].captured_piece_id == "def"
        assert board.pieces["def"].is_alive is False
        assert board.pieces["att"].is_alive is True
    
    def test_resolve_multiple_attackers_sum(self):
        """Test that multiple attackers sum their attack points"""
        board = Board()
        
        defender = Piece(
            id="def",
            type=PieceType.HEAVY_CAVALRY,
            owner=PlayerColor.BLACK
        )
        board.pieces["def"] = defender
        
        # Two weak attackers that together can defeat cavalry
        combats = [
            Combat("a1", "def", False, attack_points=3, defense_points=5, attacker_wins=False),
            Combat("a2", "def", False, attack_points=3, defense_points=5, attacker_wins=False)
        ]
        
        results = CombatResolver.resolve_combats(combats, board)
        
        # Combined 6 attack > 5 defense
        assert any(r.captured_piece_id == "def" for r in results)
        assert board.pieces["def"].is_alive is False
    
    def test_war_elephant_damage_and_switch(self):
        """Test war elephant taking damage and switching sides"""
        board = Board()
        
        elephant = Piece(
            id="elephant",
            type=PieceType.WAR_ELEPHANT,
            owner=PlayerColor.BLACK,
            damage_taken=2  # Already damaged
        )
        board.pieces["elephant"] = elephant
        
        combat = Combat(
            attacker_id="att",
            defender_id="elephant",
            is_ranged=False,
            attack_points=8,
            defense_points=6,
            attacker_wins=True
        )
        
        results = CombatResolver.resolve_combats([combat], board)
        
        # Elephant should switch sides instead of being captured
        assert len(results) == 1
        assert results[0].war_elephant_switched is True
        assert results[0].captured_piece_id is None
        assert board.pieces["elephant"].is_alive is True
        assert board.pieces["elephant"].owner == PlayerColor.WHITE  # Switched!
        assert board.pieces["elephant"].damage_taken == 0  # Reset
    
    def test_terrain_combat_bonuses(self):
        """Test terrain effects on combat"""
        board = Board()
        
        # Infantry in forest gets +1 attack
        infantry = Piece(
            id="inf",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5)
        )
        board.pieces["inf"] = infantry
        board.terrain[(5, 5)] = TerrainTile(Position(5, 5), TerrainType.FOREST)
        
        # Calculate attack with terrain bonus
        attack_points = CombatResolver._calculate_attack_points(
            infantry, board, is_ranged=False
        )
        assert attack_points == 5  # Base 4 + 1 forest bonus
    
    def test_simultaneous_combat(self):
        """Test that combat is simultaneous (both can capture)"""
        board = Board()
        
        # Two pieces attacking each other
        piece1 = Piece(
            id="p1",
            type=PieceType.INFANTRY,
            owner=PlayerColor.WHITE,
            position=Position(5, 5),
            facing=Direction.EAST
        )
        piece2 = Piece(
            id="p2",
            type=PieceType.INFANTRY,
            owner=PlayerColor.BLACK,
            position=Position(5, 6),
            facing=Direction.WEST
        )
        
        board.pieces.update({"p1": piece1, "p2": piece2})
        
        # Both attacking each other's front (high defense)
        combats = CombatResolver.identify_combats(board)
        
        # Should identify 2 combats (each attacking the other)
        assert len(combats) == 2
        
        # If both were attacking rear, both could be captured
        piece1.facing = Direction.WEST
        piece2.facing = Direction.EAST
        
        combats = CombatResolver.identify_combats(board)
        results = CombatResolver.resolve_combats(combats, board)
        
        # Both should be captured (4 attack > 1 rear defense)
        captured_ids = {r.captured_piece_id for r in results if r.captured_piece_id}
        assert len(captured_ids) == 2