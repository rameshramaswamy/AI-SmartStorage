import subprocess
import time
import socket
import sys

def kubectl_port_forward(service, local_port, remote_port, namespace="smart-storage"):
    """
    Background process to forward ports so we can test from localhost.
    """
    cmd = [
        "kubectl", "port-forward", 
        f"svc/{service}", 
        f"{local_port}:{remote_port}", 
        "-n", namespace
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3) # Wait for connection
    return proc

def test_postgres():
    print("🐘 Testing PostgreSQL + PgVector...")
    try:
        # Requires: pip install psycopg2-binary
        import psycopg2
        conn = psycopg2.connect(
            dbname="smart_storage_db",
            user="postgres",
            password="SecureDB123!",
            host="localhost",
            port="5432"
        )
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        res = cur.fetchone()
        
        # Check Vector Extension
        cur.execute("SELECT * FROM pg_extension WHERE extname = 'vector';")
        ext = cur.fetchone()
        
        conn.close()
        
        if res and ext:
            print("✅ Postgres Connection: OK")
            print("✅ PgVector Extension: Enabled")
            return True
        else:
            print("❌ PgVector missing")
            return False
    except Exception as e:
        print(f"❌ Postgres Failed: {e}")
        return False

def test_minio():
    print("🪣 Testing MinIO Storage...")
    try:
        # Requires: pip install minio
        from minio import Minio
        client = Minio(
            "localhost:9000",
            access_key="admin",
            secret_key="SecureMinio123!",
            secure=False
        )
        # Create a test bucket
        if not client.bucket_exists("healthcheck"):
            client.make_bucket("healthcheck")
        print("✅ MinIO Connection: OK (Bucket Created)")
        return True
    except Exception as e:
        print(f"❌ MinIO Failed: {e}")
        return False

def test_redis():
    print("⚡ Testing Redis...")
    try:
        # Requires: pip install redis
        import redis
        r = redis.Redis(
            host='localhost', 
            port=6379, 
            password='SecureRedis123!', 
            decode_responses=True
        )
        r.set('foo', 'bar')
        val = r.get('foo')
        if val == 'bar':
            print("✅ Redis Connection: OK")
            return True
        return False
    except Exception as e:
        print(f"❌ Redis Failed: {e}")
        return False

if __name__ == "__main__":
    print("--- 🛠 Persistence Layer Verification ---")
    
    # Start Port Forwards
    pf_pg = kubectl_port_forward("postgresql", 5432, 5432)
    pf_minio = kubectl_port_forward("minio", 9000, 9000)
    pf_redis = kubectl_port_forward("redis-master", 6379, 6379)
    
    try:
        pg_ok = test_postgres()
        minio_ok = test_minio()
        redis_ok = test_redis()
        
        if pg_ok and minio_ok and redis_ok:
            print("\n🎉 SUCCESS: All Persistence Services are Online.")
        else:
            print("\n⚠️ FAILURE: One or more services failed.")
            sys.exit(1)
            
    finally:
        # Cleanup
        pf_pg.terminate()
        pf_minio.terminate()
        pf_redis.terminate()