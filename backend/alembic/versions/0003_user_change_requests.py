"""Add reviewable user profile change requests.

Revision ID: 0003_user_change_requests
Revises: 0002_verified_training_outcomes
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_user_change_requests"
down_revision = "0002_verified_training_outcomes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_change_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("requested_changes", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
    )
    op.create_index(
        "ix_user_change_requests_user_id",
        "user_change_requests",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_user_change_requests_user_id", table_name="user_change_requests")
    op.drop_table("user_change_requests")
