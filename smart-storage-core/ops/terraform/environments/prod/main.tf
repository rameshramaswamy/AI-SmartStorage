# Root Terraform Module for Production
terraform {
  required_providers {
    kubernetes = {
      source = "hashicorp/kubernetes"
      version = ">= 2.20.0"
    }
    helm = {
      source = "hashicorp/helm"
      version = ">= 2.9.0"
    }
  }
}

# Connect to the local K3s cluster
provider "kubernetes" {
  config_path = "/etc/rancher/k3s/k3s.yaml"
}

provider "helm" {
  kubernetes {
    config_path = "/etc/rancher/k3s/k3s.yaml"
  }
}

# --- Module: Ingress Controller (Nginx) ---
resource "helm_release" "ingress_nginx" {
  name       = "ingress-nginx"
  repository = "https://kubernetes.github.io/ingress-nginx"
  chart      = "ingress-nginx"
  namespace  = "ingress-nginx"
  create_namespace = true

  set {
    name  = "controller.service.type"
    value = "LoadBalancer" 
    # On Bare metal K3s, LoadBalancer works via built-in Klipper LB, 
    # binding ports 80/443 on the host.
  }
  
  set {
    name  = "controller.metrics.enabled"
    value = "true"
  }

  # --- OPTIMIZATION: HTTP/2 & Tuning ---
  set {
    name  = "controller.config.use-http2"
    value = "true"
  }
  set {
    name  = "controller.config.keep-alive"
    value = "75"
  }
  set {
    name  = "controller.config.worker-processes"
    value = "4" # Match number of CPU cores on physical node approx
  }
  set {
    name  = "controller.config.upstream-keepalive-connections"
    value = "100"
  }
  
}

# --- Module: Cert Manager (SSL) ---
resource "helm_release" "cert_manager" {
  name       = "cert-manager"
  repository = "https://charts.jetstack.io"
  chart      = "cert-manager"
  namespace  = "cert-manager"
  create_namespace = true
  version    = "v1.14.0"

  set {
    name  = "installCRDs"
    value = "true"
  }
}

# --- Output ---
output "ingress_status" {
  value = "Ingress Nginx and Cert Manager deployed."
}


module "storage_layer" {
  source = "../../modules/storage"

  # In a real CI/CD, these come from Environment Variables or Vault
  # For local deployment, we define them here or via -var input
  redis_password    = "SecureRedis123!"
  minio_user        = "admin"
  minio_password    = "SecureMinio123!"
  postgres_password = "SecureDB123!"
}

output "storage_endpoints" {
  value = {
    redis    = module.storage_layer.redis_host
    minio    = module.storage_layer.minio_host
    postgres = module.storage_layer.postgres_host
  }
}




module "monitoring_layer" {
  source = "../../modules/monitoring"
  grafana_password = "SecureGrafana123!"
}