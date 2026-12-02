import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, text


BACKEND_DIR = Path(__file__).resolve().parents[1]


class LearningResourceCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "learning-resources.db"
        self.database_url = f"sqlite:///{self.database_path.as_posix()}"
        self.env = os.environ.copy()
        self.env.update(
            {
                "DATABASE_URL": self.database_url,
                "CAREERTWIN_JWT_SECRET": secrets.token_urlsafe(48),
            }
        )
        self._run_alembic("0003_job_postings_ingestion")
        engine = create_engine(self.database_url)
        with engine.begin() as connection:
            connection.execute(
                text(
                    """INSERT INTO skills
                    (id, label, category, difficulty, hours, demand, tier1_weight,
                     description, resources_json, created_at)
                    VALUES
                    (:id, :label, :category, 2, 30, 0.8, 0.8, :description,
                     :resources, 1.0)"""
                ),
                {
                    "id": "python",
                    "label": "Python Programming",
                    "category": "Languages",
                    "description": "Python fundamentals.",
                    "resources": (
                        '[{"title":"Python Official Documentation",'
                        '"url":"https://docs.python.org/3/","type":"docs"},'
                        '{"title":"Python Tutorial","url":"https://example.org/python",'
                        '"type":"course"}]'
                    ),
                },
            )
            connection.execute(
                text(
                    """INSERT INTO skills
                    (id, label, category, difficulty, hours, demand, tier1_weight,
                     description, resources_json, created_at)
                    VALUES
                    (:id, :label, :category, 2, 30, 0.8, 0.8, :description,
                     :resources, 1.0)"""
                ),
                {
                    "id": "fastapi_django",
                    "label": "FastAPI Backend",
                    "category": "Backend",
                    "description": "API fundamentals.",
                    "resources": (
                        '[{"title":"Python Official Documentation",'
                        '"url":"https://docs.python.org/3/","type":"docs"}]'
                    ),
                },
            )
        engine.dispose()
        self._run_alembic("head")

    def tearDown(self):
        self.temp_dir.cleanup()

    def _run_alembic(self, revision):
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
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )

    def test_migration_backfills_deduplicated_source_links_and_api_filters(self):
        script = """
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.routes import router
from app.core.database import get_database_connection

app = FastAPI()
app.include_router(router)
client = TestClient(app)

all_resources = client.get("/api/learning-resources")
assert all_resources.status_code == 200, all_resources.text
payload = all_resources.json()
assert payload["count"] == 3, payload
assert "not stored" in payload["catalog_note"]
python_docs = [item for item in payload["resources"] if item["url"] == "https://docs.python.org/3/"]
assert len(python_docs) == 2, python_docs
assert {item["skill"]["id"] for item in python_docs} == {"python", "fastapi_django"}
assert all(item["source_domain"] == "docs.python.org" for item in python_docs)
assert all(item["catalog_origin"] == "seeded_skill_resource" for item in python_docs)

search = client.get("/api/learning-resources", params={"q": "PYTHON OFFICIAL"})
assert search.status_code == 200, search.text
assert search.json()["count"] == 2, search.json()

filtered = client.get(
    "/api/learning-resources",
    params={"skill_id": "python", "resource_type": "course"},
)
assert filtered.status_code == 200, filtered.text
assert filtered.json()["count"] == 1, filtered.json()
assert filtered.json()["resources"][0]["title"] == "Python Tutorial"

literal_wildcard = client.get("/api/learning-resources", params={"q": "%"})
assert literal_wildcard.status_code == 200, literal_wildcard.text
assert literal_wildcard.json()["count"] == 0, literal_wildcard.json()

with get_database_connection() as connection:
    resource_count = connection.execute(
        "SELECT COUNT(*) AS count FROM learning_resources"
    ).fetchone()["count"]
    link_count = connection.execute(
        "SELECT COUNT(*) AS count FROM skill_learning_resources"
    ).fetchone()["count"]
assert resource_count == 2, resource_count
assert link_count == 3, link_count
"""
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=BACKEND_DIR,
            env=self.env,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_resource_normalization_rejects_non_https_and_malformed_entries(self):
        script = """
from app.core.learning_resources import resource_records_for_skill

for value in (
    '[{"title":"Insecure","url":"http://example.org","type":"docs"}]',
    '[{"title":"Credentials","url":"https://user:pass@example.org","type":"docs"}]',
    '[{"title":"Missing type","url":"https://example.org"}]',
):
    try:
        resource_records_for_skill("skill", value)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Expected invalid metadata to fail: {value}")
"""
        subprocess.run(
            [sys.executable, "-c", script],
            cwd=BACKEND_DIR,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    unittest.main()
