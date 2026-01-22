import asyncio
import sys
import os
from unittest.mock import AsyncMock, patch

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

async def mock_llm_summarize(messages, temperature=0.0):
    """Mock LLM returning a summary"""
    return "SUMMARY: User asked about X. AI answered Y."

async def test_summary_pipeline():
    print("--- 🧠 Testing Memory Summarization ---")
    
    project_id = "test-proj-sum"
    user_id = "test-user-sum"
    
    # Mock the LLM Client used by Summarizer
    with patch('app.services.llm.client.llm_client.generate', side_effect=mock_llm_summarize):
        from app.services.rag.memory import memory_service
        
        # 1. Clear previous test data
        await memory_service.client.delete(memory_service._history_key(project_id, user_id))
        await memory_service.client.delete(memory_service._summary_key(project_id, user_id))
        
        # 2. Add many messages (Exceeding max_raw_messages=10)
        print("1. Injecting 15 chat turns...")
        for i in range(15):
            await memory_service.add_message(project_id, user_id, "user", f"Question {i}")
            await memory_service.add_message(project_id, user_id, "assistant", f"Answer {i}")
            
        len_before = await memory_service.client.llen(memory_service._history_key(project_id, user_id))
        print(f"   Raw Messages Count: {len_before}")
        
        # 3. Trigger Pruning
        print("2. Triggering Prune & Summarize...")
        await memory_service.prune_and_summarize(project_id, user_id)
        
        # 4. Verify Results
        len_after = await memory_service.client.llen(memory_service._history_key(project_id, user_id))
        summary = await memory_service.client.get(memory_service._summary_key(project_id, user_id))
        
        print(f"   Raw Messages Left: {len_after}")
        print(f"   Summary Content: '{summary}'")
        
        if len_after < len_before and summary:
            print("🎉 SUCCESS: History pruned and summary created!")
        else:
            print("❌ FAILURE: Pruning logic failed.")

if __name__ == "__main__":
    asyncio.run(test_summary_pipeline())