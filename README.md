# Yudharka: Game Development Requirements Document

## 1. Game Overview

### 1.1 Concept
Yudharka is a strategic board game that combines chess-like clarity with historical military tactics. Players command armies of 9 pieces each, moving ALL pieces simultaneously each turn to create realistic battlefield dynamics.

Real-time strategy where both generals have 30 seconds to command their entire army, then watch their plans collide

### 1.2 Core Innovation
- Simultaneous movement of all pieces (like Into the Breach)
- Directional facing and flanking mechanics
- Binary capture with point-based combat resolution
- Player-placed terrain affecting strategy
- It is turn after turn game. Each turn, both teams get some amount of time to make decision. Once timer ends, both teams moves happen simultaneously. 

### 1.3 Target Platform
- **Primary**: Web-based 
- **Secondary**: Mobile apps (iOS/Android - Flutter)

## 2. Game Components

### 2.1 Board
- **Size**: 10x10 grid (100 squares)
- **Visual**: Clear grid with terrain overlay capabilities
- **Coordinate system**: A1-J10 for notation

### 2.2 Armies
Each player commands 9 pieces:
Unit  		  |		 
- 1 King	  |		
- 1 Siege Engine  | 		
- 1 Light Cavalry |		
- 1 Heavy Cavalry |		
- 2 Archers	  |		
- 2 Infantry	  |		
- 1 War Elephant  |		

### 2.3 Terrain Types
- **Plains**: No effect (default)
- **Hidden**: Other team does not see who is in it - until they are adjacent to it. Hidden gives you two sqaures - not 1.
- **Forest**: Blocks line of sight for ranged attacks. Infantry gets +1 Attack
- **Hill**: +2 defense points, archers can shoot over adjacent units
- **Fortification**: Only Siege Engines and War Elephants can destroy
- **River**: Costs 2 movement points to cross

## 3. Unit Specifications

### 3.1 King
- **Movement**: 1 square any direction
- **Attack Points**: 3
- **Defense Points**: Front: 3, Side: 2, Rear: 1
- **Special**: Game ends if captured
- **Notes**: Must be protected at all costs

### 3.2 Infantry
- **Movement**: 1 square any direction
- **Attack Points**: 4
- **Defense Points**: Front: 4, Side: 2, Rear: 1
- **Special**: When 2+ adjacent, enemies cannot move through them (shield wall)
- **Special**: If stationary this turn, gains +2 defense points

### 3.3 Light Cavalry
- **Movement**: 3 squares any direction
- **Attack Points**: 3
- **Defense Points**: Front: 3, Side: 2, Rear: 1
- **Special**: Can move-attack-move (split movement around attack)
- **Notes**: Hit-and-run tactics

### 3.4 Heavy Cavalry
- **Movement**: 2 squares straight lines only (orthogonal)
- **Attack Points**: 6
- **Defense Points**: Front: 5, Side: 3, Rear: 2
- **Special**: If moved 2 squares to attack, pushes defender back 1 square
- **Notes**: Devastating charges but predictable movement

### 3.5 Archer
- **Movement**: 2 squares diagonally only
- **Attack Points**: 2 (melee) or 3 (ranged)
- **Defense Points**: Front: 2, Side: 1, Rear: 1
- **Special**: Can shoot 2 squares orthogonally without moving
- **Special**: Cannot shoot through units (except from hills)

### 3.6 Siege Engine
- **Movement**: Cannot move after placement
- **Attack Points**: 8 (after charged)
- **Defense Points**: All sides: 2
- **Special**: Place anywhere in back 2 rows during setup
- **Special**: Must charge for 3 turns, then can attack 4+ squares away in straight lines
- **Special**: Destroys fortifications

### 3.7 War Elephant
- **Movement**: 1 square any direction
- **Attack Points**: 7
- **Defense Points**: Front: 6, Side: 5, Rear: 3
- **Special**: When moving, pushes all adjacent units 1 square away
- **Special**: After taking 3 total attacks, panics and switches sides
- **Notes**: Powerful but risky

## 4. Game Rules

### 4.1 Setup Phase
1. Players place pieces in their first 2 rows
2. Each player places 3 terrain tiles in their half of the board
3. Siege Engines placed last (can be anywhere in back 2 rows)

### 4.2 Turn Structure
1. **Planning Phase**: Both players secretly plan moves for ALL pieces
2. **Reveal Phase**: Moves revealed simultaneously
3. **Movement Resolution**: 
   - All pieces move to new positions
   - Collisions resolved (see 4.3)
4. **Combat Resolution**: All combats resolved simultaneously
5. **Facing Phase**: Players choose facing for pieces that moved

### 4.3 Collision Resolution
When two pieces attempt to enter the same square:
- If one piece was stationary: stationary piece holds position
- If both moved: Compare attack points (including directional modifiers)
- Higher total wins the square, lower is pushed back
- Ties: Both pieces pushed back to starting positions

### 4.4 Combat Resolution
- Compare attacker's Attack Points vs defender's Defense Points (based on facing)
- Higher total captures the enemy piece
- Simultaneous combat: Both pieces can capture each other
- Multiple attackers on one defender: Add all attack points

### 4.5 Facing Rules
- Pieces face the direction they last moved
- If piece didn't move, player may rotate it during Facing Phase
- Facing determines which defense value applies
- Visual indicator required for facing direction

### 4.6 Line of Sight
- Archers and Siege Engines require clear orthogonal path
- Forest blocks line of sight
- Hills allow shooting over adjacent units
- Friendly units block line of sight (except from hills)

### 4.7 Victory Conditions
- **Primary**: Capture enemy King
- **Secondary**: Enemy cannot make legal moves (stalemate)

## 5. User Interface Requirements

### 5.1 Game Board Display
- Clear grid with coordinate labels
- Terrain clearly visible under pieces
- Pieces show facing direction (arrow or highlight)
- Attacked squares highlighted during planning
- Movement paths shown during planning

### 5.2 Planning Interface
- Click piece to select
- Show legal moves highlighted
- Drag to destination or click destination
- Arrow shows facing after move
- "Undo" button for each piece
- "Confirm all moves" button

### 5.3 Information Display
- Current turn number
- Siege Engine charge status (1/3, 2/3, ready)
- War Elephant damage taken (0/3, 1/3, etc.)
- Captured pieces display
- Last turn's moves (replay available)

### 5.4 Combat Preview
- Hover over enemy to see potential combat result
- Show: Your Attack vs Their Defense (from current angle)
- Warning if combat would be lost

## 6. Technical Requirements

### 6.1 Core Systems
- Simultaneous move resolution engine
- Collision detection and resolution
- Line of sight calculation
- Combat calculator with directional modifiers
- Turn replay system

### 6.2 Multiplayer
- Real-time move submission
- Turn timer (suggested: 2-3 minutes)
- Disconnect handling
- Spectator mode
- ELO/ranking system

### 6.3 AI Requirements (Single Player)
- Multiple difficulty levels
- AI must consider:
  - Flanking opportunities
  - Terrain advantages
  - Piece coordination
  - King safety
  - Siege Engine timing

## 7. Optional Features (Post-Launch)

### 7.1 Advanced Modes
- **Campaign Mode**: Series of scenarios with objectives
- **War Mode**: 3 Battles (Games) in a series. King dies, War is lost. If draw, the difference between the teams will be the continued in the next battle.

### 7.2 Quality of Life
- Move notation system for sharing games
- Puzzle mode (achieve checkmate in X turns)
- Tutorial campaign teaching mechanics
- Community-created terrain layouts

## 8. Balance Considerations

### 8.1 Playtesting Focus
- Is Heavy Cavalry too dominant?
- Does Siege Engine charge time feel right?
- Is War Elephant risk/reward balanced?
- Do games end too quickly/slowly?
- Is king too vulnerable to early rushes?

### 8.2 Adjustable Parameters
These values should be easily tweakable based on playtesting:
- All attack/defense point values
- Movement ranges
- Siege Engine charge time
- War Elephant panic threshold
- Terrain effect magnitudes

## 9. Example Opening Setup

```
Row 2: [Infantry] [Archer] [Heavy Cavalry] [King] [Light Cavalry] [Archer] [Infantry]
Row 1: [War Elephant] [Empty] [Siege Engine] [Empty] [Empty] [Empty] [Empty]
```

Note: Players choose exact placement during setup phase.

## 10. Development Priorities

### Phase 1 (MVP)
1. Basic movement and combat
2. All 9 piece types working
3. Multiplayer functionality
4. Basic UI

### Phase 2
1. Terrain system
2. Tutorial
3. AI opponent
4. Polish and animations

### Phase 3
1. Ranking system
2. Advanced modes
3. Mobile apps
4. Community features

---

**This document represents the complete game design. All mechanics have been designed to work together as a cohesive system. Changes to one element may require rebalancing others.**
