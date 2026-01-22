import uuid
import enum
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, text,Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class UserRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    COMPANY_ADMIN = "company_admin"
    USER = "user"

class FileStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    FINISHED = "finished"
    FAILED = "failed"

class SubscriptionPlan(str, enum.Enum):
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, index=True, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    stripe_customer_id = Column(String, nullable=True, index=True)
    subscription_status = Column(String, default="inactive") # active, past_due, canceled
    subscription_plan = Column(Enum(SubscriptionPlan), default=SubscriptionPlan.FREE)
    subscription_end_date = Column(DateTime, nullable=True)
      
    # Relationships
    projects = relationship("Project", back_populates="owner")
    files = relationship("File", back_populates="uploader")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    is_private = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="projects")
    vaults = relationship("Vault", back_populates="project", cascade="all, delete")
    __table_args__ = (
        # Optimization: Index for RLS lookups
        Index('idx_project_owner', 'owner_id'),
        # Optimization: Index for filtering by name within a user's scope
        Index('idx_project_owner_name', 'owner_id', 'name'), 
    )

class Vault(Base):
    __tablename__ = "vaults"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    type = Column(String, default="standard") # 'standard', 'global'
    
    project = relationship("Project", back_populates="vaults")
    files = relationship("File", back_populates="vault")

class File(Base):
    __tablename__ = "files"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vault_id = Column(UUID(as_uuid=True), ForeignKey("vaults.id"), nullable=False)
    uploader_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    content_hash = Column(String, index=True, nullable=True)
    filename = Column(String, nullable=False)
    s3_key = Column(String, nullable=False) # MinIO Path
    mime_type = Column(String, nullable=False)
    file_size = Column(String, nullable=True)
    
    status = Column(Enum(FileStatus), default=FileStatus.QUEUED)
    meta_data = Column(JSONB, default={}) # OCR confidence, page count
    
    created_at = Column(DateTime, default=datetime.utcnow)

    vault = relationship("Vault", back_populates="files")
    uploader = relationship("User", back_populates="files")
    __table_args__ = (
        # Optimization: Index for RLS lookups
        Index('idx_file_uploader', 'uploader_id'),
        # Optimization: Index for looking up files in a project (via vault)
        Index('idx_file_vault', 'vault_id'),
        # Optimization: Status lookups for the OCR worker
        Index('idx_file_status', 'status'),
    )