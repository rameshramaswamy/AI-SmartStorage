from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Enterprise Connection Pooling
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False, # Disable SQL echo in Prod
    pool_size=20, # Maintain 20 connections
    max_overflow=10, # Allow burst to 30
    pool_timeout=30,
    pool_recycle=1800, # Recycle connections every 30 mins to prevent stale sockets
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()