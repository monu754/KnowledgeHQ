"""Search indexes for authorized exact search, optional ANN, and lexical retrieval."""
from alembic import op

revision='0002_retrieval_indexes'
down_revision='0001_initial'
branch_labels=None
depends_on=None

def upgrade():
    op.execute('CREATE INDEX ix_chunks_tenant_model ON chunks (organization_id, embedding_model)')
    op.execute('CREATE INDEX ix_chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops)')
    op.execute("CREATE INDEX ix_chunks_content_fts ON chunks USING gin (to_tsvector('english'::regconfig, content))")

def downgrade():
    for name in ('ix_chunks_content_fts','ix_chunks_embedding_hnsw','ix_chunks_tenant_model'):
        op.execute(f'DROP INDEX {name}')
