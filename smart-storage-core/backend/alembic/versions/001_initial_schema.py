"""Initial schema and RLS

Revision ID: 001
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade() -> None:
    # 1. Create Tables (Condensed for brevity, usually auto-generated)
    op.create_table('users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('role', sa.Enum('super_admin', 'user', name='userrole'), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True),
    )
    # ... (Create Project, Vault, File tables similarly) ...
    
    # 2. Apply RLS SQL
    with open("app/db/rls_policies.sql", "r") as f:
        op.execute(f.read())

def downgrade() -> None:
    op.execute("DROP TABLE files CASCADE")
    op.execute("DROP TABLE vaults CASCADE")
    op.execute("DROP TABLE projects CASCADE")
    op.execute("DROP TABLE users CASCADE")
    op.execute("DROP TYPE userrole")