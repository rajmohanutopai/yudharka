#!/usr/bin/env python3
"""
Validate complete backend setup including Firebase, Redis, and environment
"""

import os
import sys
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_environment():
    """Check environment configuration"""
    print("\n🔍 Checking environment configuration...")
    
    issues = []
    
    # Check Firebase configuration
    firebase_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        
    if not firebase_path:
        issues.append("❌ Firebase service account path not configured (GOOGLE_APPLICATION_CREDENTIALS)")
    elif not os.path.exists(firebase_path):
        issues.append(f"❌ Firebase service account file not found: {firebase_path}")
    else:
        print(f"✅ Firebase service account configured: {firebase_path}")
        
    # Check Redis URL
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    print(f"✅ Redis URL configured: {redis_url}")
    
    # Check API port
    api_port = os.getenv("API_PORT", "8015")
    print(f"✅ API Port configured: {api_port}")
    
    return issues

async def check_redis():
    """Check Redis connectivity"""
    print("\n🔍 Checking Redis connection...")
    
    try:
        from app.core.services.redis_service import RedisService
        
        await RedisService.initialize()
        health = await RedisService.health_check()
        
        if health:
            print("✅ Redis connection successful")
            return []
        else:
            return ["❌ Redis health check failed"]
            
    except Exception as e:
        return [f"❌ Redis connection error: {str(e)}"]
    finally:
        try:
            await RedisService.close()
        except:
            pass

def check_firebase():
    """Check Firebase setup"""
    print("\n🔍 Checking Firebase setup...")
    
    try:
        from app.core import firebase_init
        import firebase_admin
        from firebase_admin import firestore
        
        # Check if initialized
        try:
            app = firebase_admin.get_app()
            print("✅ Firebase initialized successfully")
            
            # Test Firestore connection with timeout
            print("🔍 Testing Firestore connection...")
            db = firestore.client()
            
            # Simple read test
            test_ref = db.collection('_validation').document('test')
            doc = test_ref.get()
            print("✅ Firestore connection successful")
            
            return []
            
        except Exception as e:
            return [f"❌ Firebase/Firestore error: {str(e)}"]
            
    except Exception as e:
        return [f"❌ Firebase initialization error: {str(e)}"]

def check_dependencies():
    """Check Python dependencies"""
    print("\n🔍 Checking Python dependencies...")
    
    issues = []
    required_packages = [
        "fastapi",
        "uvicorn",
        "redis",
        "firebase-admin",
        "google-cloud-firestore",
        "websockets",
        "pydantic"
    ]
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"✅ {package} installed")
        except ImportError:
            issues.append(f"❌ Missing package: {package}")
            
    return issues

async def main():
    """Run all validation checks"""
    print("🚀 Yudharka Backend Setup Validation")
    print("=" * 50)
    
    all_issues = []
    
    # Check environment
    issues = check_environment()
    all_issues.extend(issues)
    
    # Check dependencies
    issues = check_dependencies()
    all_issues.extend(issues)
    
    # Check Firebase
    issues = check_firebase()
    all_issues.extend(issues)
    
    # Check Redis
    issues = await check_redis()
    all_issues.extend(issues)
    
    # Summary
    print("\n" + "=" * 50)
    if all_issues:
        print("❌ Setup validation FAILED with the following issues:\n")
        for issue in all_issues:
            print(f"  {issue}")
        print("\n📚 Please refer to FIREBASE_SETUP.md for setup instructions")
        return False
    else:
        print("✅ All checks passed! Your backend is ready to run.")
        print("\n🎮 Start the backend with: ./run_backend.sh")
        return True

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)