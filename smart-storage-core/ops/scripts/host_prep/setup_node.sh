#!/bin/bash
set -e

echo "🚀 Starting Enterprise Node Setup..."

# 1. Update System
apt-get update && apt-get upgrade -y
apt-get install -y curl gnupg2 software-properties-common lsb-release ca-certificates ufw

# 2. Disable Swap (Required for Kubernetes/K3s)
swapoff -a
sed -i '/ swap / s/^\(.*\)$/#\1/g' /etc/fstab

# 3. Install NVIDIA Drivers & Container Toolkit
# This assumes a standard Ubuntu 22.04 LTS environment
if ! command -v nvidia-smi &> /dev/null; then
    echo "⚙️ Installing NVIDIA Drivers..."
    distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
    curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | apt-key add -
    curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | tee /etc/apt/sources.list.d/nvidia-docker.list
    
    apt-get update
    apt-get install -y nvidia-driver-535 nvidia-container-toolkit
    
    # Configure Docker/Containerd to use Nvidia Runtime
    nvidia-ctk runtime configure --runtime=containerd
    systemctl restart containerd
else
    echo "✅ NVIDIA Drivers already installed."
fi

# 4. Install K3s (Lightweight Kubernetes)
# We disable Traefik because we will use Nginx Ingress Controller (Production Standard)
if ! command -v k3s &> /dev/null; then
    echo "⚙️ Installing K3s..."
    curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="--disable traefik --write-kubeconfig-mode 644" sh -
else
    echo "✅ K3s already installed."
fi

# 5. Firewall Setup (Security)
echo "🔒 Configuring Firewall..."
ufw allow 22/tcp   # SSH
ufw allow 80/tcp   # HTTP
ufw allow 443/tcp  # HTTPS
ufw allow 6443/tcp # K8s API
ufw enable

echo "✅ Node Setup Complete. Please reboot to ensure Nvidia drivers load correctly."

# 6. Enable Metrics Server (Required for HPA)
echo "📊 Enabling K8s Metrics..."
# In K3s, metrics-server is included by default. 
# If using MicroK8s: microk8s enable metrics-server
# Verify it's running:
kubectl get deployment metrics-server -n kube-system || echo "⚠️ Check K3s docs to enable metrics-server if missing"

echo "✅ Optimization Setup Complete."