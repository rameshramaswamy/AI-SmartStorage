from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Storage AI"
    # Database (defaults to localhost port-forward for dev)
    DATABASE_URL: str = "postgresql+asyncpg://postgres:SecureDB123!@localhost:5432/smart_storage_db"
    
    # Auth (Supabase or self-hosted GoTrue)
    SUPABASE_JWT_SECRET: str = "your-super-secret-jwt-token-provided-by-supabase"
    ALGORITHM: str = "HS256"
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    VECTOR_CHUNK_SIZE: int = 1000
    VECTOR_CHUNK_OVERLAP: int = 200

    # LLM Settings
    # Internal K8s DNS for the vLLM service
    LLM_API_BASE: str = "http://llm-service.smart-storage.svc.cluster.local:80/v1"
    LLM_API_KEY: str = "EMPTY" # vLLM doesn't require a key internally
    LLM_MODEL_NAME: str = "TheBloke/Mistral-7B-Instruct-v0.2-AWQ"

    NEO4J_URI: str = "bolt://neo4j.smart-storage.svc.cluster.local:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "SecureGraph123!"
    
    # RAG Settings
    MAX_CONTEXT_TOKENS: int = 4096
    RETRIEVAL_K: int = 5 # Number of chunks to retrieve
    
    class Config:
        env_file = ".env"

settings = Settings()