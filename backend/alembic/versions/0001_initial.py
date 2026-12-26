"""Initial tenant-aware schema (frozen DDL)."""
from alembic import op

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None

DDL = [
    'CREATE EXTENSION IF NOT EXISTS vector',
    'CREATE TABLE organizations (id varchar(36) PRIMARY KEY, name varchar(160) NOT NULL, created_at timestamptz NOT NULL)',
    "CREATE TABLE users (id varchar(36) PRIMARY KEY, organization_id varchar(36) NOT NULL REFERENCES organizations(id), email varchar(254) NOT NULL UNIQUE, name varchar(120) NOT NULL, password_hash text NOT NULL, role varchar(16) NOT NULL CHECK(role IN ('admin','manager','employee')), active boolean NOT NULL, created_at timestamptz NOT NULL, UNIQUE(id, organization_id))",
    'CREATE TABLE invitations (id varchar(36) PRIMARY KEY, organization_id varchar(36) NOT NULL REFERENCES organizations(id), email varchar(254) NOT NULL, role varchar(16) NOT NULL, token_hash varchar(64) NOT NULL UNIQUE, expires_at timestamptz NOT NULL, used boolean NOT NULL)',
    "CREATE TABLE documents (id varchar(36) PRIMARY KEY, organization_id varchar(36) NOT NULL REFERENCES organizations(id), owner_id varchar(36) NOT NULL, name varchar(255) NOT NULL, storage_key varchar(120) NOT NULL UNIQUE, checksum varchar(64) NOT NULL, extension varchar(8) NOT NULL, size_bytes integer NOT NULL, visibility varchar(16) NOT NULL CHECK(visibility IN ('organization','management','private')), status varchar(16) NOT NULL CHECK(status IN ('uploaded','processing','indexed','failed')), error text, processing_ms double precision, claim_id varchar(36), claimed_at timestamptz, created_at timestamptz NOT NULL, UNIQUE(id, organization_id), UNIQUE(organization_id, owner_id, checksum), FOREIGN KEY(owner_id,organization_id) REFERENCES users(id,organization_id))",
    'CREATE TABLE chunks (id varchar(36) PRIMARY KEY, document_id varchar(36) NOT NULL, organization_id varchar(36) NOT NULL, locator varchar(160) NOT NULL, content text NOT NULL, embedding vector(1536) NOT NULL, embedding_model varchar(120) NOT NULL, FOREIGN KEY(document_id,organization_id) REFERENCES documents(id,organization_id) ON DELETE CASCADE)',
    'CREATE TABLE conversations (id varchar(36) PRIMARY KEY, organization_id varchar(36) NOT NULL, user_id varchar(36) NOT NULL, title varchar(120) NOT NULL, created_at timestamptz NOT NULL, FOREIGN KEY(user_id,organization_id) REFERENCES users(id,organization_id))',
    'CREATE TABLE messages (id varchar(36) PRIMARY KEY, conversation_id varchar(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE, role varchar(16) NOT NULL, content text NOT NULL, citations json NOT NULL, feedback boolean, created_at timestamptz NOT NULL)',
    'CREATE TABLE usage_events (id varchar(36) PRIMARY KEY, organization_id varchar(36) NOT NULL, user_id varchar(36) NOT NULL, kind varchar(16) NOT NULL, model varchar(120) NOT NULL, api_requests integer NOT NULL, input_tokens integer NOT NULL, output_tokens integer NOT NULL, estimated_cost double precision, latency_ms double precision NOT NULL, retrieval_ms double precision NOT NULL, generation_ms double precision NOT NULL, success boolean NOT NULL, created_at timestamptz NOT NULL, FOREIGN KEY(user_id,organization_id) REFERENCES users(id,organization_id))',
    'CREATE TABLE audit_events (id varchar(36) PRIMARY KEY, organization_id varchar(36) NOT NULL REFERENCES organizations(id), actor_id varchar(36) NOT NULL, action varchar(64) NOT NULL, target_id varchar(36) NOT NULL, created_at timestamptz NOT NULL)',
    'CREATE TABLE rate_limits (key varchar(128) NOT NULL, "window" integer NOT NULL, count integer NOT NULL, PRIMARY KEY(key,"window"))',
    'CREATE INDEX ix_users_organization_id ON users(organization_id)',
    'CREATE INDEX ix_invitations_organization_id ON invitations(organization_id)',
    'CREATE INDEX ix_documents_organization_id ON documents(organization_id)',
    'CREATE INDEX ix_documents_status ON documents(status)',
    'CREATE INDEX ix_chunks_tenant_document ON chunks(organization_id,document_id)',
    'CREATE INDEX ix_conversations_organization_id ON conversations(organization_id)',
    'CREATE INDEX ix_conversations_user_id ON conversations(user_id)',
    'CREATE INDEX ix_messages_conversation_id ON messages(conversation_id)',
    'CREATE INDEX ix_usage_tenant_date ON usage_events(organization_id,created_at)',
    'CREATE INDEX ix_audit_events_organization_id ON audit_events(organization_id)',
]

def upgrade():
    for statement in DDL:
        op.execute(statement)

def downgrade():
    for table in ('rate_limits','audit_events','usage_events','messages','conversations','chunks','documents','invitations','users','organizations'):
        op.execute(f'DROP TABLE {table}')
