import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]


class AuthFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "auth.db"
        self.env = os.environ.copy()
        self.env.update(
            {
                "DATABASE_URL": f"sqlite:///{database_path.as_posix()}",
                "CAREERTWIN_JWT_SECRET": secrets.token_urlsafe(48),
                "GOOGLE_CLIENT_ID": "test-google-client",
                "GOOGLE_CLIENT_SECRET": "test-google-secret",
                "GOOGLE_REDIRECT_URI": "http://localhost:8000/api/auth/google/callback",
                "GITHUB_CLIENT_ID": "test-github-client",
                "GITHUB_CLIENT_SECRET": "test-github-secret",
                "GITHUB_REDIRECT_URI": "http://localhost:8000/api/auth/github/callback",
                "FRONTEND_URL": "http://localhost:5173",
                "CAREERTWIN_CORS_ORIGINS": "http://localhost:5173",
                "CAREERTWIN_COOKIE_SECURE": "false",
                "CAREERTWIN_COOKIE_SAMESITE": "lax",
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

    def test_auth_uses_csrf_protected_http_only_cookie_sessions(self):
        script = """
from fastapi import FastAPI
from fastapi.testclient import TestClient
import json
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch
from app.api.routes import auth_engine, router
from app.core.auth import get_db

app = FastAPI()
app.include_router(router)
client = TestClient(app, follow_redirects=False)

class MockResponse:
    def __init__(self, data):
        self.data = json.dumps(data).encode()
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return self.data

with patch("urllib.request.urlopen", side_effect=[
    MockResponse({"access_token": "provider-token"}),
    MockResponse({
        "email": "verified@example.test",
        "verified_email": True,
        "name": "Verified User",
    }),
]):
    profile = auth_engine.exchange_google_code(
        "provider-code", "http://localhost:8000/api/auth/google/callback"
    )
assert profile["email"] == "verified@example.test"

with patch("urllib.request.urlopen", side_effect=[
    MockResponse({"access_token": "provider-token"}),
    MockResponse({"email": "unverified@example.test", "verified_email": False}),
]):
    try:
        auth_engine.exchange_google_code(
            "provider-code", "http://localhost:8000/api/auth/google/callback"
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Unverified Google email was accepted")

assert client.post("/api/auth/oauth", json={
    "provider": "google", "email": "victim@example.test", "name": "Attacker"
}).status_code == 404

signup = client.post("/api/auth/signup", headers={"Origin": "http://localhost:5173"}, json={
    "email": "user@example.test", "name": "Example User", "password": "secure-password"
})
assert signup.status_code == 200, signup.text
assert "token" not in signup.json()["data"]
token = client.cookies.get("careertwin_session")
assert auth_engine.decode_jwt_token(token)
assert auth_engine.decode_jwt_token(token + "tampered") is None
csrf_token = signup.json()["data"]["csrf_token"]
assert csrf_token == client.cookies.get("careertwin_csrf")
assert any(
    "careertwin_session=" in header
    and "HttpOnly" in header
    and "Path=/api" in header
    and "SameSite=lax" in header
    for header in signup.headers.get_list("set-cookie")
)
assert any(
    "careertwin_csrf=" in header and "HttpOnly" in header
    for header in signup.headers.get_list("set-cookie")
)
assert signup.headers["cache-control"] == "no-store"

anonymous = TestClient(app)
assert anonymous.post("/api/auth/signup", json={
    "email": "blocked@example.test", "name": "Blocked User", "password": "secure-password"
}).status_code == 403
assert anonymous.get("/api/auth/me?token=" + token).status_code == 401
assert anonymous.get(
    "/api/auth/me", headers={"Authorization": "Bearer " + token}
).status_code == 401
assert anonymous.get("/api/auth/data-export").status_code == 401
me = client.get("/api/auth/me")
assert me.status_code == 200, me.text
assert me.json()["csrf_token"] == csrf_token
assert client.post(
    "/api/auth/save-twin",
    headers={"Origin": "http://localhost:5173"},
    json={"twin_state": {"cgpa": 8.5}},
).status_code == 403
assert client.post(
    "/api/auth/save-twin",
    headers={"Origin": "https://attacker.example", "X-CSRF-Token": csrf_token},
    json={"twin_state": {"cgpa": 8.5}},
).status_code == 403
saved = client.post(
    "/api/auth/save-twin",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={"twin_state": {"cgpa": 8.5, "skills": ["java"]}},
)
assert saved.status_code == 200, saved.text
first_revision = saved.json()["profile_revision"]
assert first_revision["version"] == 1, first_revision
assert first_revision["created"] is True, first_revision

unchanged = client.post(
    "/api/auth/save-twin",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={"twin_state": {"cgpa": 8.5, "skills": ["java"]}},
)
assert unchanged.status_code == 200, unchanged.text
assert unchanged.json()["profile_revision"] == {
    **first_revision,
    "created": False,
}, unchanged.json()

changed = client.post(
    "/api/auth/save-twin",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={"twin_state": {"cgpa": 8.6, "skills": ["java"]}},
)
assert changed.status_code == 200, changed.text
assert changed.json()["profile_revision"]["version"] == 2, changed.json()

invalid_skill = client.post(
    "/api/auth/save-twin",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={"twin_state": {"cgpa": 8.7, "skills": ["unknown-skill"]}},
)
assert invalid_skill.status_code == 422, invalid_skill.text

conn = get_db()
versions = conn.execute(
    "SELECT version FROM candidate_profiles WHERE user_id = ? ORDER BY version",
    (signup.json()["data"]["user"]["id"],),
).fetchall()
assert [row["version"] for row in versions] == [1, 2], versions
revision_skills = conn.execute(
    "SELECT s.skill_id FROM candidate_profile_skills s "
    "JOIN candidate_profiles p ON p.id = s.candidate_profile_id "
    "WHERE p.user_id = ? AND p.version = 2",
    (signup.json()["data"]["user"]["id"],),
).fetchall()
assert [row["skill_id"] for row in revision_skills] == ["java"], revision_skills
conn.close()

assert anonymous.get("/api/auth/progress-events").status_code == 401
assert client.post(
    "/api/auth/progress-events",
    headers={"Origin": "http://localhost:5173"},
    json={
        "milestone_id": "java",
        "milestone_type": "skill",
        "status": "user_reported",
    },
).status_code == 403
reported = client.post(
    "/api/auth/progress-events",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={
        "milestone_id": "java",
        "milestone_type": "skill",
        "status": "user_reported",
        "evidence_text": "Completed Java practice and a project.",
    },
)
assert reported.status_code == 200, reported.text
assert reported.json()["event"]["evidence"]["verification"] == "self_reported"
assert reported.json()["event"]["evidence"]["text"] == "Completed Java practice and a project."
assert reported.json()["event"]["candidate_profile_id"] is not None
withdrawn = client.post(
    "/api/auth/progress-events",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={
        "milestone_id": "java",
        "milestone_type": "skill",
        "status": "withdrawn",
    },
)
assert withdrawn.status_code == 200, withdrawn.text
events = client.get("/api/auth/progress-events")
assert events.status_code == 200, events.text
assert events.headers["cache-control"] == "no-store"
assert [event["status"] for event in events.json()["events"]] == [
    "withdrawn",
    "user_reported",
], events.json()
assert events.json()["events"][1]["candidate_profile_id"] is not None
exported_profile = client.get("/api/auth/data-export")
assert exported_profile.status_code == 200, exported_profile.text
assert exported_profile.headers["cache-control"] == "no-store"
profile_export_data = exported_profile.json()
assert profile_export_data["account"]["email"] == "user@example.test"
assert profile_export_data["account"]["current_profile"]["cgpa"] == 8.6
assert [item["version"] for item in profile_export_data["profile_revisions"]] == [1, 2]
assert profile_export_data["profile_revisions"][1]["skills"][0]["id"] == "java"
assert len(profile_export_data["progress_events"]) == 2
assert any(
    event["evidence"]["text"] == "Completed Java practice and a project."
    for event in profile_export_data["progress_events"]
)
assert "csrf_token" not in profile_export_data
assert "password_hash" not in profile_export_data["account"]

too_long = client.post(
    "/api/auth/progress-events",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
    json={
        "milestone_id": "java",
        "milestone_type": "skill",
        "status": "user_reported",
        "evidence_text": "x" * 501,
    },
)
assert too_long.status_code == 422, too_long.text

delete_report = client.delete(
    "/api/auth/progress-events/" + reported.json()["event"]["id"],
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
)
assert delete_report.status_code == 200, delete_report.text
assert delete_report.headers["cache-control"] == "no-store"
missing_delete = client.delete(
    "/api/auth/progress-events/" + reported.json()["event"]["id"],
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
)
assert missing_delete.status_code == 404, missing_delete.text
assert client.delete(
    "/api/auth/progress-events/not-owned",
    headers={"Origin": "https://attacker.example", "X-CSRF-Token": csrf_token},
).status_code == 403

delete_all = client.delete(
    "/api/auth/progress-events",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
)
assert delete_all.status_code == 200, delete_all.text
assert delete_all.headers["cache-control"] == "no-store"
assert delete_all.json()["deleted_count"] >= 1
assert client.get("/api/auth/progress-events").json()["events"] == []

other_client = TestClient(app)
other_signup = other_client.post(
    "/api/auth/signup",
    headers={"Origin": "http://localhost:5173"},
    json={
        "email": "other@example.test",
        "name": "Other User",
        "password": "secure-password",
    },
)
assert other_signup.status_code == 200, other_signup.text
assert other_client.get("/api/auth/progress-events").json()["events"] == []

assert anonymous.get("/api/auth/job-applications").status_code == 401
job_application = {
    "source_provider": "jobicy",
    "source_job_id": "job-123",
    "title": "Backend Engineer",
    "company_name": "Example Co",
    "location": "Remote",
    "source_url": "https://jobs.example.test/123",
    "status": "saved",
    "notes": "Review the role requirements",
}
track_headers = {
    "Origin": "http://localhost:5173",
    "X-CSRF-Token": csrf_token,
}
tracked = client.post(
    "/api/auth/job-applications", headers=track_headers, json=job_application
)
assert tracked.status_code == 201, tracked.text
tracked_application = tracked.json()["application"]
assert tracked_application["status"] == "saved"
assert tracked_application["applied_at"] is None
assert tracked.headers["cache-control"] == "no-store"
assert client.get("/api/auth/job-applications").json()["applications"] == [
    tracked_application
]
duplicate = client.post(
    "/api/auth/job-applications", headers=track_headers, json=job_application
)
assert duplicate.status_code == 409, duplicate.text
assert client.post(
    "/api/auth/job-applications",
    headers={"Origin": "http://localhost:5173"},
    json=job_application,
).status_code == 403
invalid_job_url = client.post(
    "/api/auth/job-applications",
    headers=track_headers,
    json={**job_application, "source_url": "javascript:alert(1)"},
)
assert invalid_job_url.status_code == 422, invalid_job_url.text
updated_application = client.patch(
    "/api/auth/job-applications/" + tracked_application["id"],
    headers=track_headers,
    json={"status": "applied", "notes": "Application submitted"},
)
assert updated_application.status_code == 200, updated_application.text
assert updated_application.json()["application"]["status"] == "applied"
assert updated_application.json()["application"]["applied_at"] is not None
assert updated_application.json()["application"]["notes"] == "Application submitted"
exported_applications = client.get("/api/auth/data-export").json()["job_applications"]
assert len(exported_applications) == 1
assert exported_applications[0]["notes"] == "Application submitted"
assert other_client.get("/api/auth/job-applications").json()["applications"] == []
other_export = other_client.get("/api/auth/data-export")
assert other_export.status_code == 200, other_export.text
assert other_export.json()["account"]["email"] == "other@example.test"
assert other_export.json()["profile_revisions"] == []
assert other_export.json()["progress_events"] == []
assert other_export.json()["job_applications"] == []
foreign_update = other_client.patch(
    "/api/auth/job-applications/" + tracked_application["id"],
    headers={
        "Origin": "http://localhost:5173",
        "X-CSRF-Token": other_signup.json()["data"]["csrf_token"],
    },
    json={"status": "offer"},
)
assert foreign_update.status_code == 404, foreign_update.text
foreign_delete = other_client.delete(
    "/api/auth/job-applications/" + tracked_application["id"],
    headers={
        "Origin": "http://localhost:5173",
        "X-CSRF-Token": other_signup.json()["data"]["csrf_token"],
    },
)
assert foreign_delete.status_code == 404, foreign_delete.text
deleted_application = client.delete(
    "/api/auth/job-applications/" + tracked_application["id"],
    headers=track_headers,
)
assert deleted_application.status_code == 200, deleted_application.text
assert client.get("/api/auth/job-applications").json()["applications"] == []

assert other_client.request(
    "DELETE",
    "/api/auth/account",
    headers={
        "Origin": "http://localhost:5173",
        "X-CSRF-Token": other_signup.json()["data"]["csrf_token"],
    },
    json={"confirmation": "delete"},
).status_code == 422
other_csrf = other_signup.json()["data"]["csrf_token"]
other_headers = {
    "Origin": "http://localhost:5173",
    "X-CSRF-Token": other_csrf,
}
assert other_client.request(
    "DELETE",
    "/api/auth/account",
    headers={"Origin": "http://localhost:5173"},
    json={"confirmation": "DELETE"},
).status_code == 403
other_profile = other_client.post(
    "/api/auth/save-twin",
    headers=other_headers,
    json={"twin_state": {"cgpa": 9.0, "skills": ["java"]}},
)
assert other_profile.status_code == 200, other_profile.text
other_progress = other_client.post(
    "/api/auth/progress-events",
    headers=other_headers,
    json={
        "milestone_id": "java",
        "milestone_type": "skill",
        "status": "user_reported",
        "evidence_text": "Personal project",
    },
)
assert other_progress.status_code == 200, other_progress.text
other_application = other_client.post(
    "/api/auth/job-applications",
    headers=other_headers,
    json={**job_application, "source_job_id": "other-job-456"},
)
assert other_application.status_code == 201, other_application.text
assert client.get("/api/auth/data-export").json()["account"]["email"] == "user@example.test"
other_session_token = other_client.cookies.get("careertwin_session")
deleted_account = other_client.request(
    "DELETE",
    "/api/auth/account",
    headers=other_headers,
    json={"confirmation": "DELETE"},
)
assert deleted_account.status_code == 200, deleted_account.text
assert deleted_account.headers["cache-control"] == "no-store"
assert any(
    "careertwin_session=" in header and "Max-Age=0" in header
    for header in deleted_account.headers.get_list("set-cookie")
), deleted_account.headers.get_list("set-cookie")
assert other_client.get("/api/auth/me").status_code == 401
stale_account_client = TestClient(app)
stale_account_client.cookies.set("careertwin_session", other_session_token)
assert stale_account_client.get("/api/auth/me").status_code == 404
assert stale_account_client.get("/api/auth/data-export").status_code == 404
assert client.get("/api/auth/me").status_code == 200
conn = get_db()
assert conn.execute(
    "SELECT id FROM users WHERE id = ?",
    (other_signup.json()["data"]["user"]["id"],),
).fetchone() is None
assert conn.execute(
    "SELECT id FROM job_applications WHERE user_id = ?",
    (other_signup.json()["data"]["user"]["id"],),
).fetchall() == []
assert conn.execute(
    "SELECT id FROM progress_events WHERE user_id = ?",
    (other_signup.json()["data"]["user"]["id"],),
).fetchall() == []
assert conn.execute(
    "SELECT id FROM candidate_profiles WHERE user_id = ?",
    (other_signup.json()["data"]["user"]["id"],),
).fetchall() == []
conn.close()

assert client.post(
    "/api/auth/logout",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": "invalid"},
).status_code == 403
logout = client.post(
    "/api/auth/logout",
    headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_token},
)
assert logout.status_code == 200, logout.text
assert client.get("/api/auth/me").status_code == 401

start = client.get("/api/auth/google")
assert start.status_code == 307, start.text
state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
assert client.cookies.get("careertwin_oauth_state_google") == state
callback = client.get(
    "/api/auth/google/callback?code=unused&state=wrong-state"
)
assert callback.status_code == 303
redirect = urlsplit(callback.headers["location"])
assert redirect.query == ""
assert parse_qs(redirect.fragment)["auth_error"] == ["oauth_state_invalid"]

start = client.get("/api/auth/google")
state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
with patch("urllib.request.urlopen", side_effect=[
    MockResponse({"access_token": "google-access-token"}),
    MockResponse({
        "email": "oauth-google@example.test",
        "email_verified": True,
        "name": "Google OAuth User",
        "picture": "https://images.example.test/google-user.png",
    }),
]) as google_requests:
    callback = client.get(
        "/api/auth/google/callback?code=valid-google-code&state=" + state
    )
assert callback.status_code == 303
redirect = urlsplit(callback.headers["location"])
assert redirect.query == ""
assert parse_qs(redirect.fragment)["auth_provider"] == ["google"]
assert parse_qs(redirect.fragment)["auth_success"] == ["1"]
assert "auth_token" not in parse_qs(redirect.fragment)
assert google_requests.call_count == 2
assert google_requests.call_args_list[0].args[0].full_url == "https://oauth2.googleapis.com/token"
assert google_requests.call_args_list[1].args[0].full_url == "https://www.googleapis.com/oauth2/v2/userinfo"
assert client.cookies.get("careertwin_oauth_state_google") is None
oauth_me = client.get("/api/auth/me")
assert oauth_me.status_code == 200, oauth_me.text
assert oauth_me.json()["user"]["email"] == "oauth-google@example.test"
assert oauth_me.json()["csrf_token"] == client.cookies.get("careertwin_csrf")

github_start = client.get("/api/auth/github")
assert github_start.status_code == 307, github_start.text
github_state = parse_qs(urlsplit(github_start.headers["location"]).query)["state"][0]
assert client.cookies.get("careertwin_oauth_state_github") == github_state
with patch("urllib.request.urlopen", side_effect=[
    MockResponse({"access_token": "github-access-token"}),
    MockResponse({
        "login": "github-user",
        "name": "GitHub OAuth User",
        "avatar_url": "https://images.example.test/github-user.png",
    }),
    MockResponse([
        {"email": "not-primary@example.test", "verified": True, "primary": False},
        {"email": "oauth-github@example.test", "verified": True, "primary": True},
    ]),
]) as github_requests:
    github_callback = client.get(
        "/api/auth/github/callback?code=valid-github-code&state=" + github_state
    )
assert github_callback.status_code == 303, github_callback.text
github_redirect = urlsplit(github_callback.headers["location"])
assert github_redirect.query == ""
assert parse_qs(github_redirect.fragment)["auth_provider"] == ["github"]
assert parse_qs(github_redirect.fragment)["auth_success"] == ["1"]
assert "auth_token" not in parse_qs(github_redirect.fragment)
assert github_requests.call_count == 3
assert github_requests.call_args_list[0].args[0].full_url == "https://github.com/login/oauth/access_token"
assert github_requests.call_args_list[1].args[0].full_url == "https://api.github.com/user"
assert github_requests.call_args_list[2].args[0].full_url == "https://api.github.com/user/emails"
assert client.cookies.get("careertwin_oauth_state_github") is None
github_me = client.get("/api/auth/me")
assert github_me.status_code == 200, github_me.text
assert github_me.json()["user"]["email"] == "oauth-github@example.test"
assert github_me.json()["csrf_token"] == client.cookies.get("careertwin_csrf")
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


if __name__ == "__main__":
    unittest.main()
