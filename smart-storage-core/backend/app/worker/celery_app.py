import os
from celery import Celery
from kombu import Queue, Exchange
from app.core.config import settings

# 1. Configuration
# Get Redis URL from settings or Environment (K8s Service DNS)
REDIS_URL = os.getenv("REDIS_URL", "redis://:SecureRedis123!@localhost:6379/0")

celery_app = Celery(
    "smart_storage_worker",
    broker=REDIS_URL,
    backend=REDIS_URL
)

# 2. Queue Definitions (Enterprise Scaling)
# We separate tasks so we can scale GPU workers (OCR) independently from CPU/RAM workers (Vectors)
celery_app.conf.task_queues = (
    Queue('default', Exchange('default'), routing_key='default'),
    Queue('ocr_queue', Exchange('ocr'), routing_key='ocr'),       # High CPU/GPU
    Queue('vector_queue', Exchange('vector'), routing_key='vector'), # High Memory
)

# 3. Task Routing
celery_app.conf.task_routes = {
    # The OCR task goes to the GPU queue
    'app.worker.tasks.run_ocr_task': {'queue': 'ocr_queue'},
    
    # The Vectorization task goes to the High-RAM queue
    'app.worker.tasks.run_vector_task': {'queue': 'vector_queue'},
    
    # Orchestrator is lightweight, stays on default
    'app.worker.tasks.pipeline_orchestrator': {'queue': 'default'},
}

# 4. General Settings & Resilience
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,

    # Reliability
    task_acks_late=True,             # Only acknowledge message AFTER task succeeds
    task_reject_on_worker_lost=True, # Re-queue task if worker crashes (e.g. OOM)
    task_track_started=True,         # Allow monitoring "STARTED" state

    # Timeouts (Prevent Zombie Tasks)
    task_time_limit=600,             # Hard kill after 10 minutes
    task_soft_time_limit=500,        # Raise exception after ~8 minutes to allow cleanup
    
    # Worker Health Management
    worker_concurrency=2,            # Keep concurrency low per pod (AI models are heavy)
    worker_prefetch_multiplier=1,    # One task at a time per process (don't hoard tasks)
    worker_max_tasks_per_child=50,   # Restart worker process after 50 tasks to clear memory leaks (Torch/Paddle)
)

# 5. Register Signals (Model Pre-loading)
# This imports the logic that loads models into VRAM when the worker boots
import app.worker.signals  # noqa

# 6. Task Discovery
celery_app.autodiscover_tasks(["app.worker"])