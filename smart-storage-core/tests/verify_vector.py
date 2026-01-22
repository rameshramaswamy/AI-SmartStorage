import sys
import os
import shutil
# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from app.services.vector.store import vector_store_manager

def test_vector_pipeline():
    print("--- 🧠 Testing Vector Pipeline (FAISS + LangChain) ---")
    
    project_id = "test-project-123"
    
    # Clean up previous test runs
    if os.path.exists(f"/tmp/vectors/project_{project_id}.faiss"):
        os.remove(f"/tmp/vectors/project_{project_id}.faiss")
        os.remove(f"/tmp/vectors/project_{project_id}.pkl")
    
    # 1. Simulating Data
    print("\n1. Adding Documents to Index...")
    doc1 = "The employee handbook states that vacation days are 20 per year."
    doc2 = "The server requires an NVIDIA GPU to run the AI inference engine."
    
    # Note: This will try to talk to MinIO. 
    # If MinIO is not running locally, the save_index will fail.
    # Ensure 'verify_persistence.py' passes first.
    try:
        vector_store_manager.add_document(project_id, doc1, {"source": "handbook.pdf"})
        vector_store_manager.add_document(project_id, doc2, {"source": "architecture.pdf"})
        print("✅ Documents Chunked, Embedded, and Saved.")
    except Exception as e:
        print(f"❌ Failed to add documents (Check MinIO connection): {e}")
        return

    # 2. Testing Retrieval
    print("\n2. Performing Semantic Search...")
    print("   Query: 'How many holidays do we get?'")
    
    vector_store = vector_store_manager.load_index(project_id)
    
    # k=1 means get top 1 result
    results = vector_store.similarity_search_with_score("How many holidays do we get?", k=1)
    
    if results:
        doc, score = results[0]
        print(f"   Found: '{doc.page_content}'")
        print(f"   Score: {score} (Lower is better in L2 distance)")
        print(f"   Source: {doc.metadata['source']}")
        
        if "vacation days" in doc.page_content:
             print("🎉 SUCCESS: Semantic match confirmed!")
        else:
             print("⚠️ FAILURE: Retrieved unrelated document.")
    else:
        print("❌ No results found.")

if __name__ == "__main__":
    test_vector_pipeline()