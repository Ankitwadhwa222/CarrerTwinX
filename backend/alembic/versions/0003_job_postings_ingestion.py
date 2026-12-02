"""Add source-attributed job postings and ingestion runs.

Revision ID: 0003_job_postings_ingestion
Revises: 0002_profile_progress
"""
from alembic import op

from app.core.models import JobIngestionRun, JobPosting


revision = "0003_job_postings_ingestion"
down_revision = "0002_profile_progress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    JobIngestionRun.__table__.create(bind=bind, checkfirst=True)
    JobPosting.__table__.create(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    JobPosting.__table__.drop(bind=bind, checkfirst=True)
    JobIngestionRun.__table__.drop(bind=bind, checkfirst=True)
