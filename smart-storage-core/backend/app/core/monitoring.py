import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Define Metrics
REQUEST_COUNT = Counter(
    "http_requests_total", 
    "Total HTTP requests", 
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds", 
    "HTTP request latency", 
    ["method", "endpoint"]
)

AI_TOKEN_USAGE = Counter(
    "ai_token_usage_total",
    "Total tokens used by LLM",
    ["model", "type"] # type: input/output
)

class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Normalize endpoint (group /projects/123 -> /projects/{id})
        # Simple heuristic or use router checks. For now, simple path.
        path = request.url.path
        
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            status_code = 500
            raise e
        finally:
            process_time = time.time() - start_time
            
            # Record Metrics
            # Exclude /metrics and /health to avoid noise
            if path not in ["/metrics", "/health"]:
                REQUEST_COUNT.labels(
                    method=request.method, 
                    endpoint=path, 
                    status=status_code
                ).inc()
                
                REQUEST_LATENCY.labels(
                    method=request.method, 
                    endpoint=path
                ).observe(process_time)

        return response

def metrics_endpoint(request: Request):
    """Exposes the gathered metrics for Prometheus to scrape"""
    return Response(
        generate_latest(), 
        media_type=CONTENT_TYPE_LATEST
    )