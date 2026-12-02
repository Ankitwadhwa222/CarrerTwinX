"""Normalize existing skill learning links into a searchable catalog.

Revision ID: 0004_learning_resource_catalog
Revises: 0003_job_postings_ingestion
"""
import time

from alembic import op
from sqlalchemy import insert, select

from app.core.learning_resources import resource_records_for_skill
from app.core.models import LearningResource, Skill, SkillLearningResource


revision = "0004_learning_resource_catalog"
down_revision = "0003_job_postings_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    LearningResource.__table__.create(bind=bind, checkfirst=True)
    SkillLearningResource.__table__.create(bind=bind, checkfirst=True)
    linked_at = time.time()

    skills = bind.execute(
        select(Skill.id, Skill.resources_json)
    ).mappings()
    for skill in skills:
        records = resource_records_for_skill(
            skill["id"], skill["resources_json"], catalog_origin="seeded_skill_resource"
        )
        for record in records:
            resource = bind.execute(
                select(LearningResource.id).where(LearningResource.url == record["url"])
            ).first()
            if resource is None:
                bind.execute(
                    insert(LearningResource).values(
                        id=record["id"],
                        title=record["title"],
                        url=record["url"],
                        resource_type=record["resource_type"],
                        source_domain=record["source_domain"],
                        created_at=linked_at,
                    )
                )
            link = bind.execute(
                select(SkillLearningResource.skill_id).where(
                    SkillLearningResource.skill_id == record["skill_id"],
                    SkillLearningResource.resource_id == record["id"],
                )
            ).first()
            if link is None:
                bind.execute(
                    insert(SkillLearningResource).values(
                        skill_id=record["skill_id"],
                        resource_id=record["id"],
                        catalog_origin=record["catalog_origin"],
                        linked_at=linked_at,
                    )
                )


def downgrade() -> None:
    bind = op.get_bind()
    SkillLearningResource.__table__.drop(bind=bind, checkfirst=True)
    LearningResource.__table__.drop(bind=bind, checkfirst=True)
