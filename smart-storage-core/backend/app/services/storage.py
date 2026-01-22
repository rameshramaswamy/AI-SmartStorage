from minio import Minio
from datetime import timedelta
from app.core.config import settings

class StorageService:
    def __init__(self):
        # In production, these should come from settings
        # Localhost development defaults:
        self.client = Minio(
            "localhost:9000",
            access_key="admin",
            secret_key="SecureMinio123!",
            secure=False # True if using HTTPS
        )
        self.bucket_name = "raw-uploads"

    def ensure_bucket(self):
        if not self.client.bucket_exists(self.bucket_name):
            self.client.make_bucket(self.bucket_name)

    def generate_presigned_url(self, object_name: str, content_type: str) -> str:
        self.ensure_bucket()
        
        # Generate URL valid for 10 minutes
        url = self.client.get_presigned_url(
            "PUT",
            self.bucket_name,
            object_name,
            expires=timedelta(minutes=10),
            response_headers={"response-content-type": content_type},
        )
        return url

storage_service = StorageService()