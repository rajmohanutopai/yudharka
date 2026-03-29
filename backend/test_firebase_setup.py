#!/usr/bin/env python3
"""
Test script to verify Firebase setup
Run this after setting up your service account key
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_firebase_setup():
    """Test Firebase initialization and basic operations"""
    
    # Check service account file
    service_account_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    print("🔍 Checking Firebase setup...")
    print(f"GOOGLE_APPLICATION_CREDENTIALS: {service_account_path or 'Not set'}")
    
    if not service_account_path:
        print("❌ No service account path configured!")
        print("Please set GOOGLE_APPLICATION_CREDENTIALS environment variable")
        print("Example: export GOOGLE_APPLICATION_CREDENTIALS='/path/to/serviceAccountKey.json'")
        return False
    
    if not os.path.exists(service_account_path):
        print(f"❌ Service account key not found at: {service_account_path}")
        print("Please download it from Firebase Console and update the environment variable")
        return False
    
    print("✅ Service account key found")
    
    try:
        # Try to initialize Firebase
        import firebase_admin
        from firebase_admin import credentials, auth, firestore
        
        # Initialize if not already done
        try:
            app = firebase_admin.get_app()
            print("✅ Firebase already initialized")
        except ValueError:
            cred = credentials.Certificate(service_account_path)
            app = firebase_admin.initialize_app(cred)
            print("✅ Firebase initialized successfully")
        
        # Test Firestore connection
        print("\n🔍 Testing Firestore connection...")
        db = firestore.client()
        
        # Try to read a document (won't fail even if it doesn't exist)
        test_ref = db.collection('_test').document('connection')
        doc = test_ref.get()
        print("✅ Firestore connection successful")
        
        # Test creating a test document
        test_ref.set({
            'test': True,
            'timestamp': firestore.SERVER_TIMESTAMP
        })
        print("✅ Firestore write successful")
        
        # Clean up test document
        test_ref.delete()
        print("✅ Firestore delete successful")
        
        print("\n🎉 Firebase setup is working correctly!")
        return True
        
    except Exception as e:
        print(f"\n❌ Firebase setup failed: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Ensure serviceAccountKey.json is valid")
        print("2. Check your Firebase project ID")
        print("3. Verify Firestore is enabled in Firebase Console")
        return False

if __name__ == "__main__":
    success = test_firebase_setup()
    sys.exit(0 if success else 1)