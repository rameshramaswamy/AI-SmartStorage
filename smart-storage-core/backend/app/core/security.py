from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.config import settings
from app.db.session import get_db

from fastapi import Request, HTTPException
from fastapi_limiter.depends import RateLimiter

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


async def role_based_rate_limit(request: Request):
    """
    Dynamic rate limit callback.
    Returns: (limit, seconds) tuple.
    """
    # 1. Extract Role (Mock logic for Phase 5, in prod decode JWT)
    # We assume middleware/auth has already validated token
    # and populated request.state.user or similar. 
    # Here we fallback to a header for simulation if state is missing.
    
    # Simulate extracting role from token
    # token = request.headers.get("Authorization")
    # role = decode(token).get("role", "user")
    
    # For now, let's assume standard 'user'
    role = "user" 
    
    if role == "super_admin":
        return 100, 60 # 100 req / minute
    elif role == "company_admin":
        return 50, 60  # 50 req / minute
    else:
        return 10, 60  # 10 req / minute (Strict for Files/AI)
    
async def get_current_user_id(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    try:
        # 1. Verify JWT (from Supabase/GoTrue)
        # payload = jwt.decode(token, settings.SUPABASE_JWT_SECRET, algorithms=[settings.ALGORITHM])
        # user_id: str = payload.get("sub")
        
        # MOCK FOR PHASE 1 DEV:
        # Since we don't have a live Supabase instance issuing tokens yet, 
        # we accept a "dummy" token that is just the User UUID string.
        user_id = token 
        role = "user" # Extract from claims in real implementation
        
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
            
        # 2. Set RLS Context in Postgres Session
        # This is the MAGIC that makes RLS work with our connection pool
        await db.execute(text(f"SELECT set_config('app.current_user_id', '{user_id}', false)"))
        await db.execute(text(f"SELECT set_config('app.current_user_role', '{role}', false)"))
        
        return user_id
        
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")