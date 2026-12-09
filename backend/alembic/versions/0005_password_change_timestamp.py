"""Track password changes to invalidate old sessions.

Revision ID: 0005_password_change_timestamp
Revises: 0004_password_reset_requests
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_password_change_timestamp"
down_revision = "0004_password_reset_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_changed_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "password_changed_at")
