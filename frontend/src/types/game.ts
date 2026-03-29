export enum PieceType {
  KING = "king",
  INFANTRY = "infantry",
  LIGHT_CAVALRY = "light_cavalry",
  HEAVY_CAVALRY = "heavy_cavalry",
  ARCHER = "archer",
  SIEGE_ENGINE = "siege_engine",
  WAR_ELEPHANT = "war_elephant"
}

export enum Direction {
  NORTH = "north",
  NORTHEAST = "northeast",
  EAST = "east",
  SOUTHEAST = "southeast",
  SOUTH = "south",
  SOUTHWEST = "southwest",
  WEST = "west",
  NORTHWEST = "northwest"
}

export enum TerrainType {
  PLAINS = "plains",
  HIDDEN = "hidden",
  FOREST = "forest",
  HILL = "hill",
  FORTIFICATION = "fortification",
  RIVER = "river"
}

export enum PlayerColor {
  WHITE = "white",
  BLACK = "black"
}

export enum GameStatus {
  SETUP = "setup",
  ACTIVE = "active",
  COMPLETED = "completed",
  ABANDONED = "abandoned"
}

export interface Position {
  row: number;
  col: number;
}

export interface Piece {
  id: string;
  type: PieceType;
  owner: PlayerColor;
  position: Position;
  facing: Direction;
  is_alive: boolean;
  siege_charge_turns: number;
  damage_taken: number;
}

export interface TerrainTile {
  position: Position;
  type: TerrainType;
}

export interface BoardState {
  pieces: Piece[];
  terrain: TerrainTile[];
}

export interface Move {
  piece_id: string;
  from_position: Position;
  to_position: Position;
  facing: Direction;
}

export interface Game {
  id: string;
  white_player_id: string;
  black_player_id: string;
  status: GameStatus;
  current_turn: number;
  board_state: BoardState;
  turn_time_seconds: number;
  winner?: PlayerColor;
  victory_reason?: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

export interface GameStateResponse {
  game: Game;
  your_color: PlayerColor;
  time_remaining?: number;
  can_submit_moves: boolean;
}

export interface TurnResult {
  turn_number: number;
  movements: Array<{
    piece_id: string;
    final_position: Position;
    was_pushed_back: boolean;
  }>;
  combats: Array<{
    attacker_id: string;
    defender_id: string;
    captured_piece_id?: string;
    war_elephant_switched: boolean;
  }>;
  special_effects: string[];
  new_board_state: BoardState;
}