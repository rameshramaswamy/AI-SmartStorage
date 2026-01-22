import requests
import uuid
import json

# Configuration
API_URL = "http://localhost:8000/api/v1"
USER_ID = str(uuid.uuid4()) # We mock the auth token as just the UUID
TOKEN_HEADER = {"Authorization": f"Bearer {USER_ID}"}

def run_test():
    print(f"--- 🚀 Testing API Flow for User: {USER_ID} ---")
    
    # 0. Setup: Create User in DB (Bypassing API for Phase 1 Simplicity)
    # In a real test, we'd use a registration endpoint or seed script.
    # Assuming the 'verify_rls.py' or similar has seeded users, 
    # OR we just rely on RLS logic handling non-existent users gracefully (it won't).
    # NOTE: You must run the DB Seed from Iteration 3 for this User ID first, 
    # or disable RLS strict foreign key checks. 
    # Let's assume we proceed with the API expecting the user might need creation.
    # For this script to work out-of-the-box, ensure the user exists in 'users' table.
    print("⚠️  Ensure this User ID exists in your DB 'users' table before running.")
    
    # 1. Create Project
    print("\n1. Creating Project...")
    proj_payload = {
        "name": "API Test Project",
        "description": "Testing MinIO Uploads",
        "is_private": True
    }
    res = requests.post(f"{API_URL}/projects/", json=proj_payload, headers=TOKEN_HEADER)
    
    if res.status_code != 200:
        print(f"❌ Failed to create project: {res.text}")
        return
    
    project_data = res.json()
    project_id = project_data["id"]
    print(f"✅ Project Created: {project_id}")

    # 2. List Projects (Verify RLS)
    print("\n2. Listing Projects...")
    res = requests.get(f"{API_URL}/projects/", headers=TOKEN_HEADER)
    projects = res.json()
    print(f"✅ Found {len(projects)} projects for user.")

    # 3. Request Upload URL
    print("\n3. Requesting Presigned URL...")
    file_payload = {
        "filename": "test_contract.pdf",
        "mime_type": "application/pdf",
        "file_size": "1024",
        "project_id": project_id
    }
    res = requests.post(f"{API_URL}/files/upload-url", json=file_payload, headers=TOKEN_HEADER)
    
    if res.status_code != 200:
        print(f"❌ Failed to get URL: {res.text}")
        return

    upload_data = res.json()
    upload_url = upload_data["upload_url"]
    file_id = upload_data["file_id"]
    print(f"✅ Generated URL: {upload_url[:50]}...")

    # 4. Perform Actual Upload to MinIO
    print("\n4. Uploading dummy data to MinIO...")
    dummy_pdf_content = b"%PDF-1.4 ... dummy content ..."
    
    # Direct PUT to MinIO (simulating Frontend)
    minio_res = requests.put(
        upload_url, 
        data=dummy_pdf_content, 
        headers={"Content-Type": "application/pdf"}
    )
    
    if minio_res.status_code == 200:
        print("✅ MinIO Upload Successful!")
    else:
        print(f"❌ MinIO Upload Failed: {minio_res.status_code} - {minio_res.text}")
        return

    print("\n🎉 SUCCESS: End-to-End API Flow Complete.")

if __name__ == "__main__":
    run_test()