"""Add account-scoped saved jobs and application tracking.

Revision ID: 0005_job_applications
Revises: 0004_learning_resource_catalog
"""
from alembic import op

from app.core.models import JobApplication


revision = "0005_job_applications"
down_revision = "0004_learning_resource_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    JobApplication.__table__.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    JobApplication.__table__.drop(bind=op.get_bind(), checkfirst=True)
