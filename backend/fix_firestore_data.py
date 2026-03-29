#!/usr/bin/env python3
"""
Fix the piece type names in Firestore to match the backend enums
"""

import os
import sys
from google.cloud import firestore
import firebase_admin
from firebase_admin import credentials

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

def fix_piece_types():
    """Fix the piece type names in the test game"""
    print("Fixing piece types in test game...")
    
    # Get the test game
    doc_ref = db.collection("games").document("test-game-id")
    doc = doc_ref.get()
    
    if not doc.exists:
        print("❌ Test game not found!")
        return
    
    game_data = doc.to_dict()
    pieces = game_data.get('board_state', {}).get('pieces', [])
    
    print(f"Found {len(pieces)} pieces")
    
    # Fix piece types
    fixed_count = 0
    for piece in pieces:
        if piece['type'] == 'cavalry_light':
            piece['type'] = 'light_cavalry'
            fixed_count += 1
            print(f"  Fixed: {piece['id']} from cavalry_light to light_cavalry")
        elif piece['type'] == 'cavalry_heavy':
            piece['type'] = 'heavy_cavalry'
            fixed_count += 1
            print(f"  Fixed: {piece['id']} from cavalry_heavy to heavy_cavalry")
    
    if fixed_count > 0:
        # Update the document
        doc_ref.update({
            'board_state.pieces': pieces
        })
        print(f"\n✅ Fixed {fixed_count} piece types!")
    else:
        print("\n✅ No fixes needed - all piece types are correct")
    
    # Verify the fix
    print("\nVerifying fix...")
    doc = doc_ref.get()
    game_data = doc.to_dict()
    pieces = game_data.get('board_state', {}).get('pieces', [])
    
    piece_types = set(piece['type'] for piece in pieces)
    print(f"Unique piece types in game: {sorted(piece_types)}")
    
    # Check for any remaining invalid types
    invalid_types = []
    valid_types = {'king', 'infantry', 'light_cavalry', 'heavy_cavalry', 'archer', 'siege_engine', 'war_elephant'}
    
    for piece in pieces:
        if piece['type'] not in valid_types:
            invalid_types.append(f"{piece['id']}: {piece['type']}")
    
    if invalid_types:
        print(f"\n❌ Still have invalid piece types:")
        for invalid in invalid_types:
            print(f"  - {invalid}")
    else:
        print("\n✅ All piece types are valid!")

if __name__ == "__main__":
    fix_piece_types()
    print("\nYou can now restart the backend and the game should load correctly!")