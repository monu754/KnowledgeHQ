"""Remember every source supplied to the generator, for later revocation."""
from alembic import op

revision='0005_message_context'
down_revision='0004_usage_correlation'
branch_labels=None
depends_on=None

def upgrade():
    op.execute("ALTER TABLE messages ADD COLUMN context_source_ids json NOT NULL DEFAULT '[]'::json")
    op.execute('ALTER TABLE messages ALTER COLUMN context_source_ids DROP DEFAULT')

def downgrade():
    op.execute('ALTER TABLE messages DROP COLUMN context_source_ids')
