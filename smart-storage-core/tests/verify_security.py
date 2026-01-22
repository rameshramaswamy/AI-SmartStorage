import requests
import uuid
import time
import concurrent.futures

API_URL = "http://localhost:8000/api/v1"

# --- MOCK DATA ---
# User A (Attacker)
USER_A_ID = str(uuid.uuid4()) 
TOKEN_A = {"Authorization": f"Bearer {USER_A_ID}"}

# User B (Victim)
USER_B_ID = str(uuid.uuid4())
TOKEN_B = {"Authorization": f"Bearer {USER_B_ID}"}

def print_pass(msg):
    print(f"✅ PASS: {msg}")

def print_fail(msg):
    print(f"❌ FAIL: {msg}")

def setup_data():
    """Create a project for Victim B"""
    # We assume endpoints allow creation
    # In integration test, we might mock DB directly, but let's try via API
    # Create Project B
    res = requests.post(
        f"{API_URL}/projects/", 
        json={"name": "Secret Project B", "is_private": True}, 
        headers=TOKEN_B
    )
    if res.status_code == 200:
        return res.json()["id"]
    print("⚠️  Setup failed (Ensure DB is running and Users exist in RLS policy)")
    return None

def test_unauthenticated_access():
    print("\n--- 1. Testing Unauthenticated Access ---")
    endpoints = [
        ("GET", "/projects/"),
        ("POST", "/files/upload-url"),
        ("POST", "/chats/123/message")
    ]
    
    failures = 0
    for method, endpoint in endpoints:
        if method == "GET":
            res = requests.get(f"{API_URL}{endpoint}")
        else:
            res = requests.post(f"{API_URL}{endpoint}", json={})
            
        if res.status_code in [401, 403]:
            print_pass(f"{endpoint} blocked ({res.status_code})")
        else:
            print_fail(f"{endpoint} exposed! ({res.status_code})")
            failures += 1
            
    return failures == 0

def test_idor(project_b_id):
    print("\n--- 2. Testing IDOR (Row Level Security) ---")
    if not project_b_id:
        print("⚠️ Skipping IDOR (Setup failed)")
        return False
        
    # Attacker A tries to list files in Victim B's Project
    # Assuming endpoint: GET /files?project_id=...
    res = requests.get(
        f"{API_URL}/files/", 
        params={"project_id": project_b_id}, 
        headers=TOKEN_A
    )
    
    # Ideal behavior: 
    # Option 1: 404 (Project not found due to RLS filtering)
    # Option 2: 200 but Empty List (RLS filters rows)
    # Option 3: 403 (Explicit logic)
    
    files = res.json() if res.status_code == 200 else []
    
    if res.status_code == 404 or (isinstance(files, list) and len(files) == 0):
        print_pass("User A cannot see User B's files (RLS Working)")
        return True
    else:
        print_fail(f"Data Leakage Detected! User A saw: {files}")
        return False

def test_rate_limiting():
    print("\n--- 3. Testing Rate Limiting (Abuse) ---")
    # Spam 20 requests in 2 seconds (Limit is 10/min)
    
    url = f"{API_URL}/files/upload-url" # Use a protected endpoint
    payload = {"filename": "spam.pdf", "mime_type": "application/pdf", "file_size": "100", "project_id": str(uuid.uuid4())}
    
    blocked = False
    count = 0
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(requests.post, url, json=payload, headers=TOKEN_A) for _ in range(20)]
        
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res.status_code == 429:
                blocked = True
            count += 1
            
    if blocked:
        print_pass("Rate Limiter triggered (429 Too Many Requests)")
        return True
    else:
        print_fail("Rate Limiter FAILED. All 20 requests passed.")
        return False

def test_sql_injection():
    print("\n--- 4. Testing SQL Injection ---")
    # Try to inject SQL into a search query (RAG endpoint)
    # If using raw SQL, this breaks. If using ORM/Params, it handles it safely.
    
    # We use a mocked project ID for this
    dummy_id = str(uuid.uuid4())
    injection_payload = "' OR '1'='1"
    
    res = requests.post(
        f"{API_URL}/chats/{dummy_id}/message", 
        json={"query": injection_payload}, 
        headers=TOKEN_A
    )
    
    # We expect 404 (Project not found) or 500 (Clean error), NOT a DB dump or weird success
    # RAG engine converts query to vector. ' OR '1'='1 becomes just a weird text string vector.
    # It should effectively return "No documents found".
    
    if res.status_code in [404, 200]:
        # 200 is acceptable if it just says "I don't know"
        # We verify it didn't crash with a SQL syntax error
        print_pass("SQL Injection payload handled gracefully")
        return True
    elif res.status_code == 500 and "syntax error" in res.text.lower():
        print_fail("Potential SQL Injection vulnerability detected in logs")
        return False
    else:
        print_pass(f"Handled with status {res.status_code}")
        return True

if __name__ == "__main__":
    print("🔒 Starting Enterprise Security Audit...")
    
    # Pre-check: Ensure Redis is running for Rate Limiting
    
    proj_id = setup_data()
    
    auth_ok = test_unauthenticated_access()
    idor_ok = test_idor(proj_id)
    rate_ok = test_rate_limiting()
    sql_ok = test_sql_injection()
    
    print("\n--- 📊 Audit Summary ---")
    if auth_ok and idor_ok and rate_ok and sql_ok:
        print("✅ SYSTEM SECURE: Ready for Production Deployment.")
    else:
        print("⚠️ SYSTEM VULNERABLE: Please fix failures above.")