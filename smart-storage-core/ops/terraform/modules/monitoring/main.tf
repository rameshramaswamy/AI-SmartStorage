terraform {
  required_providers {
    helm = { source = "hashicorp/helm" }
    kubernetes = { source = "hashicorp/kubernetes" }
  }
}

resource "kubernetes_namespace" "monitoring" {
  metadata {
    name = "monitoring"
  }
}

# 1. Kube Prometheus Stack (Prometheus + Grafana + NodeExporter)
resource "helm_release" "kube_prometheus" {
  name       = "prometheus"
  repository = "https://prometheus-community.github.io/helm-charts"
  chart      = "kube-prometheus-stack"
  namespace  = kubernetes_namespace.monitoring.metadata[0].name
  version    = "56.0.0"

  # Tuning for Single Node Bare Metal
  set {
    name  = "alertmanager.enabled"
    value = "false" # Disable if not setting up Email/Slack alerts yet
  }
  set {
    name  = "grafana.adminPassword"
    value = var.grafana_password
  }
  set {
    name  = "prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues"
    value = "false" # Allow scraping any ServiceMonitor in the cluster
  }
}

# 2. NVIDIA DCGM Exporter (GPU Metrics)
# This exports: DCGM_FI_DEV_GPU_TEMP, DCGM_FI_DEV_GPU_UTIL, etc.
resource "helm_release" "dcgm_exporter" {
  name       = "dcgm-exporter"
  repository = "https://nvidia.github.io/dcgm-exporter/helm-charts"
  chart      = "dcgm-exporter"
  namespace  = "monitoring" # Put in same namespace
  
  set {
    name  = "serviceMonitor.enabled"
    value = "true" # Create ServiceMonitor for Prometheus to find it automatically
  }
}