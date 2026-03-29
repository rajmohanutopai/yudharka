from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from firebase_admin import auth as firebase_auth
from pydantic import BaseModel
import logging

# Import to ensure Firebase is initialized
from ...core import firebase_init

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)


class UserInfo(BaseModel):
    uid: str
    email: Optional[str] = None
    display_name: Optional[str] = None


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> UserInfo:
    """Verify Firebase JWT token and return user info"""
    try:
        # Verify the token
        decoded_token = firebase_auth.verify_id_token(credentials.credentials)
        
        return UserInfo(
            uid=decoded_token['uid'],
            email=decoded_token.get('email'),
            display_name=decoded_token.get('name')
        )
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )


@router.post("/verify")
async def verify_token(current_user: UserInfo = Depends(get_current_user)):
    """Verify user's authentication token"""
    return {
        "valid": True,
        "user": current_user
    }


@router.get("/me")
async def get_me(current_user: UserInfo = Depends(get_current_user)):
    """Get current user information"""
    return current_user