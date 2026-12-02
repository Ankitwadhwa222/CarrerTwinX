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
auth_engine.exchange_google_code = lambda code, redirect_uri: {
    "email": "oauth@example.test",
    "name": "OAuth User",
    "avatar_url": "",
}
callback = client.get(
    "/api/auth/google/callback?code=valid&state=" + state
)
assert callback.status_code == 303
redirect = urlsplit(callback.headers["location"])
assert redirect.query == ""
assert parse_qs(redirect.fragment)["auth_provider"] == ["google"]
assert parse_qs(redirect.fragment)["auth_success"] == ["1"]
assert "auth_token" not in parse_qs(redirect.fragment)
oauth_me = client.get("/api/auth/me")
assert oauth_me.status_code == 200, oauth_me.text
assert oauth_me.json()["user"]["email"] == "oauth@example.test"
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
