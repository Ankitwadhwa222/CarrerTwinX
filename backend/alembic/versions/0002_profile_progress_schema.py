"""Add versioned candidate profiles and progress events.

Revision ID: 0002_profile_progress
Revises: 0001_initial_schema
"""
from alembic import op

from app.core.models import CandidateProfile, CandidateProfileSkill, ProgressEvent


revision = "0002_profile_progress"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    CandidateProfile.__table__.create(bind=bind, checkfirst=True)
    CandidateProfileSkill.__table__.create(bind=bind, checkfirst=True)
    ProgressEvent.__table__.create(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    ProgressEvent.__table__.drop(bind=bind, checkfirst=True)
    CandidateProfileSkill.__table__.drop(bind=bind, checkfirst=True)
    CandidateProfile.__table__.drop(bind=bind, checkfirst=True)
