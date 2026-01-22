import uuid
from fastapi import FastAPI, Request,Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from app.api.v1.api import api_router
from app.core.config import settings
from app.core.logging import setup_logging
import logging
from fastapi.responses import ORJSONResponse
from contextlib import asynccontextmanager
import redis.asyncio as redis
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
from sqlalchemy import text
from app.db.session import AsyncSessionLocal
from app.core.monitoring import PrometheusMiddleware, metrics_endpoint
# Initialize Logging
setup_logging()
logger = logging.getLogger(__name__)


# Lifespan manager to handle startup/shutdown logic
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect to Redis (using the K8s DNS name)
    redis_url = "redis://:SecureRedis123!@redis-master.smart-storage.svc.cluster.local:6379"
    # For local dev fallback:
    # redis_url = "redis://:SecureRedis123!@localhost:6379"
    
    redis_connection = redis.from_url(redis_url, encoding="utf-8", decode_responses=True)
    await FastAPILimiter.init(redis_connection)
    yield
    await redis_connection.close()

app = FastAPI(
    title=settings.PROJECT_NAME,
    default_response_class=ORJSONResponse, 
    docs_url=None if settings.ENVIRONMENT == "production" else "/docs",
    redoc_url=None
)

app.add_middleware(PrometheusMiddleware)
app.add_route("/metrics", metrics_endpoint)
# 1. Security Headers (CORS)
# Strictly limit origins in production
origins = [
    "http://localhost:3000", # Dev Frontend
    "https://your-internal-domain.com"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# 2. Correlation ID Middleware
@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    # In a real app, use ContextVars to pass this to the logger
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response

app.include_router(api_router, prefix="/api/v1")

@app.get("/health", dependencies=[Depends(RateLimiter(times=5, seconds=60))])
def health_check():
    return {"status": "ok", "version": "1.0.0"}

@app.get("/health/deep")
async def deep_health_check():
    """Checks dependencies: DB, Redis"""
    status = {"db": "unknown", "redis": "unknown"}
    
    # Check DB
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        status["db"] = "ok"
    except Exception as e:
        status["db"] = f"error: {str(e)}"
        
    # Check Redis (via Limiter connection)
    try:
        await FastAPILimiter.redis.ping()
        status["redis"] = "ok"
    except Exception as e:
        status["redis"] = f"error: {str(e)}"

    if status["db"] != "ok" or status["redis"] != "ok":
        # Returns 503 so K8s LoadBalancer removes this pod from traffic
        from fastapi import Response, status as http_status
        return Response(content=ORJSONResponse(status).body, status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE)
        
    return status