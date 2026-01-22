

**Smart Storage AI** is a self-hosted, private-by-design Enterprise Knowledge Management platform. It combines secure document storage with a state-of-the-art RAG (Retrieval Augmented Generation) pipeline, running entirely on your physical GPU infrastructure to ensure data sovereignty.

---

##  System Architecture

The platform follows an **Event-Driven Microservices Architecture** deployed on Kubernetes.

```mermaid
graph TD
    User[Web Client] -->|HTTPS| Ingress[Nginx Ingress]
    Ingress --> FE[Next.js Frontend]
    Ingress --> API[FastAPI Gateway]
    
    subgraph "Core Services"
        API --> Auth[Supabase Auth]
        API --> SQL[(Postgres + RLS)]
        API --> S3[(MinIO Vaults)]
    end

    subgraph "Intelligence Plane (GPU)"
        API -->|Redis Queue| Worker_OCR[OCR Worker (PaddleOCR)]
        API -->|Redis Queue| Worker_Vec[Vector Worker (FAISS)]
        Worker_Vec --> VectorDB[(FAISS + BM25)]
        
        API -->|RAG Request| RAG[RAG Engine]
        RAG --> LLM[vLLM / Llama-3]
        RAG --> Graph[(Neo4j Knowledge Graph)]
    end
```

---

##  Key Features

###  Intelligence & RAG
*   **Hybrid Search:** Combines Vector Search (Semantic) with BM25 (Keyword) using Reciprocal Rank Fusion (RRF).
*   **Local LLM Inference:** Runs Llama-3-70B or Mixtral locally via vLLM on NVIDIA GPUs.
*   **Advanced OCR:** PaddleOCR with GPU acceleration for scanned PDFs (English & Vietnamese).
*   **Context Awareness:** Semantic Chunking, Cross-Encoder Reranking, and Long-Context Reordering.
*   **Citations:** AI answers are strictly grounded in documents with clickable source references.

###  Security & Enterprise
*   **Row-Level Security (RLS):** Database policies enforce strict data isolation between users and departments.
*   **Private Vaults:** MinIO buckets with encryption at rest.
*   **Role-Based Rate Limiting:** Differential throttling for Users vs. Admins.
*   **Billing Integration:** Stripe Subscriptions and Feature Gating middleware.

###  Observability
*   **Full Monitoring Stack:** Prometheus & Grafana dashboards for GPU Temp, VRAM, API Latency, and Error Rates.
*   **Audit Trails:** Structured JSON logs for every AI interaction and file access.

---

##  Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js 14, TypeScript, Tailwind CSS, Zustand, React Markdown |
| **Backend** | Python 3.11, FastAPI, SQLAlchemy (Async), Pydantic |
| **Database** | PostgreSQL 15 (pgvector), Redis 7, Neo4j 5 |
| **Storage** | MinIO (S3 Compatible) |
| **AI Inference** | vLLM, LangChain, FAISS, FlashRank, PaddleOCR |
| **Infrastructure** | Kubernetes (K3s), Docker, Terraform, Helm, Nginx |
| **Hardware** | NVIDIA GPU (24GB+ VRAM), NVMe Storage |

---

##  Prerequisites

Before deploying, ensure your physical server meets these requirements:

1.  **OS:** Ubuntu 22.04 LTS
2.  **GPU:** NVIDIA GPU (RTX 3090/4090 or A100/A6000) with drivers installed.
3.  **RAM:** Minimum 64GB (128GB Recommended for high concurrency).
4.  **Storage:** 1TB+ NVMe SSD.
5.  **Tools:** `kubectl`, `docker`, `terraform`, `nvidia-container-toolkit`.

---

##  Installation & Deployment

### 1. Initialize Project Structure
Run the scaffolding scripts provided in the development phase to generate the codebase:
```bash
python generate_scaffold.py           # Core Backend & Ops
python generate_etl_scaffold.py       # Workers & AI
python generate_intelligence_scaffold.py # LLM & RAG
python generate_frontend_scaffold.py  # Next.js UI
python generate_enterprise_scaffold.py # Billing & Graph
```

### 2. Infrastructure Setup (Bare Metal)
Prepare the node and install K3s with GPU support:
```bash
cd smart-storage-core/ops/scripts/host_prep
sudo bash setup_node.sh
```

### 3. Deploy Core Services (Terraform)
Deploy Postgres, MinIO, Redis, and Monitoring stack:
```bash
cd smart-storage-core/ops/terraform/environments/prod
terraform init
terraform apply -auto-approve
```

### 4. Deploy Application Layers
Apply Kubernetes manifests for the API, Workers, and LLM:
```bash
# Create Secrets
kubectl create secret generic backend-secrets \
  --from-literal=database_url="postgresql+asyncpg://postgres:SecureDB123!@postgresql-pgbouncer.smart-storage.svc.cluster.local:6432/smart_storage_db" \
  --from-literal=jwt_secret="your-jwt-secret" \
  --from-literal=hf_token="your-huggingface-token" \
  -n smart-storage

# Deploy Components
kubectl apply -f smart-storage-core/ops/k8s/manifests/backend-deployment.yaml
kubectl apply -f smart-storage-core/ops/k8s/manifests/worker-deployment.yaml
kubectl apply -f smart-storage-core/ops/k8s/manifests/llm/vllm-deployment.yaml
kubectl apply -f smart-storage-core/ops/k8s/manifests/graph/neo4j-deployment.yaml
```

### 5. Start Frontend
For production, build a Docker container. For local dev:
```bash
cd smart-storage-frontend
npm install
npm run dev
```

---

##  Developer Workflow

### Running Locally (Hybrid Mode)
You can run the Backend/Frontend locally while keeping stateful services (DB, Redis) in K8s via port-forwarding.

1.  **Port Forward Services:**
    ```bash
    # Run in separate terminals
    kubectl port-forward svc/postgresql 5432:5432 -n smart-storage
    kubectl port-forward svc/redis-master 6379:6379 -n smart-storage
    kubectl port-forward svc/minio 9000:9000 -n smart-storage
    ```

2.  **Start Backend:**
    ```bash
    cd smart-storage-core/backend
    export DATABASE_URL="postgresql+asyncpg://postgres:SecureDB123!@localhost:5432/smart_storage_db"
    uvicorn app.main:app --reload
    ```

3.  **Start Workers:**
    ```bash
    celery -A app.worker.celery_app worker --loglevel=info --pool=solos -Q ocr_queue,vector_queue,default
    ```

---

##  Environment Variables

Create a `.env` file in `backend/`:

```ini
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
REDIS_URL=redis://:pass@host:6379/0

# Security
SUPABASE_JWT_SECRET=your-secret
ALGORITHM=HS256

# AI Configuration
LLM_API_BASE=http://llm-service:8000/v1
LLM_MODEL_NAME=TheBloke/Mistral-7B-Instruct-v0.2-AWQ
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2

# Object Storage
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=securepass
MINIO_BUCKET=raw-uploads

# Enterprise
STRIPE_SECRET_KEY=sk_test_...
NEO4J_URI=bolt://neo4j:7687
```

---

##  Monitoring & Admin

*   **Grafana:** `http://localhost:3000` (Default: `admin` / `SecureGrafana123!`)
*   **Neo4j Browser:** `http://localhost:7474`
*   **MinIO Console:** `http://localhost:9001`
*   **API Docs:** `http://localhost:8000/docs`

---

##  Security Notes

*   **Zero Trust:** All pods are denied network access by default; explicit NetworkPolicies allow traffic.
*   **Container Security:** All application containers run as non-root users (`uid: 1000`).
*   **Virus Scan:** Ensure ClamAV sidecars are enabled in the ingestion pipeline manifests for production.

---

```