from enum import Enum, auto


class PieceType(str, Enum):
    KING = "king"
    INFANTRY = "infantry"
    LIGHT_CAVALRY = "light_cavalry"
    HEAVY_CAVALRY = "heavy_cavalry"
    ARCHER = "archer"
    SIEGE_ENGINE = "siege_engine"
    WAR_ELEPHANT = "war_elephant"


class Direction(str, Enum):
    NORTH = "north"
    NORTHEAST = "northeast"
    EAST = "east"
    SOUTHEAST = "southeast"
    SOUTH = "south"
    SOUTHWEST = "southwest"
    WEST = "west"
    NORTHWEST = "northwest"


class TerrainType(str, Enum):
    PLAINS = "plains"
    HIDDEN = "hidden"
    FOREST = "forest"
    HILL = "hill"
    FORTIFICATION = "fortification"
    RIVER = "river"


class GamePhase(str, Enum):
    SETUP = "setup"
    PLANNING = "planning"
    RESOLUTION = "resolution"
    GAME_OVER = "game_over"


class PlayerColor(str, Enum):
    WHITE = "white"
    BLACK = "black"


class GameStatus(str, Enum):
    SETUP = "setup"
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"