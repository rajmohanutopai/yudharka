"""
Central configuration for all constants, timeouts, and settings
"""

from typing import Final

# ============================================
# TIMEOUT CONFIGURATIONS
# ============================================

# HTTP Request timeout (for FastAPI middleware)
HTTP_REQUEST_TIMEOUT: Final[float] = 10.0  # seconds

# Firestore operation timeouts
FIRESTORE_TIMEOUT: Final[float] = 10.0  # seconds for general operations
FIRESTORE_INIT_TIMEOUT: Final[float] = 5.0  # seconds for initialization test
FIRESTORE_WRITE_TIMEOUT: Final[float] = 2.0  # seconds for write operations

# Redis operation timeouts
REDIS_TIMEOUT: Final[float] = 2.0  # seconds for general operations
REDIS_INIT_TIMEOUT: Final[float] = 3.0  # seconds for initialization
REDIS_HEALTH_CHECK_TIMEOUT: Final[float] = 1.0  # seconds for health check
REDIS_WRITE_TIMEOUT: Final[float] = 1.5  # seconds for write operations
REDIS_SCAN_TIMEOUT: Final[float] = 3.0  # seconds for scan operations

# WebSocket timeouts
WEBSOCKET_CONNECTION_TIMEOUT: Final[float] = 3.0  # seconds
WEBSOCKET_HEARTBEAT_INTERVAL: Final[float] = 30.0  # seconds
WEBSOCKET_HEARTBEAT_TIMEOUT: Final[float] = 60.0  # seconds

# ============================================
# GAME CONFIGURATIONS
# ============================================

# Turn time limits
DEFAULT_TURN_TIME: Final[int] = 30  # seconds per turn
MAX_TURN_TIME: Final[int] = 300  # 5 minutes max per turn
MIN_TURN_TIME: Final[int] = 10  # 10 seconds min per turn

# Board dimensions
BOARD_SIZE: Final[int] = 10  # 10x10 grid
MIN_BOARD_POSITION: Final[int] = 0
MAX_BOARD_POSITION: Final[int] = 9

# Piece limits
MAX_PIECES_PER_PLAYER: Final[int] = 9
MAX_SIEGE_CHARGE_TURNS: Final[int] = 3
MAX_WAR_ELEPHANT_DAMAGE: Final[int] = 3

# ============================================
# CACHE CONFIGURATIONS
# ============================================

# Redis cache TTL
GAME_STATE_TTL: Final[int] = 900  # 15 minutes
TURN_MOVES_TTL: Final[int] = 120  # 2 minutes
TURN_TIMER_TTL: Final[int] = 60  # 1 minute
USER_SESSION_TTL: Final[int] = 3600  # 1 hour

# ============================================
# API CONFIGURATIONS
# ============================================

# Pagination
DEFAULT_PAGE_SIZE: Final[int] = 20
MAX_PAGE_SIZE: Final[int] = 100

# Rate limiting (if implemented)
API_RATE_LIMIT: Final[int] = 100  # requests per minute
WS_RATE_LIMIT: Final[int] = 30  # messages per minute

# ============================================
# DEVELOPMENT CONFIGURATIONS
# ============================================

# Test game configuration
TEST_GAME_ID: Final[str] = "test-game-id"
TEST_WHITE_PLAYER_ID: Final[str] = "test-player-white"
TEST_BLACK_PLAYER_ID: Final[str] = "test-player-black"

# ============================================
# ERROR MESSAGES
# ============================================

ERROR_TIMEOUT: Final[str] = "Operation timed out after {timeout} seconds"
ERROR_NOT_FOUND: Final[str] = "{resource} not found"
ERROR_UNAUTHORIZED: Final[str] = "Unauthorized access"
ERROR_INVALID_MOVE: Final[str] = "Invalid move: {reason}"
ERROR_GAME_NOT_ACTIVE: Final[str] = "Game is not in active state"

# ============================================
# LOG PREFIXES
# ============================================

LOG_FIRESTORE: Final[str] = "[FIRESTORE]"
LOG_REDIS: Final[str] = "[REDIS]"
LOG_GAME_SERVICE: Final[str] = "[GAME SERVICE]"
LOG_WEBSOCKET: Final[str] = "[WEBSOCKET]"
LOG_API: Final[str] = "[API]"
LOG_INTEGRATION: Final[str] = "[INTEGRATION]"
LOG_TIMEOUT: Final[str] = "[TIMEOUT]"
LOG_ERROR: Final[str] = "[ERROR]"