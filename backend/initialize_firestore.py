#!/usr/bin/env python3
"""
Initialize Firestore with test data and basic structure
Run this script to set up the initial database structure
"""

import os
import sys
import asyncio
from datetime import datetime, timezone
from google.cloud import firestore
import firebase_admin
from firebase_admin import credentials

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.models.game import GameModel, BoardStateModel
from app.core.game_engine import GameStatus, PlayerColor, PieceType, Direction

# Initialize Firebase Admin if not already initialized
try:
    firebase_admin.get_app()
    print("Firebase already initialized")
except ValueError:
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if cred_path and os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
        print(f"Firebase initialized with service account: {cred_path}")
    else:
        print("ERROR: GOOGLE_APPLICATION_CREDENTIALS not set or file not found")
        sys.exit(1)

# Initialize Firestore client
db = firestore.Client()

def create_test_game():
    """Create the test game structure"""
    print("\nCreating test game...")
    
    # Define the initial board setup
    pieces = [
        # White pieces (bottom)
        {
            "id": "white-king",
            "type": "king",
            "owner": "white",
            "position": {"row": 9, "col": 3},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-infantry-1",
            "type": "infantry",
            "owner": "white",
            "position": {"row": 9, "col": 0},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-infantry-2",
            "type": "infantry",
            "owner": "white",
            "position": {"row": 9, "col": 6},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-archer-1",
            "type": "archer",
            "owner": "white",
            "position": {"row": 9, "col": 1},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-archer-2",
            "type": "archer",
            "owner": "white",
            "position": {"row": 9, "col": 5},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-cavalry-light",
            "type": "cavalry_light",
            "owner": "white",
            "position": {"row": 9, "col": 4},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-cavalry-heavy",
            "type": "cavalry_heavy",
            "owner": "white",
            "position": {"row": 9, "col": 2},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "white-siege-engine",
            "type": "siege_engine",
            "owner": "white",
            "position": {"row": 8, "col": 2},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "siege_charge_turns": 0,
            "damage_taken": 0
        },
        {
            "id": "white-war-elephant",
            "type": "war_elephant",
            "owner": "white",
            "position": {"row": 8, "col": 0},
            "facing": "north",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        
        # Black pieces (top)
        {
            "id": "black-king",
            "type": "king",
            "owner": "black",
            "position": {"row": 0, "col": 3},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-infantry-1",
            "type": "infantry",
            "owner": "black",
            "position": {"row": 0, "col": 0},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-infantry-2",
            "type": "infantry",
            "owner": "black",
            "position": {"row": 0, "col": 6},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-archer-1",
            "type": "archer",
            "owner": "black",
            "position": {"row": 0, "col": 1},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-archer-2",
            "type": "archer",
            "owner": "black",
            "position": {"row": 0, "col": 5},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-cavalry-light",
            "type": "cavalry_light",
            "owner": "black",
            "position": {"row": 0, "col": 4},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-cavalry-heavy",
            "type": "cavalry_heavy",
            "owner": "black",
            "position": {"row": 0, "col": 2},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        },
        {
            "id": "black-siege-engine",
            "type": "siege_engine",
            "owner": "black",
            "position": {"row": 1, "col": 2},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "siege_charge_turns": 0,
            "damage_taken": 0
        },
        {
            "id": "black-war-elephant",
            "type": "war_elephant",
            "owner": "black",
            "position": {"row": 1, "col": 0},
            "facing": "south",
            "is_alive": True,
            "has_moved": False,
            "damage_taken": 0
        }
    ]
    
    # Create the test game document
    test_game = {
        "id": "test-game-id",
        "white_player_id": "test-player-white",
        "black_player_id": "test-player-black",
        "status": "active",
        "current_turn": 1,
        "current_phase": "planning",
        "turn_time_seconds": 30,
        "board_state": {
            "pieces": pieces,
            "terrain": []  # No terrain for initial setup
        },
        "move_history": [],
        "winner": None,
        "victory_reason": None,
        "created_at": datetime.now(timezone.utc),
        "started_at": datetime.now(timezone.utc),
        "completed_at": None,
        "last_move_at": None
    }
    
    # Save to Firestore
    doc_ref = db.collection("games").document("test-game-id")
    doc_ref.set(test_game)
    print("✅ Test game created successfully!")
    
    return test_game

def create_test_users():
    """Create test user profiles"""
    print("\nCreating test users...")
    
    test_users = [
        {
            "uid": "test-player-white",
            "email": "white@test.com",
            "displayName": "White Player",
            "gamesPlayed": 0,
            "gamesWon": 0,
            "gamesLost": 0,
            "gamesDraw": 0,
            "rating": 1200,
            "highestRating": 1200,
            "createdAt": datetime.now(timezone.utc),
            "lastActiveAt": datetime.now(timezone.utc),
            "preferences": {
                "soundEnabled": True,
                "theme": "light",
                "notifications": True
            }
        },
        {
            "uid": "test-player-black",
            "email": "black@test.com",
            "displayName": "Black Player",
            "gamesPlayed": 0,
            "gamesWon": 0,
            "gamesLost": 0,
            "gamesDraw": 0,
            "rating": 1200,
            "highestRating": 1200,
            "createdAt": datetime.now(timezone.utc),
            "lastActiveAt": datetime.now(timezone.utc),
            "preferences": {
                "soundEnabled": True,
                "theme": "dark",
                "notifications": True
            }
        }
    ]
    
    for user in test_users:
        doc_ref = db.collection("users").document(user["uid"])
        doc_ref.set(user)
        print(f"✅ Created user: {user['displayName']}")

def verify_setup():
    """Verify the database setup"""
    print("\nVerifying setup...")
    
    # Check test game
    game_ref = db.collection("games").document("test-game-id")
    game_doc = game_ref.get()
    
    if game_doc.exists:
        print("✅ Test game exists in Firestore")
        game_data = game_doc.to_dict()
        print(f"  - Status: {game_data.get('status')}")
        print(f"  - Current turn: {game_data.get('current_turn')}")
        print(f"  - Number of pieces: {len(game_data.get('board_state', {}).get('pieces', []))}")
    else:
        print("❌ Test game not found in Firestore")
    
    # Check test users
    for uid in ["test-player-white", "test-player-black"]:
        user_ref = db.collection("users").document(uid)
        user_doc = user_ref.get()
        if user_doc.exists:
            print(f"✅ User {uid} exists")
        else:
            print(f"❌ User {uid} not found")

def main():
    print("Firestore Initialization Script")
    print("==============================")
    print(f"Project: {os.getenv('FIREBASE_PROJECT_ID', 'yudharka-97535')}")
    print(f"Service Account: {os.getenv('GOOGLE_APPLICATION_CREDENTIALS')}")
    
    try:
        # Create test game
        create_test_game()
        
        # Create test users
        create_test_users()
        
        # Verify setup
        verify_setup()
        
        print("\n✅ Firestore initialization complete!")
        print("\nYou can now:")
        print("1. Restart your backend: ./run_backend.sh")
        print("2. Access the game at: http://localhost:5173/game/test-game-id")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()