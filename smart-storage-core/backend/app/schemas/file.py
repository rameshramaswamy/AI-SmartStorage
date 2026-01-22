from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional, Dict, Any

class FileCreate(BaseModel):
    filename: str
    mime_type: str
    file_size: str
    project_id: UUID # Used to determine which vault to put it in

class PresignedUrlResponse(BaseModel):
    upload_url: str
    file_id: UUID
    s3_key: str

class FileResponse(BaseModel):
    id: UUID
    filename: str
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True