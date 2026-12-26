"""Rename the rate-limit minute bucket without losing existing counters."""
from alembic import op
from sqlalchemy import Integer
from sqlalchemy.sql import quoted_name

revision = '0006_rate_limit_window_start'
down_revision = '0005_message_context'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('rate_limits', quoted_name('window', True), new_column_name='window_start', existing_type=Integer())


def downgrade():
    op.alter_column('rate_limits', 'window_start', new_column_name=quoted_name('window', True), existing_type=Integer())
