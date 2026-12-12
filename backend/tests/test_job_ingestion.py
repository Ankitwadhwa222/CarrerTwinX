import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]


class JobIngestionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "job-ingestion.db"
        self.env = os.environ.copy()
        self.env.update(
            {
                "DATABASE_URL": f"sqlite:///{database_path.as_posix()}",
                "CAREERTWIN_JWT_SECRET": secrets.token_urlsafe(48),
                "ADZUNA_APP_ID": "",
                "ADZUNA_APP_KEY": "",
                "GEOAPIFY_API_KEY": "test-key",
            }
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "alembic.ini",
                "upgrade",
                "head",
            ],
            cwd=BACKEND_DIR,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_ingestion_is_idempotent_status_checked_and_visible_through_api(self):
        script = """
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.api.routes import router
from app.ingestion.jobicy import JobicyIngestion, JobicyRateLimitError
from app.core.database import get_database_connection

class FakeJobicyClient:
    def __init__(self):
        self.fail = False
        self.page_calls = 0
        self.status_calls = []
        self.jobs = [
            {
                "id": 101,
                "url": "https://jobicy.com/jobs/101-backend-engineer",
                "jobTitle": "Backend Engineer",
                "companyName": "Example Co",
                "jobGeo": "Remote - India",
                "jobType": ["Full-Time"],
                "jobIndustry": ["Software Engineering"],
                "pubDate": "2026-01-01T00:00:00+00:00",
                "jobExcerpt": "Build APIs.",
            },
            {
                "id": 102,
                "url": "https://jobicy.com/jobs/102-closed-engineer",
                "jobTitle": "Closed Engineer",
                "companyName": "Closed Co",
                "jobGeo": "Australia, " * 40,
                "jobType": [],
                "jobIndustry": [],
            },
            {
                "id": 103,
                "url": "https://jobicy.com/jobs/103-unknown-engineer",
                "jobTitle": "Unknown Engineer",
                "companyName": "Unknown Co",
            },
            {
                "id": 104,
                "url": "https://jobicy.com/jobs/104-expired-feed",
                "jobTitle": "Expired Feed Listing",
                "companyName": "Expired Co",
                "jobGeo": "Anywhere",
            },
        ]
        self.expired_feed_listing_closed = False

    def fetch_page(self, region, industry, cursor, count):
        self.page_calls += 1
        if self.fail:
            raise RuntimeError("mock source failure")
        return {
            "jobs": self.jobs,
            "next_cursor": None,
            "last_update": "2026-01-01T00:00:00+00:00",
        }

    def get_statuses(self, job_ids):
        self.status_calls.append(job_ids)
        statuses = {"101": "active", "102": "closed", "103": "unknown"}
        statuses["104"] = "closed" if self.expired_feed_listing_closed else "active"
        return statuses

client = FakeJobicyClient()
first = JobicyIngestion(client=client, min_interval_seconds=0).ingest()
assert first["rows_inserted"] == 4, first
assert first["rows_status_checked"] == 4, first
assert first["rows_closed"] == 1, first
connection = get_database_connection()
location = connection.execute(
    "SELECT location FROM job_postings WHERE provider = ? AND source_job_id = ?",
    ("jobicy", "103"),
).fetchone()
multiple_locations = connection.execute(
    "SELECT location FROM job_postings WHERE provider = ? AND source_job_id = ?",
    ("jobicy", "102"),
).fetchone()
connection.close()
assert location["location"] == "Location not listed", location
assert multiple_locations["location"] == "Multiple locations", multiple_locations
client.jobs = client.jobs[:3]
client.expired_feed_listing_closed = True
second = JobicyIngestion(client=client, min_interval_seconds=0).ingest()
assert second["rows_inserted"] == 0, second
assert second["rows_updated"] == 3, second
assert second["rows_status_checked"] == 4, second
assert second["rows_closed"] == 2, second
assert client.status_calls == [
    ["101", "102", "103", "104"],
    ["101", "102", "103", "104"],
]

try:
    JobicyIngestion(client=client).ingest()
except JobicyRateLimitError:
    pass
else:
    raise AssertionError("Expected the provider polling limit to be enforced")

app = FastAPI()
app.include_router(router)
response = TestClient(app).get("/api/analytics/job-postings")
assert response.status_code == 200, response.text
payload = response.json()
assert payload["data_status"] == "ready", payload
assert payload["count"] == 1, payload
assert payload["jobs"][0]["id"] == "101", payload
assert payload["jobs"][0]["url"].startswith("https://jobicy.com/jobs/"), payload
assert payload["source"]["attribution_required"] is True, payload

search = TestClient(app).get(
    "/api/jobs/search",
    params={
        "q": "backend",
        "location": "Bengaluru",
        "radius_km": 25,
        "days_old": 365,
        "employment_type": "full_time",
    },
)
assert search.status_code == 200, search.text
search_payload = search.json()
assert search_payload["count"] == 1, search_payload
assert search_payload["jobs"][0]["source_provider"] == "jobicy", search_payload
assert search_payload["jobs"][0]["id"] == "101", search_payload
sources = {source["provider"]: source for source in search_payload["sources"]}
assert sources["jobicy"]["radius_search_supported"] is False, sources
assert sources["adzuna"]["status"] == "configuration_required", sources
assert "ADZUNA_APP_ID" in sources["adzuna"]["message"], sources
filtered_search = TestClient(app).get(
    "/api/jobs/search",
    params={
        "q": "backend",
        "location": "Bengaluru",
        "days_old": 365,
        "employment_type": "part_time",
    },
)
assert filtered_search.status_code == 200, filtered_search.text
assert filtered_search.json()["count"] == 0, filtered_search.json()
salary_search = TestClient(app).get(
    "/api/jobs/search",
    params={"q": "backend", "days_old": 365, "minimum_salary": 1000000},
)
assert salary_search.status_code == 200, salary_search.text
salary_payload = salary_search.json()
assert salary_payload["count"] == 0, salary_payload
salary_sources = {source["provider"]: source for source in salary_payload["sources"]}
assert salary_sources["jobicy"]["count"] == 0, salary_sources
assert "currencies and pay periods vary" in salary_sources["jobicy"]["message"], salary_sources

india_only_feed = {
    "data_status": "ready",
    "jobs": [
        {
            "id": "india-remote",
            "title": "India Remote Engineer",
            "company_name": "India Co",
            "excerpt": "",
            "industries": [],
            "location": "Remote - India",
            "published_at": "2026-12-01T10:00:00+00:00",
            "employment_types": ["Full-Time"],
            "url": "https://jobicy.com/jobs/india-remote",
        },
        {
            "id": "japan",
            "title": "Japan Engineer",
            "company_name": "Japan Co",
            "excerpt": "",
            "industries": [],
            "location": "Tokyo, Japan",
            "published_at": "2026-12-01T10:00:00+00:00",
            "employment_types": ["Full-Time"],
            "url": "https://jobicy.com/jobs/japan",
        },
        {
            "id": "anywhere",
            "title": "Global Engineer",
            "company_name": "Global Co",
            "excerpt": "",
            "industries": [],
            "location": "Anywhere",
            "published_at": "2026-12-01T10:00:00+00:00",
            "employment_types": ["Full-Time"],
            "url": "https://jobicy.com/jobs/anywhere",
        },
    ],
}
with patch("app.api.routes.get_job_postings", return_value=india_only_feed):
    india_only_search = TestClient(app).get("/api/jobs/search", params={"days_old": 365})
assert india_only_search.status_code == 200, india_only_search.text
india_only_payload = india_only_search.json()
assert india_only_payload["count"] == 1, india_only_payload
assert india_only_payload["jobs"][0]["id"] == "india-remote", india_only_payload
assert india_only_payload["filters"]["country_code"] == "in", india_only_payload

geoapify_location = {
    "label": "Pune, Maharashtra, India",
    "location": "Pune",
    "city": "Pune",
    "district": "Pune",
    "state": "Maharashtra",
    "country_code": "in",
}
with patch(
    "app.api.routes.GeoapifyClient.autocomplete",
    return_value=[geoapify_location],
) as autocomplete:
    location_search = TestClient(app).get(
        "/api/locations/search",
        params={"q": "Pune"},
    )
assert location_search.status_code == 200, location_search.text
assert location_search.json()["locations"] == [geoapify_location], location_search.json()
autocomplete.assert_called_once_with("Pune")

client.fail = True
try:
    JobicyIngestion(client=client, min_interval_seconds=0).ingest()
except RuntimeError as error:
    assert str(error) == "mock source failure"
else:
    raise AssertionError("Expected the source failure to propagate")

response = TestClient(app).get("/api/analytics/job-postings")
assert response.status_code == 200, response.text
assert response.json()["data_status"] == "degraded", response.json()
assert response.json()["source"]["last_run_error"] == "mock source failure"
with get_database_connection() as connection:
    runs = connection.execute(
        "SELECT status FROM job_ingestion_runs ORDER BY started_at"
    ).fetchall()
    expired = connection.execute(
        "SELECT source_status FROM job_postings WHERE source_job_id = '104'"
    ).fetchone()
assert [row["status"] for row in runs] == ["succeeded", "succeeded", "failed"]
assert expired["source_status"] == "closed"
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

    def test_job_postings_endpoint_reports_missing_phase_two_schema(self):
        script = """
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.routes import router

app = FastAPI()
app.include_router(router)
response = TestClient(app).get("/api/analytics/job-postings")
assert response.status_code == 503, response.text
assert "alembic upgrade head" in response.json()["detail"], response.text
"""
        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "alembic.ini",
                "downgrade",
                "0002_profile_progress",
            ],
            cwd=BACKEND_DIR,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=BACKEND_DIR,
            env=self.env,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
