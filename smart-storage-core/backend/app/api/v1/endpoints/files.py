from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from fastapi_limiter.depends import RateLimiter
from app.db.session import get_db
from app.db.models import File, Vault, Project, FileStatus
from app.schemas.file import FileCreate, PresignedUrlResponse
from app.services.storage import storage_service
from app.core.security import get_current_user_id
from app.worker.tasks import process_file_upload
from app.core.security import role_based_rate_limit
from fastapi_limiter.depends import RateLimiter


router = APIRouter()

@router.post("/upload-url", 
    response_model=PresignedUrlResponse,
    dependencies=[Depends(RateLimiter(callback=role_based_rate_limit))] 
)
async def request_upload_url(
    file_in: FileCreate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    # 1. Verify Project Access (RLS Check)
    # If RLS blocks access, this query returns None
    result = await db.execute(select(Project).where(Project.id == file_in.project_id))
    project = result.scalars().first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")

    # 2. Find or Create Default Vault for Project
    # (Simplified: Phase 1 assumes 1 vault per project)
    result = await db.execute(select(Vault).where(Vault.project_id == project.id))
    vault = result.scalars().first()
    if not vault:
        vault = Vault(project_id=project.id, type="standard")
        db.add(vault)
        await db.flush() # Get ID without commit

    # 3. Generate Metadata
    file_id = uuid.uuid4()
    # Path: project_id/file_id.pdf
    s3_key = f"{project.id}/{file_id}/{file_in.filename}"
    
    # 4. Create DB Entry (Status: QUEUED)
    new_file = File(
        id=file_id,
        vault_id=vault.id,
        uploader_id=user_id,
        filename=file_in.filename,
        s3_key=s3_key,
        mime_type=file_in.mime_type,
        file_size=file_in.file_size,
        status=FileStatus.QUEUED
    )
    db.add(new_file)
    await db.commit()

    # 5. Generate MinIO Presigned URL
    upload_url = storage_service.generate_presigned_url(s3_key, file_in.mime_type)

    return PresignedUrlResponse(
        upload_url=upload_url,
        file_id=file_id,
        s3_key=s3_key
    )

@router.post("/{file_id}/process", status_code=202)
async def start_file_processing(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    # 1. Verify Ownership
    result = await db.execute(select(File).where(File.id == file_id, File.uploader_id == user_id))
    file_record = result.scalars().first()
    
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")

    # 2. Trigger Celery Task
    # We use .delay() to send it to Redis asynchronously
    process_file_upload.delay(str(file_id))
    
    return {"message": "File queued for processing"}

@router.get("/", response_model=List[FileResponse])
async def list_files(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
     # Join Vault to filter by Project
    result = await db.execute(
        select(File).join(Vault).where(Vault.project_id == project_id)
    )
    return result.scalars().all()