import subprocess
import sys

def run_command(command):
    try:
        result = subprocess.run(
            command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"❌ Command failed: {command}")
        print(e.stderr)
        return None

def check_nvidia():
    print("🔍 Checking GPU Status...")
    res = run_command("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader")
    if res:
        print(f"✅ GPU Detected: {res}")
        return True
    return False

def check_k8s_nodes():
    print("🔍 Checking Kubernetes Node Status...")
    res = run_command("kubectl get nodes")
    if "Ready" in str(res):
        print("✅ Kubernetes Node is Ready")
        return True
    return False

def check_ingress():
    print("🔍 Checking Nginx Ingress...")
    res = run_command("kubectl get pods -n ingress-nginx")
    if "Running" in str(res):
        print("✅ Nginx Ingress is Running")
        return True
    return False

if __name__ == "__main__":
    print("--- 🛠 Infrastructure Testbed ---")
    gpu = check_nvidia()
    k8s = check_k8s_nodes()
    # Note: Ingress check assumes Terraform has been applied
    ingress = check_ingress()

    if gpu and k8s:
        print("\n🎉 SUCCESS: Infrastructure is ready for Database Deployment.")
    else:
        print("\n⚠️ FAILURE: Please check logs above.")
        sys.exit(1)