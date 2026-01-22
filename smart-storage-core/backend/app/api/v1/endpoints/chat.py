from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import BackgroundTasks
from app.db.session import get_db
from app.db.models import Project
from app.core.security import get_current_user_id
from app.services.rag.engine import rag_engine

router = APIRouter()

class ChatRequest(BaseModel):
    query: str

@router.post("/{project_id}/message")
async def chat_message(
    project_id: str,
    payload: ChatRequest,
    background_tasks: BackgroundTasks, 
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Stream a chat response using RAG.
    """
    # 1. Verify Access (RLS Check)
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Note: RLS ensures user is owner or admin. 
    # If using shared projects later, check permissions here.

    # 2. Generator Wrapper
    async def response_generator():
        async for chunk in rag_engine.chat_stream(project_id, user_id, payload.query):
            yield chunk

    return StreamingResponse(
        response_generator(), 
        media_type="text/event-stream"
    )