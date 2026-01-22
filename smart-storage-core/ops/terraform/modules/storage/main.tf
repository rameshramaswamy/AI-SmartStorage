terraform {
  required_providers {
    kubernetes = { source = "hashicorp/kubernetes" }
    helm       = { source = "hashicorp/helm" }
  }
}

# 1. Create a dedicated Namespace for Data/App
resource "kubernetes_namespace" "smart_storage" {
  metadata {
    name = "smart-storage"
    labels = {
      "pod-security.kubernetes.io/enforce" = "restricted" 
    }
  }
}

# 2. Network Policies (Zero Trust)
# Deny all traffic by default, then allow specific flows
resource "kubernetes_network_policy" "default_deny" {
  metadata {
    name      = "default-deny-all"
    namespace = kubernetes_namespace.smart_storage.metadata[0].name
  }
  spec {
    pod_selector {}
    policy_types = ["Ingress", "Egress"]
  }
}

# Allow Redis/PG/MinIO to accept traffic from within the namespace
resource "kubernetes_network_policy" "allow_internal_data" {
  metadata {
    name      = "allow-data-access"
    namespace = kubernetes_namespace.smart_storage.metadata[0].name
  }
  spec {
    pod_selector {
      match_labels = {
        "app.kubernetes.io/part-of" = "smart-storage" # Common label
      }
    }
    policy_types = ["Ingress"]
    ingress {
      from {
        namespace_selector {
          match_labels = {
            name = "smart-storage"
          }
        }
      }
    }
  }
}


# 3. Redis (Production Hardened)
resource "helm_release" "redis" {
  name       = "redis"
  repository = "https://charts.bitnami.com/bitnami"
  chart      = "redis"
  namespace  = kubernetes_namespace.smart_storage.metadata[0].name
  version    = "18.1.5"

  set {
    name  = "architecture"
    value = "standalone" # Keep standalone for single server, but add persistence
  }
  set {
    name  = "master.persistence.enabled"
    value = "true"
  }
  set {
    name  = "master.persistence.size"
    value = "10Gi"
  }
  set {
    name  = "master.resources.limits.memory"
    value = "512Mi" # Prevent Redis from eating all RAM
  }
  set {
    name  = "metrics.enabled"
    value = "true" # For Prometheus
  }
  set {
    name  = "auth.password"
    value = var.redis_password
  }
}

# 3. MinIO (S3 Compatible Object Storage)
resource "helm_release" "minio" {
  name       = "minio"
  repository = "https://charts.min.io/minio"
  chart      = "minio"
  namespace  = kubernetes_namespace.smart_storage.metadata[0].name
  version    = "5.0.14"

  set {
    name  = "mode"
    value = "standalone"
  }
  set {
    name  = "replicas"
    value = "1"
  }
  set {
    name  = "rootUser"
    value = var.minio_user
  }
  set {
    name  = "rootPassword"
    value = var.minio_password
  }
  set {
    name  = "persistence.enabled"
    value = "true"
  }
  set {
    name  = "persistence.size"
    value = "50Gi" # Adjust based on physical disk
  }
}

# 4. PostgreSQL (Supabase Compatible)
# We use the Bitnami chart but ensure pgvector is available
resource "helm_release" "postgresql" {
  name       = "postgresql"
  repository = "https://charts.bitnami.com/bitnami"
  chart      = "postgresql"
  namespace  = kubernetes_namespace.smart_storage.metadata[0].name
  version    = "13.2.24"


  set {
    name  = "primary.resources.limits.memory"
    value = "4Gi"
  }
  set {
    name  = "metrics.enabled"
    value = "true"
  }

  set {
    name  = "auth.postgresPassword"
    value = var.postgres_password
  }
  set {
    name  = "auth.database"
    value = "smart_storage_db"
  }
  set {
    name  = "primary.persistence.enabled"
    value = "true"
  }
  set {
    name  = "primary.persistence.size"
    value = "20Gi"
  }
  
  # Init script to enable PGVector Extension automatically on startup
  set {
    name  = "primary.initdb.scripts.enable_vector\\.sql"
    value = "CREATE EXTENSION IF NOT EXISTS vector;"
  }

  # --- OPTIMIZATION: PgBouncer ---
  set {
    name  = "pgbouncer.enabled"
    value = "true"
  }
  set {
    name  = "pgbouncer.auth.database"
    value = "smart_storage_db"
  }
  set {
    name  = "pgbouncer.auth.username"
    value = "postgres"
  }
  set {
    name  = "pgbouncer.auth.password"
    value = var.postgres_password
  }
  # Tuning PgBouncer for High Concurrency
  set {
    name  = "pgbouncer.maxClientConnections"
    value = "1000"
  }
  set {
    name  = "pgbouncer.poolMode"
    value = "transaction" # Best for web apps
  }

  set {
    name  = "primary.extendedConfiguration"
    value = <<-EOT
      max_connections=200
      shared_buffers=2GB
      work_mem=32MB
      maintenance_work_mem=256MB
      effective_cache_size=4GB
      
      # NVMe SPECIFIC SETTINGS
      random_page_cost=1.1          # Default is 4.0 (HDD). 1.1 tells DB that seeking is cheap.
      effective_io_concurrency=200  # Default is 1. SSDs can handle concurrent IO.
      wal_compression=on            # Reduces disk IO usage for Write Ahead Logs
      synchronous_commit=off        # Small risk of data loss (1s) on crash, but HUGE write speed boost.
    EOT
  }
}

# 5. Output Service Endpoints for the App to use
output "redis_host" {
  value = "redis-master.smart-storage.svc.cluster.local"
}

output "minio_host" {
  value = "minio.smart-storage.svc.cluster.local"
}

output "postgres_host" {
  value = "postgresql.smart-storage.svc.cluster.local"
}