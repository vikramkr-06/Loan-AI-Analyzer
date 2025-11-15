"""
Test database operations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
import json


def test_json_operations():
    """Test JSON read/write operations"""
    print("="*70)
    print("🧪 Testing JSON Database Operations")
    print("="*70)
    
    test_db = 'data/test_db.json'
    
    # Test 1: Write empty database
    print("\n1️⃣ Creating empty database...")
    try:
        os.makedirs('data', exist_ok=True)
        with open(test_db, 'w') as f:
            json.dump([], f)
        print("✅ Empty database created")
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 2: Read empty database
    print("\n2️⃣ Reading empty database...")
    try:
        with open(test_db, 'r') as f:
            content = f.read().strip()
        
        if not content:
            print("⚠️  File is empty")
            data = []
        else:
            data = json.loads(content)
        
        print(f"✅ Read successful: {data}")
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 3: Write data
    print("\n3️⃣ Writing test data...")
    try:
        test_data = [
            {
                'application_id': 'TEST001',
                'timestamp': datetime.now().isoformat(),
                'applicant_name': 'Test User',
                'eligibility': 'Eligible'
            }
        ]
        
        with open(test_db, 'w') as f:
            json.dump(test_data, f, indent=2)
        
        print("✅ Write successful")
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 4: Read data back
    print("\n4️⃣ Reading data back...")
    try:
        with open(test_db, 'r') as f:
            data = json.load(f)
        
        print(f"✅ Read successful")
        print(f"   Records: {len(data)}")
        print(f"   Data: {json.dumps(data, indent=2)}")
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 5: Append data
    print("\n5️⃣ Appending more data...")
    try:
        with open(test_db, 'r') as f:
            data = json.load(f)
        
        data.append({
            'application_id': 'TEST002',
            'timestamp': datetime.now().isoformat(),
            'applicant_name': 'Another User',
            'eligibility': 'Not Eligible'
        })
        
        with open(test_db, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ Append successful")
        print(f"   Total records: {len(data)}")
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Cleanup
    print("\n🧹 Cleaning up...")
    if os.path.exists(test_db):
        os.remove(test_db)
        print("✅ Test database removed")
    
    print("\n" + "="*70)
    print("✅ All tests completed")
    print("="*70)


if __name__ == "__main__":
    test_json_operations()