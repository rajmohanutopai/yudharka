#!/usr/bin/env python3
"""
Test if backend can read from Firestore
"""

import os
import sys
import asyncio
from google.cloud import firestore

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.services.firestore_service import FirestoreService
from app.core.services.game_service import GameService
from app.core.services.redis_service import RedisService

async def test_firestore_read():
    """Test reading from Firestore"""
    print("Testing Firestore read operations...")
    print("=" * 50)
    
    # Check environment
    emulator = os.getenv("FIRESTORE_EMULATOR_HOST")
    if emulator:
        print(f"⚠️  WARNING: FIRESTORE_EMULATOR_HOST is set to: {emulator}")
        print("   The backend will try to use the emulator instead of real Firestore!")
        print("   Run: unset FIRESTORE_EMULATOR_HOST")
        return
    
    print("✅ Using real Firestore (no emulator)")
    
    try:
        # Test 1: Direct Firestore read
        print("\n1. Testing direct Firestore read...")
        db = firestore.Client()
        doc_ref = db.collection("games").document("test-game-id")
        doc = doc_ref.get()
        
        if doc.exists:
            data = doc.to_dict()
            print(f"✅ Found test game! Status: {data.get('status')}")
            print(f"   Pieces: {len(data.get('board_state', {}).get('pieces', []))}")
        else:
            print("❌ Test game not found!")
            
    except Exception as e:
        print(f"❌ Direct read failed: {e}")
    
    try:
        # Test 2: Using FirestoreService
        print("\n2. Testing FirestoreService...")
        await FirestoreService.initialize()
        game = await FirestoreService.get_game("test-game-id")
        
        if game:
            print(f"✅ FirestoreService found game! Turn: {game.current_turn}")
        else:
            print("❌ FirestoreService couldn't find game")
            
    except Exception as e:
        print(f"❌ FirestoreService failed: {e}")
        import traceback
        traceback.print_exc()
    
    try:
        # Test 3: Using GameService (with Redis)
        print("\n3. Testing GameService (requires Redis)...")
        
        # Initialize Redis first
        try:
            await RedisService.initialize()
            print("   Redis initialized")
        except Exception as e:
            print(f"   ⚠️  Redis not available: {e}")
            print("   Skipping GameService test (requires Redis)")
            return
            
        game = await GameService.get_game("test-game-id")
        
        if game:
            print(f"✅ GameService found game! Status: {game.status}")
        else:
            print("❌ GameService couldn't find game")
            
    except Exception as e:
        print(f"❌ GameService failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print(f"GOOGLE_APPLICATION_CREDENTIALS: {os.getenv('GOOGLE_APPLICATION_CREDENTIALS')}")
    print(f"FIRESTORE_EMULATOR_HOST: {os.getenv('FIRESTORE_EMULATOR_HOST') or 'Not set (good!)'}")
    print()
    
    asyncio.run(test_firestore_read())