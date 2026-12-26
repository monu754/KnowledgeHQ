"""Durable object cleanup after logical deletion."""
from alembic import op

revision='0003_object_cleanup'
down_revision='0002_retrieval_indexes'
branch_labels=None
depends_on=None

def upgrade():
    op.execute('CREATE TABLE object_deletions (id varchar(36) PRIMARY KEY, storage_key varchar(120) NOT NULL UNIQUE, attempts integer NOT NULL, next_attempt_at timestamptz NOT NULL, created_at timestamptz NOT NULL)')
    op.execute('CREATE INDEX ix_object_deletions_next_attempt_at ON object_deletions (next_attempt_at)')

def downgrade():
    op.execute('DROP TABLE object_deletions')
