"""Correlate provider calls with the logical question or evaluation request."""
from alembic import op

revision='0004_usage_correlation'
down_revision='0003_object_cleanup'
branch_labels=None
depends_on=None

def upgrade():
    op.execute('ALTER TABLE usage_events ADD COLUMN request_id varchar(36)')
    op.execute('CREATE INDEX ix_usage_events_request_id ON usage_events (request_id)')

def downgrade():
    op.execute('DROP INDEX ix_usage_events_request_id')
    op.execute('ALTER TABLE usage_events DROP COLUMN request_id')
