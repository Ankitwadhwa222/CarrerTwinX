from sqlalchemy import (
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(Text)
    salt: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default=text("'local'")
    )
    avatar_url: Mapped[str | None] = mapped_column(Text)
    twin_state: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[float] = mapped_column(Float, nullable=False)


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", "version", name="uq_candidate_profile_user_version"),
    )

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    college_tier: Mapped[int] = mapped_column(Integer, nullable=False)
    cgpa: Mapped[float] = mapped_column(Float, nullable=False)
    dsa_problems: Mapped[int] = mapped_column(Integer, nullable=False)
    github_repos: Mapped[int] = mapped_column(Integer, nullable=False)
    github_commits: Mapped[int] = mapped_column(Integer, nullable=False)
    internships: Mapped[int] = mapped_column(Integer, nullable=False)
    project_complexity: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default=text("'user_input'")
    )
    created_at: Mapped[float] = mapped_column(Float, nullable=False)


class CandidateProfileSkill(Base):
    __tablename__ = "candidate_profile_skills"

    candidate_profile_id: Mapped[str] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), primary_key=True
    )
    skill_id: Mapped[str] = mapped_column(
        ForeignKey("skills.id", ondelete="RESTRICT"), primary_key=True
    )
    acquired_at: Mapped[float | None] = mapped_column(Float)


class ProgressEvent(Base):
    __tablename__ = "progress_events"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="SET NULL"), index=True
    )
    milestone_id: Mapped[str] = mapped_column(String(100), nullable=False)
    milestone_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default=text("'user_reported'")
    )
    evidence_json: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[float] = mapped_column(Float, nullable=False)


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("2")
    )
    hours: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("35")
    )
    demand: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("0.85")
    )
    tier1_weight: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("0.80")
    )
    description: Mapped[str | None] = mapped_column(Text)
    resources_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[float] = mapped_column(Float, nullable=False)


class SkillDependency(Base):
    __tablename__ = "skill_dependencies"

    source: Mapped[str] = mapped_column(String(100), primary_key=True)
    target: Mapped[str] = mapped_column(String(100), primary_key=True)


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[float] = mapped_column(Float, nullable=False)


class SkillLearningResource(Base):
    __tablename__ = "skill_learning_resources"

    skill_id: Mapped[str] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )
    resource_id: Mapped[str] = mapped_column(
        ForeignKey("learning_resources.id", ondelete="CASCADE"), primary_key=True
    )
    catalog_origin: Mapped[str] = mapped_column(String(50), nullable=False)
    linked_at: Mapped[float] = mapped_column(Float, nullable=False)


class CareerRole(Base):
    __tablename__ = "career_roles"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    base_salary_min: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("8.0")
    )
    base_salary_max: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("28.0")
    )
    required_skills_json: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[float] = mapped_column(Float, nullable=False)


class MarketTrend(Base):
    __tablename__ = "market_trends"

    skill_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    growth_rate: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("15.0")
    )
    avg_salary_lpa: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("16.5")
    )
    postings_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("12000")
    )
    top_companies_json: Mapped[str | None] = mapped_column(Text)


class JobIngestionRun(Base):
    __tablename__ = "job_ingestion_runs"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    source_api_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_docs_url: Mapped[str] = mapped_column(Text, nullable=False)
    attribution_required: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("true")
    )
    query_json: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[float] = mapped_column(Float, nullable=False)
    completed_at: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    rows_received: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    rows_inserted: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    rows_updated: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    rows_status_checked: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    rows_closed: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    error_message: Mapped[str | None] = mapped_column(Text)


class JobPosting(Base):
    __tablename__ = "job_postings"
    __table_args__ = (
        UniqueConstraint("provider", "source_job_id", name="uq_job_posting_provider_id"),
        Index("ix_job_postings_status_published", "source_status", "published_at"),
    )

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    source_job_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    industry_filter: Mapped[str] = mapped_column(String(100), nullable=False)
    job_level: Mapped[str | None] = mapped_column(String(100))
    employment_types_json: Mapped[str] = mapped_column(Text, nullable=False)
    industries_json: Mapped[str] = mapped_column(Text, nullable=False)
    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)
    salary_currency: Mapped[str | None] = mapped_column(String(10))
    salary_period: Mapped[str | None] = mapped_column(String(50))
    excerpt: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[str | None] = mapped_column(String(64))
    source_status: Mapped[str] = mapped_column(String(20), nullable=False)
    source_status_checked_at: Mapped[float] = mapped_column(Float, nullable=False)
    retrieved_at: Mapped[float] = mapped_column(Float, nullable=False)
    last_seen_at: Mapped[float] = mapped_column(Float, nullable=False)
    ingestion_run_id: Mapped[str | None] = mapped_column(
        ForeignKey("job_ingestion_runs.id", ondelete="SET NULL")
    )


class JobApplication(Base):
    __tablename__ = "job_applications"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "source_provider",
            "source_job_id",
            name="uq_job_application_user_source",
        ),
        Index("ix_job_applications_user_status", "user_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    source_provider: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default=text("'manual'")
    )
    source_job_id: Mapped[str | None] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255))
    source_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'saved'")
    )
    applied_at: Mapped[float | None] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[float] = mapped_column(Float, nullable=False)
    updated_at: Mapped[float] = mapped_column(Float, nullable=False)
