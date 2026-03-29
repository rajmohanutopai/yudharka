from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from datetime import datetime
import asyncio
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .api.routes import game, moves, auth
from .api.websocket import websocket_router
from .core.services.redis_service import RedisService
from .core.services.broadcast_service import BroadcastService
from .core.utils.constants import HTTP_REQUEST_TIMEOUT, LOG_TIMEOUT

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Yudharka backend...")
    await RedisService.initialize()
    
    # Initialize broadcast service with connection manager
    from .api.websocket.connection_manager import connection_manager
    BroadcastService.set_connection_manager(connection_manager)
    
    yield
    # Shutdown
    logger.info("Shutting down Yudharka backend...")
    await RedisService.close()


app = FastAPI(
    title="Yudharka Game API",
    description="Backend API for Yudharka strategic war chess game",
    version="1.0.0",
    lifespan=lifespan
)


# INTEGRATION: Global request timeout middleware
class TimeoutMiddleware(BaseHTTPMiddleware):
    """Middleware to enforce 3-second timeout on all requests"""
    
    async def dispatch(self, request: Request, call_next):
        try:
            # INTEGRATION: Configurable timeout for all HTTP requests
            response = await asyncio.wait_for(call_next(request), timeout=HTTP_REQUEST_TIMEOUT)
            return response
        except asyncio.TimeoutError:
            logger.error(f"{LOG_TIMEOUT} {request.method} {request.url.path} exceeded {HTTP_REQUEST_TIMEOUT}s timeout")
            return JSONResponse(
                status_code=504,
                content={
                    "detail": f"Request timeout - operation took longer than {HTTP_REQUEST_TIMEOUT} seconds",
                    "error": "TIMEOUT"
                }
            )

# Add timeout middleware first (before CORS)
app.add_middleware(TimeoutMiddleware)

# Configure CORS
# INTEGRATION: Allow frontend dev server connections
allowed_origins = [
    "http://localhost:3015",  # Custom frontend port
    "http://localhost:3000",  # Common React port
    "http://localhost:5173",  # Vite default port
    "http://localhost:5174",  # Vite alternate port
    "http://127.0.0.1:3015",
    "http://127.0.0.1:5173",
    "https://yudharka.web.app"  # Production
]

logger.info(f"CORS configured for origins: {allowed_origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    expose_headers=["Content-Type"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(game.router, prefix="/api/games", tags=["games"])
app.include_router(moves.router, prefix="/api/games", tags=["moves"])
app.include_router(websocket_router, prefix="/ws", tags=["websocket"])


@app.get("/")
async def root():
    return {"message": "Yudharka Game API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    try:
        # Check Redis connection
        redis_healthy = await RedisService.health_check()
        return {
            "status": "healthy" if redis_healthy else "degraded",
            "services": {
                "api": "healthy",
                "redis": "healthy" if redis_healthy else "unhealthy"
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy"
        }


@app.get("/api/test")
async def test_endpoint():
    """Test endpoint for debugging connection issues"""
    return {
        "message": "Connection successful!",
        "timestamp": datetime.utcnow().isoformat(),
        "cors_test": "If you see this, CORS is working"
    }