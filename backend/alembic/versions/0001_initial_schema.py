"""Create CareerTwinX tables without replacing existing data.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
from sqlalchemy import inspect

from app.core.models import Base

INITIAL_TABLE_NAMES = (
    "users",
    "skills",
    "skill_dependencies",
    "career_roles",
    "market_trends",
)


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = [Base.metadata.tables[name] for name in INITIAL_TABLE_NAMES]
    for table in tables:
        if inspector.has_table(table.name):
            existing_columns = {
                column["name"] for column in inspector.get_columns(table.name)
            }
            missing_columns = {column.name for column in table.columns} - existing_columns
            if missing_columns:
                missing = ", ".join(sorted(missing_columns))
                raise RuntimeError(
                    f"Existing table '{table.name}' is missing expected columns: {missing}."
                )

    Base.metadata.create_all(bind=bind, tables=tables, checkfirst=True)


def downgrade() -> None:
    # This baseline may describe pre-existing tables, so dropping them risks data loss.
    pass
