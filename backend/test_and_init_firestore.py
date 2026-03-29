#!/usr/bin/env python3
"""
Test Firestore connection and initialize with test data
"""

import os
import sys
import time
from datetime import datetime, timezone
from google.cloud import firestore
import firebase_admin
from firebase_admin import credentials
import google.auth

print("=" * 60)
print("FIRESTORE CONNECTION TEST AND INITIALIZATION")
print("=" * 60)

# Check environment
print("\n1. Checking environment variables...")
project_id = os.getenv("FIREBASE_PROJECT_ID", "yudharka-97535")
cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

print(f"   Project ID: {project_id}")
print(f"   Credentials: {cred_path}")

if not cred_path:
    print("❌ ERROR: GOOGLE_APPLICATION_CREDENTIALS not set!")
    sys.exit(1)

if not os.path.exists(cred_path):
    print(f"❌ ERROR: Credentials file not found at {cred_path}")
    sys.exit(1)

print("✅ Environment variables OK")

# Initialize Firebase Admin
print("\n2. Initializing Firebase Admin SDK...")
try:
    app = firebase_admin.get_app()
    print("   Firebase already initialized")
except ValueError:
    cred = credentials.Certificate(cred_path)
    app = firebase_admin.initialize_app(cred)
    print("✅ Firebase Admin SDK initialized")

# Test Firestore connection
print("\n3. Testing Firestore connection...")
print("   Creating Firestore client...")

try:
    # Create client with explicit project
    db = firestore.Client(project=project_id)
    print("✅ Firestore client created")
    
    # Test with a simple read
    print("\n4. Testing simple read operation...")
    test_collection = db.collection('_connection_test')
    test_doc = test_collection.document('test').get()
    print("✅ Connection successful! (document exists:" + str(test_doc.exists) + ")")
    
except Exception as e:
    print(f"❌ Connection failed: {e}")
    print("\nTroubleshooting:")
    print("1. Check if you're connected to the internet")
    print("2. Verify the service account has Firestore access")
    print("3. Check if Firestore is enabled in Firebase Console")
    print("4. Try running: gcloud auth application-default login")
    sys.exit(1)

# Now try to create the test game
print("\n5. Creating test game...")

def create_minimal_test_game():
    """Create a minimal test game to verify writes work"""
    try:
        # Start with minimal data
        minimal_game = {
            "id": "test-game-id",
            "white_player_id": "test-white",
            "black_player_id": "test-black",
            "status": "active",
            "current_turn": 1,
            "created_at": firestore.SERVER_TIMESTAMP
        }
        
        print("   Writing minimal game data...")
        doc_ref = db.collection("games").document("test-game-id")
        doc_ref.set(minimal_game)
        print("✅ Minimal game created!")
        
        # Now update with full data
        print("\n6. Updating with full game data...")
        
        # Create pieces list
        pieces = []
        
        # White pieces
        white_setup = [
            ("white-king", "king", 9, 3),
            ("white-infantry-1", "infantry", 9, 0),
            ("white-infantry-2", "infantry", 9, 6),
            ("white-archer-1", "archer", 9, 1),
            ("white-archer-2", "archer", 9, 5),
            ("white-cavalry-light", "cavalry_light", 9, 4),
            ("white-cavalry-heavy", "cavalry_heavy", 9, 2),
            ("white-siege", "siege_engine", 8, 2),
            ("white-elephant", "war_elephant", 8, 0),
        ]
        
        for piece_id, piece_type, row, col in white_setup:
            piece = {
                "id": piece_id,
                "type": piece_type,
                "owner": "white",
                "position": {"row": row, "col": col},
                "facing": "north",
                "is_alive": True,
                "has_moved": False,
                "damage_taken": 0
            }
            if piece_type == "siege_engine":
                piece["siege_charge_turns"] = 0
            pieces.append(piece)
        
        # Black pieces
        black_setup = [
            ("black-king", "king", 0, 3),
            ("black-infantry-1", "infantry", 0, 0),
            ("black-infantry-2", "infantry", 0, 6),
            ("black-archer-1", "archer", 0, 1),
            ("black-archer-2", "archer", 0, 5),
            ("black-cavalry-light", "cavalry_light", 0, 4),
            ("black-cavalry-heavy", "cavalry_heavy", 0, 2),
            ("black-siege", "siege_engine", 1, 2),
            ("black-elephant", "war_elephant", 1, 0),
        ]
        
        for piece_id, piece_type, row, col in black_setup:
            piece = {
                "id": piece_id,
                "type": piece_type,
                "owner": "black",
                "position": {"row": row, "col": col},
                "facing": "south",
                "is_alive": True,
                "has_moved": False,
                "damage_taken": 0
            }
            if piece_type == "siege_engine":
                piece["siege_charge_turns"] = 0
            pieces.append(piece)
        
        # Update with full data
        full_update = {
            "board_state": {
                "pieces": pieces,
                "terrain": []
            },
            "current_phase": "planning",
            "turn_time_seconds": 30,
            "move_history": [],
            "started_at": firestore.SERVER_TIMESTAMP
        }
        
        doc_ref.update(full_update)
        print("✅ Full game data updated!")
        
        # Verify
        print("\n7. Verifying game creation...")
        saved_game = doc_ref.get()
        if saved_game.exists:
            data = saved_game.to_dict()
            print(f"✅ Game verified! Has {len(data.get('board_state', {}).get('pieces', []))} pieces")
        else:
            print("❌ Game not found after creation!")
            
    except Exception as e:
        print(f"❌ Error creating game: {e}")
        raise

try:
    create_minimal_test_game()
    
    print("\n" + "=" * 60)
    print("SUCCESS! Firestore is properly configured and test game created.")
    print("\nNext steps:")
    print("1. Check Firebase Console to see the data")
    print("2. Restart your backend: ./run_backend.sh")
    print("3. Access the game at: http://localhost:5173/game/test-game-id")
    print("=" * 60)
    
except Exception as e:
    print(f"\n❌ Failed to complete initialization: {e}")
    print("\nPossible issues:")
    print("1. Firestore might not be enabled in your project")
    print("2. Service account might not have proper permissions")
    print("3. Network connectivity issues")
    print("4. Firestore quotas exceeded")