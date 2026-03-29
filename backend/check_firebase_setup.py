#!/usr/bin/env python3
"""Check Firebase backend setup"""
import os
import sys
import json

print("Firebase Backend Setup Check")
print("=" * 50)

# Check environment variable
cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
print(f"\n1. GOOGLE_APPLICATION_CREDENTIALS: {cred_path}")

if not cred_path:
    print("   ❌ Not set! Please set this environment variable.")
    print("   Run: export GOOGLE_APPLICATION_CREDENTIALS='/path/to/serviceAccountKey.json'")
    sys.exit(1)

# Check if file exists
if not os.path.exists(cred_path):
    print(f"   ❌ File not found at: {cred_path}")
    print("   Please download service account key from Firebase Console")
    sys.exit(1)

print("   ✅ Environment variable set and file exists")

# Check file contents
try:
    with open(cred_path, 'r') as f:
        data = json.load(f)
        if 'project_id' in data:
            print(f"   ✅ Valid service account key for project: {data['project_id']}")
            if data['project_id'] != 'yudharka-97535':
                print(f"   ⚠️  Warning: Project ID is {data['project_id']}, expected yudharka-97535")
        else:
            print("   ❌ Invalid service account key format")
except Exception as e:
    print(f"   ❌ Error reading service account key: {e}")
    sys.exit(1)

# Check emulator setting
emulator_host = os.getenv("FIRESTORE_EMULATOR_HOST")
if emulator_host:
    print(f"\n2. FIRESTORE_EMULATOR_HOST: {emulator_host}")
    print("   ⚠️  Emulator mode is enabled. Backend will use emulator instead of real Firestore.")
    print("   To use real Firestore, unset this variable or comment it out in .env")
else:
    print("\n2. FIRESTORE_EMULATOR_HOST: Not set")
    print("   ✅ Backend will use real Firestore")

print("\n" + "=" * 50)
print("Next steps:")
print("1. If you haven't downloaded the service account key, get it from:")
print("   https://console.firebase.google.com/project/yudharka-97535/settings/serviceaccounts/adminsdk")
print("2. Save it and set GOOGLE_APPLICATION_CREDENTIALS to its path")
print("3. Restart the backend with: ./run_backend.sh")