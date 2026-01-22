import multiprocessing
import os

# Binding
bind = "0.0.0.0:8000"

# Workers: Formula is (2 x CPUs) + 1
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"

# Logging
accesslog = "-" # Stdout
errorlog = "-"  # Stderr
loglevel = "info"

# Timeouts (Important for AI tasks if they block HTTP, though we use Async)
timeout = 120
keepalive = 5