"""Store manager-verified outcomes and immutable feature snapshots for ML retraining.

Revision ID: 0002_verified_training_outcomes
Revises: 0001_initial_schema
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_verified_training_outcomes"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("training_impacts", sa.Column("proposed_level", sa.Integer(), nullable=True))
    op.add_column("training_impacts", sa.Column("predicted_gain", sa.Float(), nullable=True))
    op.add_column("training_impacts", sa.Column("verified_level", sa.Integer(), nullable=True))
    op.add_column("training_impacts", sa.Column("verified_at", sa.Date(), nullable=True))
    op.add_column("training_impacts", sa.Column("feature_current_level", sa.Float(), nullable=True))
    op.add_column("training_impacts", sa.Column("feature_gap", sa.Float(), nullable=True))
    op.add_column("training_impacts", sa.Column("feature_course_level", sa.Float(), nullable=True))
    op.add_column("training_impacts", sa.Column("feature_duration_hours", sa.Float(), nullable=True))
    op.add_column("training_impacts", sa.Column("feature_cost", sa.Float(), nullable=True))


def downgrade() -> None:
    for column in ("feature_cost", "feature_duration_hours", "feature_course_level", "feature_gap", "feature_current_level", "verified_at", "verified_level", "predicted_gain", "proposed_level"):
        op.drop_column("training_impacts", column)
