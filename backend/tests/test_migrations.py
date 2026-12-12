import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, inspect, text


BACKEND_DIR = Path(__file__).resolve().parents[1]


class InitialMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "existing.db"
        self.database_url = f"sqlite:///{self.database_path.as_posix()}"
        self.engine = create_engine(self.database_url)

        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                """CREATE TABLE users (
                    id VARCHAR(100) PRIMARY KEY,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    password_hash TEXT,
                    salt TEXT,
                    provider VARCHAR(50) NOT NULL DEFAULT 'local',
                    avatar_url TEXT,
                    twin_state TEXT,
                    created_at DOUBLE PRECISION NOT NULL
                )"""
            )
            connection.execute(
                text(
                    "INSERT INTO users (id, email, name, created_at) "
                    "VALUES (:id, :email, :name, :created_at)"
                ),
                {
                    "id": "preserve-me",
                    "email": "existing@example.test",
                    "name": "Existing User",
                    "created_at": 1.0,
                },
            )

    def tearDown(self):
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_upgrade_adds_missing_tables_and_preserves_existing_rows(self):
        env = os.environ.copy()
        env["DATABASE_URL"] = self.database_url
        for revision in ("0001_initial_schema", "head"):
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "alembic",
                    "-c",
                    "alembic.ini",
                    "upgrade",
                    revision,
                ],
                cwd=BACKEND_DIR,
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )

        with self.engine.connect() as connection:
            name = connection.execute(
                text("SELECT name FROM users WHERE id = :id"),
                {"id": "preserve-me"},
            ).scalar_one()
            tables = set(inspect(connection).get_table_names())
            version = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()

        self.assertEqual(name, "Existing User")
        self.assertTrue(
            {
                "skills",
                "skill_dependencies",
                "career_roles",
                "market_trends",
                "candidate_profiles",
                "candidate_profile_skills",
                "progress_events",
                "job_ingestion_runs",
                "job_postings",
                "learning_resources",
                "skill_learning_resources",
                "job_applications",
            }.issubset(tables)
        )
        self.assertEqual(version, "0005_job_applications")
        profile_columns = {
            column["name"] for column in inspect(self.engine).get_columns("candidate_profiles")
        }
        self.assertTrue(
            {"user_id", "version", "college_tier", "cgpa", "created_at"}.issubset(
                profile_columns
            )
        )
        job_columns = {
            column["name"] for column in inspect(self.engine).get_columns("job_postings")
        }
        self.assertTrue(
            {
                "provider",
                "source_job_id",
                "source_url",
                "source_status",
                "industry_filter",
                "published_at",
                "retrieved_at",
            }.issubset(job_columns)
        )


if __name__ == "__main__":
    unittest.main()
