import uuid
import time
import requests

API_URL = "http://localhost:8000/api/v1"
# Use a valid user/project from previous tests
# Or just mock the API call if you know the file_id

def test_processing_flow():
    print("--- ⚙️ Testing ETL Pipeline Trigger ---")
    
    # Prerequisite: You need a file_id that exists in DB (even if file not in MinIO yet for this mock)
    # We will assume you manually created a file entry or use the 'verify_api_upload.py' to create one.
    file_id = input("Enter a valid File UUID from the DB: ").strip()
    user_token = input("Enter User UUID (Auth Token): ").strip()
    
    headers = {"Authorization": f"Bearer {user_token}"}
    
    print(f"1. Triggering processing for {file_id}...")
    res = requests.post(f"{API_URL}/files/{file_id}/process", headers=headers)
    
    if res.status_code == 202:
        print("✅ Task Queued successfully.")
    else:
        print(f"❌ Failed to queue: {res.text}")
        return

    print("2. Waiting for worker (Mock processing)...")
    for i in range(5):
        time.sleep(1)
        print(".", end="", flush=True)
    print("\n")
    
    # Check status
    # Note: You'd need a GET /files/{id} endpoint to verify this programmatically
    print("⚠️ Check your Celery Worker logs or DB to see if status changed to 'finished'.")

if __name__ == "__main__":
    test_processing_flow()