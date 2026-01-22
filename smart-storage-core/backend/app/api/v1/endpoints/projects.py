from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.session import get_db
from app.db.models import Project, User
from app.schemas.project import ProjectCreate, ProjectResponse
from app.core.security import get_current_user_id

router = APIRouter()

@router.post("/", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    # Create DB Entry
    new_project = Project(
        name=project.name,
        description=project.description,
        is_private=project.is_private,
        owner_id=user_id # Set from Auth Token
    )
    db.add(new_project)
    await db.commit()
    await db.refresh(new_project)
    return new_project

@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    # RLS Policy handles filtering automatically in Postgres!
    # We just select all, and the DB returns only what is allowed.
    result = await db.execute(select(Project))
    projects = result.scalars().all()
    return projects