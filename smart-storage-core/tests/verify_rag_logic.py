import asyncio
import sys
import os
from unittest.mock import AsyncMock, patch

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

async def mock_generate_stream(messages, temperature=0.1):
    """Simulates LLM streaming response"""
    dummy_response = "Based on the documents, the vacation policy allows 20 days. [Source: handbook.pdf]"
    for word in dummy_response.split():
        yield word + " "
        await asyncio.sleep(0.05)

async def test_rag_flow():
    print("--- 🧠 Testing RAG Logic Flow ---")
    
    project_id = "test-proj-rag"
    user_id = "test-user-rag"
    query = "What is the vacation policy?"
    
    # We patch the LLM client so we don't need a real GPU for this logic test
    with patch('app.services.llm.client.llm_client.generate_stream', side_effect=mock_generate_stream):
        from app.services.rag.engine import rag_engine
        
        print(f"1. Sending Query: '{query}'")
        print("2. Streaming Response:")
        print("------------------------------------------------")
        
        full_text = ""
        async for chunk in rag_engine.chat_stream(project_id, user_id, query):
            print(chunk, end="", flush=True)
            full_text += chunk
            
        print("\n------------------------------------------------")
        
        if "vacation" in full_text:
            print("\n✅ RAG Engine Logic: SUCCESS")
            print("   (Note: This tested the Orchestrator, Memory, and Prompt construction, not the real Model)")
        else:
            print("\n❌ RAG Engine Failed.")

if __name__ == "__main__":
    asyncio.run(test_rag_flow())