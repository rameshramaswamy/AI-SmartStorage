import asyncio
import uuid
from sqlalchemy import text, insert
from sqlalchemy.ext.asyncio import create_async_engine

# Config
DB_URL = "postgresql+asyncpg://postgres:SecureDB123!@localhost:5432/smart_storage_db"

async def test_rls():
    engine = create_async_engine(DB_URL)
    
    # IDs
    user_a = str(uuid.uuid4())
    user_b = str(uuid.uuid4())
    proj_a = str(uuid.uuid4())
    proj_b = str(uuid.uuid4())

    async with engine.begin() as conn:
        print("🛠 Setting up Seed Data (Bypassing RLS for setup)...")
        # We perform raw inserts. Note: In real app, we insert into 'users' first.
        # Here we assume tables exist. 
        # CAUTION: If RLS is ON, even inserts might need policy. 
        # Usually, we have a "service_role" user that bypasses RLS.
        # For this test, we temporarily disable RLS or assume 'postgres' superuser bypasses it.
        
        await conn.execute(text(f"INSERT INTO users (id, email, role) VALUES ('{user_a}', 'a@test.com', 'user')"))
        await conn.execute(text(f"INSERT INTO users (id, email, role) VALUES ('{user_b}', 'b@test.com', 'user')"))
        
        await conn.execute(text(f"INSERT INTO projects (id, name, owner_id) VALUES ('{proj_a}', 'Project A', '{user_a}')"))
        await conn.execute(text(f"INSERT INTO projects (id, name, owner_id) VALUES ('{proj_b}', 'Project B', '{user_b}')"))

    print("✅ Seed Data Created.")

    # TEST 1: User A tries to read all projects
    async with engine.connect() as conn:
        print("\n🕵️ User A accessing Database...")
        # Simulate Auth Middleware setting context
        await conn.execute(text(f"SELECT set_config('app.current_user_id', '{user_a}', false)"))
        
        result = await conn.execute(text("SELECT name FROM projects"))
        rows = result.fetchall()
        print(f"   User A sees: {rows}")
        
        # Verification
        names = [r[0] for r in rows]
        if "Project A" in names and "Project B" not in names:
            print("   ✅ RLS WORKING: User A only sees their own project.")
        else:
            print("   ❌ RLS FAILED: Leakage detected.")

    # Cleanup
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE users CASCADE"))

if __name__ == "__main__":
    asyncio.run(test_rls())