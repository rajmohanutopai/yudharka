from typing import Optional, List, Dict, Any
from google.cloud import firestore
from google.cloud.firestore_v1 import AsyncClient
import os
import logging
from datetime import datetime, timezone
import asyncio
from functools import wraps

from ..models.game import GameModel
from ..utils.constants import (
    FIRESTORE_TIMEOUT, FIRESTORE_INIT_TIMEOUT, FIRESTORE_WRITE_TIMEOUT,
    LOG_FIRESTORE, LOG_TIMEOUT, LOG_ERROR, ERROR_TIMEOUT
)

logger = logging.getLogger(__name__)

def with_timeout(timeout: float = FIRESTORE_TIMEOUT):
    """Decorator to add timeout to async functions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
            except asyncio.TimeoutError:
                logger.error(f"{LOG_FIRESTORE} {LOG_TIMEOUT} {func.__name__} exceeded {timeout}s timeout")
                raise Exception(ERROR_TIMEOUT.format(timeout=timeout))
        return wrapper
    return decorator


class FirestoreService:
    """Service for Firestore operations with timeouts"""
    
    _db: Optional[AsyncClient] = None
    
    @classmethod
    async def initialize(cls):
        """Initialize Firestore client with timeout"""
        try:
            # For local development, you might use the emulator
            emulator_host = os.getenv("FIRESTORE_EMULATOR_HOST")
            project_id = os.getenv("FIREBASE_PROJECT_ID", "yudharka-97535")
            
            if emulator_host:
                logger.info(f"[FIRESTORE INIT] Using Firestore emulator at {emulator_host}")
            else:
                logger.info(f"[FIRESTORE INIT] Using real Firestore for project: {project_id}")
                logger.info(f"[FIRESTORE INIT] Service account: {os.getenv('GOOGLE_APPLICATION_CREDENTIALS', 'Not set')}")
            
            cls._db = firestore.AsyncClient(project=project_id)
            logger.info("[FIRESTORE INIT] AsyncClient created successfully")
            
            # Test connection with a simple operation (with timeout)
            try:
                logger.info("[FIRESTORE INIT] Testing connection...")
                await asyncio.wait_for(
                    cls._db.collection('_health').document('test').get(),
                    timeout=FIRESTORE_INIT_TIMEOUT
                )
                logger.info("[FIRESTORE INIT] Client initialized and connected successfully")
            except asyncio.TimeoutError:
                logger.warning("[FIRESTORE INIT] Connection test timed out - Firestore may be slow or not configured")
            
        except Exception as e:
            logger.error(f"[FIRESTORE INIT] Failed to initialize: {str(e)}")
            # Don't raise here - let individual operations fail with better error messages
    
    @classmethod
    @with_timeout(2.0)  # 2 second timeout for saves
    async def save_game(cls, game: GameModel):
        """Save or update a game with timeout"""
        if not cls._db:
            await cls.initialize()
        
        logger.debug(f"[FIRESTORE] Saving game {game.id}")
        game_dict = game.model_dump() if hasattr(game, 'model_dump') else game.dict()
        
        # Convert datetime objects to timestamps
        for field in ["created_at", "started_at", "completed_at"]:
            if game_dict.get(field) and isinstance(game_dict[field], datetime):
                game_dict[field] = game_dict[field]
        
        # Save to Firestore
        doc_ref = cls._db.collection("games").document(game.id)
        await doc_ref.set(game_dict)
        
        logger.info(f"[FIRESTORE] Saved game {game.id}")
    
    @classmethod
    @with_timeout()  # Uses default FIRESTORE_TIMEOUT
    async def get_game(cls, game_id: str) -> Optional[GameModel]:
        """Get a game by ID with timeout"""
        logger.info(f"[FIRESTORE] get_game called for game_id: {game_id}")
        
        if not cls._db:
            logger.info("[FIRESTORE] DB not initialized, initializing now...")
            await cls.initialize()
        
        try:
            logger.info(f"[FIRESTORE] Fetching document from collection 'games' with id: {game_id}")
            doc_ref = cls._db.collection("games").document(game_id)
            logger.debug(f"[FIRESTORE] Document reference created: {doc_ref.path}")
            
            doc = await doc_ref.get()
            logger.info(f"[FIRESTORE] Document fetch completed. Exists: {doc.exists}")
            
            if doc.exists:
                logger.info(f"[FIRESTORE] Game {game_id} found, converting to GameModel")
                data = doc.to_dict()
                logger.debug(f"[FIRESTORE] Game data: {list(data.keys()) if data else 'None'}")
                return GameModel(**data)
            
            logger.warning(f"[FIRESTORE] Game {game_id} not found in Firestore")
            return None
        except Exception as e:
            logger.error(f"[FIRESTORE ERROR] Failed to get game {game_id}: {str(e)}")
            logger.error(f"[FIRESTORE ERROR] Exception type: {type(e).__name__}")
            import traceback
            logger.error(f"[FIRESTORE ERROR] Traceback: {traceback.format_exc()}")
            raise
    
    @classmethod
    @with_timeout()  # Uses default FIRESTORE_TIMEOUT
    async def get_active_games(cls, user_id: str) -> List[GameModel]:
        """Get active games for a user with timeout"""
        if not cls._db:
            await cls.initialize()
        
        logger.debug(f"[FIRESTORE] Fetching active games for user {user_id}")
        games = []
        
        # Query for games where user is white player
        query = cls._db.collection("games").where(
            "white_player_id", "==", user_id
        ).where("status", "==", "active")
        
        async for doc in query.stream():
            games.append(GameModel(**doc.to_dict()))
        
        # Query for games where user is black player
        query = cls._db.collection("games").where(
            "black_player_id", "==", user_id
        ).where("status", "==", "active")
        
        async for doc in query.stream():
            games.append(GameModel(**doc.to_dict()))
        
        logger.info(f"[FIRESTORE] Found {len(games)} active games for user {user_id}")
        return games
    
    @classmethod
    @with_timeout(2.0)  # 2 second timeout
    async def save_user(cls, user_id: str, user_data: Dict[str, Any]):
        """Save or update user data with timeout"""
        if not cls._db:
            await cls.initialize()
        
        logger.debug(f"[FIRESTORE] Saving user {user_id}")
        doc_ref = cls._db.collection("users").document(user_id)
        await doc_ref.set(user_data, merge=True)
        logger.info(f"[FIRESTORE] Saved user {user_id}")
    
    @classmethod
    @with_timeout(3.0)  # 3 second timeout
    async def get_user(cls, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user data with timeout"""
        if not cls._db:
            await cls.initialize()
        
        logger.debug(f"[FIRESTORE] Fetching user {user_id}")
        doc_ref = cls._db.collection("users").document(user_id)
        doc = await doc_ref.get()
        
        if doc.exists:
            logger.info(f"[FIRESTORE] User {user_id} found")
            return doc.to_dict()
        
        logger.warning(f"[FIRESTORE] User {user_id} not found")
        return None
    
    @classmethod
    @with_timeout(3.0)  # 3 second timeout
    async def save_match_record(cls, game: GameModel):
        """Save completed game to matches collection with timeout"""
        if not cls._db:
            await cls.initialize()
        
        if game.status != "completed":
            return
        
        logger.debug(f"[FIRESTORE] Saving match record for game {game.id}")
        match_data = game.dict()
        match_data["match_id"] = game.id
        
        # Save to matches collection
        doc_ref = cls._db.collection("matches").document(game.id)
        await doc_ref.set(match_data)
        
        # Update player statistics
        await cls._update_player_stats(game)
        logger.info(f"[FIRESTORE] Saved match record for game {game.id}")
    
    @classmethod
    @with_timeout(2.0)  # 2 second timeout for updates
    async def _update_player_stats(cls, game: GameModel):
        """Update player statistics after a game with timeout"""
        white_player_ref = cls._db.collection("users").document(game.white_player_id)
        black_player_ref = cls._db.collection("users").document(game.black_player_id)
        
        logger.debug(f"[FIRESTORE] Updating player stats for game {game.id}")
        
        # Determine winner and update stats
        if game.winner == "white":
            await white_player_ref.update({
                "stats.gamesPlayed": firestore.Increment(1),
                "stats.wins": firestore.Increment(1),
                "lastActive": datetime.now(timezone.utc)
            })
            await black_player_ref.update({
                "stats.gamesPlayed": firestore.Increment(1),
                "stats.losses": firestore.Increment(1),
                "lastActive": datetime.now(timezone.utc)
            })
        elif game.winner == "black":
            await white_player_ref.update({
                "stats.gamesPlayed": firestore.Increment(1),
                "stats.losses": firestore.Increment(1),
                "lastActive": datetime.now(timezone.utc)
            })
            await black_player_ref.update({
                "stats.gamesPlayed": firestore.Increment(1),
                "stats.wins": firestore.Increment(1),
                "lastActive": datetime.now(timezone.utc)
            })
        else:
            # Draw
            await white_player_ref.update({
                "stats.gamesPlayed": firestore.Increment(1),
                "stats.draws": firestore.Increment(1),
                "lastActive": datetime.now(timezone.utc)
            })
            await black_player_ref.update({
                "stats.gamesPlayed": firestore.Increment(1),
                "stats.draws": firestore.Increment(1),
                "lastActive": datetime.now(timezone.utc)
            })
        
        logger.info(f"[FIRESTORE] Updated player stats for game {game.id}")