import os
import logging
import firebase_admin
from firebase_admin import credentials

logger = logging.getLogger(__name__)

# Initialize Firebase Admin SDK
def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    try:
        # Check if already initialized
        firebase_admin.get_app()
        logger.info("Firebase already initialized")
    except ValueError:
        # Not initialized yet
        # INTEGRATION: Use standard Google Application Credentials
        cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            
        if cred_path and os.path.exists(cred_path):
            # Use service account
            logger.info(f"[FIREBASE INIT] Using service account from: {cred_path}")
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
            logger.info("[FIREBASE INIT] Firebase initialized with service account")
        else:
            # Log detailed error for debugging
            logger.warning("[FIREBASE INIT] No service account key found")
            logger.warning(f"[FIREBASE INIT] GOOGLE_APPLICATION_CREDENTIALS: {os.getenv('GOOGLE_APPLICATION_CREDENTIALS')}")
            
            # Try to initialize with default credentials (for emulator)
            try:
                firebase_admin.initialize_app()
                logger.info("[FIREBASE INIT] Firebase initialized with default credentials")
            except Exception as e:
                logger.error(f"[FIREBASE INIT] Failed to initialize Firebase: {e}")
                raise

# Initialize on module import
initialize_firebase()