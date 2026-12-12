import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]


class ProductApiContractTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "contracts.db"
        self.env = os.environ.copy()
        self.env.update(
            {
                "DATABASE_URL": f"sqlite:///{database_path.as_posix()}",
                "CAREERTWIN_JWT_SECRET": secrets.token_urlsafe(48),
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

    def test_profile_overview_and_roadmap_expose_no_model_predictions(self):
        script = """
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.api.routes import path_optimizer, router
from app.core.knowledge_graph import ckg_engine
from app.ingestion.github_portfolio import GitHubPortfolioError

app = FastAPI()
app.include_router(router)
client = TestClient(app)
profile = {
    "college_tier": 2,
    "cgpa": 8.0,
    "dsa_problems": 100,
    "github_repos": 3,
    "github_commits": 100,
    "internships": 0,
    "project_complexity": 4.0,
    "skills": [],
}
roadmap = {
    "completed_skill_count": 1,
    "target_skill_count": 3,
    "milestones": [{"milestone_id": "java"}],
}
with patch.object(path_optimizer, "optimize_roadmap", return_value=roadmap) as optimize:
    response = client.post("/api/twin/optimize-path", json={
        "profile": profile,
        "target_role": "Backend Engineer",
        "timeline_months": 3,
        "daily_hours": 2,
        "completed_milestone_ids": ["java"],
    })
assert response.status_code == 200, response.text
assert response.json()["roadmap"] == roadmap
optimize.assert_called_once_with(
    profile=profile,
    target_role="Backend Engineer",
    timeline_months=3,
    daily_hours=2.0,
    completed_milestone_ids=["java"],
)
assert client.post("/api/twin/update-milestone", json={}).status_code == 404
assert not any("score" in key for key in response.json()["roadmap"])
overview_response = client.post("/api/twin/profile-overview", json=profile)
assert overview_response.status_code == 200, overview_response.text
overview = overview_response.json()
assert "predictions" not in overview
assert overview["role_skill_coverage"]
backend_role = next(
    role for role in overview["role_skill_coverage"]
    if role["title"] == "Backend Systems Engineer"
)
assert backend_role["matched_skill_count"] + len(backend_role["missing_skill_ids"]) == backend_role["required_skill_count"]
assert client.post("/api/twin/simulate", json=profile).status_code == 404
assert client.post("/api/twin/explain", json=profile).status_code == 404
assert client.get("/api/analytics/market-intelligence").status_code == 404
roles_response = client.get("/api/roles")
assert roles_response.status_code == 200
assert all(
    "base_salary_min" not in role and "base_salary_max" not in role
    for role in roles_response.json()["roles"]
)
unknown_role_response = client.post("/api/twin/optimize-path", json={
    "profile": profile,
    "target_role": "Unconfigured test role",
})
assert unknown_role_response.status_code == 404, unknown_role_response.text
assert "No skill requirements" in unknown_role_response.json()["detail"]

github_data = {
    "status": "success",
    "username": "octocat",
    "profile_url": "https://github.com/octocat",
    "repositories_returned": 1,
    "repository_limit": 100,
    "repositories": [],
}
with patch(
    "app.api.routes.fetch_public_github_repositories",
    return_value=github_data,
) as fetch_github:
    github_response = client.get(
        "/api/portfolio/github", params={"username": "octocat"}
    )
assert github_response.status_code == 200, github_response.text
assert github_response.json() == github_data
assert github_response.headers["cache-control"] == "public, max-age=300"
fetch_github.assert_called_once_with("octocat")
invalid_github_username = client.get(
    "/api/portfolio/github", params={"username": "two--hyphens"}
)
assert invalid_github_username.status_code == 422
with patch(
    "app.api.routes.fetch_public_github_repositories",
    side_effect=GitHubPortfolioError("Rate limit reached.", 429),
):
    limited_github_response = client.get(
        "/api/portfolio/github", params={"username": "octocat"}
    )
assert limited_github_response.status_code == 429

target_skill = next(
    skill_id for skill_id in ckg_engine.graph
    if ckg_engine.graph.in_degree(skill_id) > 0
)
with patch.object(path_optimizer, "get_role_target_skills", return_value=[target_skill]):
    actual = path_optimizer.optimize_roadmap(
        profile={"skills": []},
        target_role="Test role",
        timeline_months=12,
        daily_hours=10,
    )
milestone_ids = [item["milestone_id"] for item in actual["milestones"]]
milestone_positions = {skill_id: index for index, skill_id in enumerate(milestone_ids)}
assert set(ckg_engine.get_all_ancestors(target_skill)).issubset(milestone_positions)
for prerequisite, skill_id in ckg_engine.graph.edges:
    if prerequisite in milestone_positions and skill_id in milestone_positions:
        assert milestone_positions[prerequisite] < milestone_positions[skill_id]
assert not {"dsa_target_150", "capstone_portfolio"} & set(milestone_ids)
assert not any("score" in key for key in actual)

with patch.object(path_optimizer, "get_role_target_skills", return_value=[target_skill]):
    reported = path_optimizer.optimize_roadmap(
        profile={"skills": []},
        target_role="Test role",
        timeline_months=12,
        daily_hours=10,
        completed_milestone_ids=[target_skill],
    )
assert reported["completed_skill_count"] == 1
assert reported["milestones"] == []
"""
        subprocess.run(
            [sys.executable, "-c", script],
            cwd=BACKEND_DIR,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )

    def test_resume_endpoints_enforce_text_and_pdf_limits(self):
        script = """
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.api.routes import router
from app.core.profile_parser import MAX_RESUME_TEXT_CHARACTERS
from app.core.profile_parser import profile_parser

app = FastAPI()
app.include_router(router)
client = TestClient(app)
too_long_text = "x" * (MAX_RESUME_TEXT_CHARACTERS + 1)
response = client.post("/api/twin/parse-resume-text", json={"text": too_long_text})
assert response.status_code == 422, response.text

too_many_skills = {
    "college_tier": 2,
    "cgpa": 8.0,
    "skills": ["skill"] * 101,
}
response = client.post("/api/twin/profile-overview", json=too_many_skills)
assert response.status_code == 422, response.text

oversized_pdf = b"%PDF-" + b"x" * (5 * 1024 * 1024)
response = client.post(
    "/api/twin/upload-resume-pdf",
    files={"file": ("resume.pdf", oversized_pdf, "application/pdf")},
)
assert response.status_code == 413, response.text

response = client.post(
    "/api/twin/upload-resume-pdf",
    files={"file": ("resume.pdf", b"not a PDF", "application/pdf")},
)
assert response.status_code == 400, response.text

too_many_pages = Mock()
too_many_pages.pages = [None] * 51
with patch("app.core.profile_parser.PdfReader", return_value=too_many_pages):
    response = client.post(
        "/api/twin/upload-resume-pdf",
        files={"file": ("resume.pdf", b"%PDF-mock", "application/pdf")},
    )
assert response.status_code == 400, response.text
assert "50-page limit" in response.json()["detail"]

oversized_extracted_text = Mock()
oversized_extracted_text.extract_text.return_value = "x" * (MAX_RESUME_TEXT_CHARACTERS + 1)
one_page = Mock()
one_page.extract_text = oversized_extracted_text.extract_text
mock_reader = Mock()
mock_reader.pages = [one_page]
with patch("app.core.profile_parser.PdfReader", return_value=mock_reader):
    response = client.post(
        "/api/twin/upload-resume-pdf",
        files={"file": ("resume.pdf", b"%PDF-mock", "application/pdf")},
    )
assert response.status_code == 400, response.text
assert "50,000-character limit" in response.json()["detail"]

with patch.object(profile_parser, "parse_pdf_bytes", return_value="sample resume text"):
    with patch.object(profile_parser, "parse_text_profile", return_value={"skills": []}):
        response = client.post(
            "/api/twin/upload-resume-pdf",
            files={"file": ("resume.pdf", b"%PDF-test", "application/pdf")},
        )
assert response.status_code == 200, response.text
assert response.json()["extracted_profile"] == {"skills": []}

with patch.object(profile_parser, "parse_pdf_bytes", side_effect=ValueError("Invalid PDF file format.")):
    response = client.post(
        "/api/twin/upload-resume-pdf",
        files={"file": ("resume.pdf", b"%PDF-invalid", "application/pdf")},
    )
assert response.status_code == 400, response.text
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
