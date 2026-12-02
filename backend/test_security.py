"""
╔══════════════════════════════════════════════════════════════╗
║         CareerTwinX  —  Security Test Suite v1.0            ║
║  Tests: Auth, JWT, SQLi, XSS, CORS, Rate-Limit, Upload, DoS ║
╚══════════════════════════════════════════════════════════════╝

Run with:
    python test_security.py
OR with pytest:
    pip install pytest httpx
    pytest test_security.py -v
"""

import sys
import json
import time
import base64
import hmac
import hashlib

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

try:
    from fastapi.testclient import TestClient
except ImportError:
    print("Install httpx first:  pip install httpx")
    sys.exit(1)

# -- Import the real FastAPI app
sys.path.insert(0, ".")
from main import app

client = TestClient(app, raise_server_exceptions=False)

PASS = "PASS"
FAIL = "FAIL"
WARN = "WARN"

results = []

def record(category, test_name, status, detail=""):
    icon = "OK " if status == PASS else ("ERR" if status == FAIL else "WRN")
    line = f"  [{icon}] [{category}] {test_name}"
    if detail:
        line += f"\n         -> {detail}"
    print(line)
    results.append({"category": category, "test": test_name, "status": status, "detail": detail})

def register_temp_user(suffix="sec"):
    ts = str(int(time.time()))
    email = f"sectest_{suffix}_{ts}@example.com"
    password = "SecureP@ss99!"
    r = client.post("/api/auth/signup", json={"email": email, "name": "Sec Tester", "password": password})
    token = r.json().get("data", {}).get("token", "") if r.status_code == 200 else ""
    return email, password, token

def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ============================================================
#  1. HEALTH / BASELINE
# ============================================================
def test_health():
    section("1. BASELINE -- Health Check")
    r = client.get("/api/health")
    if r.status_code == 200:
        record("Baseline", "API health endpoint reachable", PASS, r.json().get("status", ""))
    else:
        record("Baseline", "API health endpoint reachable", FAIL, f"HTTP {r.status_code}")


# ============================================================
#  2. AUTHENTICATION SECURITY
# ============================================================
def test_auth_security():
    section("2. AUTHENTICATION SECURITY")

    # 2-A: Weak password rejection
    r = client.post("/api/auth/signup", json={"email": "weak@x.com", "name": "A", "password": "123"})
    if r.status_code in (400, 422):
        record("Auth", "Weak password (3 chars) is rejected", PASS, f"HTTP {r.status_code}")
    else:
        record("Auth", "Weak password (3 chars) is rejected", FAIL,
               f"HTTP {r.status_code} -- server accepted a dangerously short password")

    # 2-B: Empty password
    r = client.post("/api/auth/signup", json={"email": "empty@x.com", "name": "A", "password": ""})
    if r.status_code in (400, 422):
        record("Auth", "Empty password is rejected", PASS)
    else:
        record("Auth", "Empty password is rejected", FAIL, f"HTTP {r.status_code}")

    # 2-C: Duplicate registration
    email, pw, _ = register_temp_user("dup")
    r = client.post("/api/auth/signup", json={"email": email, "name": "Dup", "password": pw})
    if r.status_code == 400:
        record("Auth", "Duplicate email registration blocked", PASS)
    else:
        record("Auth", "Duplicate email registration blocked", FAIL,
               f"HTTP {r.status_code} -- duplicate allowed")

    # 2-D: Wrong password login
    email, _, _ = register_temp_user("wrongpw")
    r = client.post("/api/auth/login", json={"email": email, "password": "WrongPassword!"})
    if r.status_code == 401:
        record("Auth", "Wrong password returns 401", PASS)
    else:
        record("Auth", "Wrong password returns 401", FAIL, f"HTTP {r.status_code}")

    # 2-E: User enumeration check
    r1 = client.post("/api/auth/login", json={"email": "ghost@nowhere.com", "password": "anything"})
    r2 = client.post("/api/auth/login", json={"email": email, "password": "badpass"})
    if r1.status_code == 401 and r2.status_code == 401:
        msg1 = r1.json().get("detail", "")
        msg2 = r2.json().get("detail", "")
        if msg1 == msg2:
            record("Auth", "No user enumeration (same error for unknown vs wrong-pw)", PASS)
        else:
            record("Auth", "No user enumeration (same error for unknown vs wrong-pw)", WARN,
                   f"Different messages leak existence: '{msg1}' vs '{msg2}'")
    else:
        record("Auth", "Non-existent user login returns 401", FAIL,
               f"HTTP {r1.status_code} for unknown user")

    # 2-F: Missing fields in signup body
    r = client.post("/api/auth/signup", json={"email": "only@email.com"})
    if r.status_code == 422:
        record("Auth", "Incomplete signup body returns 422", PASS)
    else:
        record("Auth", "Incomplete signup body returns 422", WARN, f"HTTP {r.status_code}")

    # 2-G: Brute-force -- 20 rapid wrong-password attempts
    email, _, _ = register_temp_user("bruteforce")
    blocked = False
    for i in range(20):
        r = client.post("/api/auth/login", json={"email": email, "password": f"wrong{i}"})
        if r.status_code == 429:
            blocked = True
            break
    if blocked:
        record("Auth", "Rate-limiting after repeated login failures (429)", PASS)
    else:
        record("Auth", "Rate-limiting after repeated login failures", FAIL,
               "No 429 after 20 wrong attempts -- brute-force unprotected! Add slowapi or similar.")


# ============================================================
#  3. JWT TOKEN SECURITY
# ============================================================
def test_jwt_security():
    section("3. JWT TOKEN SECURITY")
    import json as _json

    email, pw, token = register_temp_user("jwt")

    # 3-A: Valid token accepted
    r = client.get("/api/auth/me", params={"token": token})
    if r.status_code == 200:
        record("JWT", "Valid JWT accepted on /auth/me", PASS)
    else:
        record("JWT", "Valid JWT accepted on /auth/me", FAIL, f"HTTP {r.status_code}")

    parts = token.split(".")

    # 3-B: Tampered signature
    if len(parts) == 3:
        tampered = parts[0] + "." + parts[1] + ".INVALIDSIGNATURE"
        r = client.get("/api/auth/me", params={"token": tampered})
        if r.status_code == 401:
            record("JWT", "Tampered signature rejected", PASS)
        else:
            record("JWT", "Tampered signature rejected", FAIL,
                   f"HTTP {r.status_code} -- forged token was ACCEPTED!")

    # 3-C: Completely fake token
    r = client.get("/api/auth/me", params={"token": "abc.def.ghi"})
    if r.status_code == 401:
        record("JWT", "Completely fake token rejected", PASS)
    else:
        record("JWT", "Completely fake token rejected", FAIL, f"HTTP {r.status_code}")

    # 3-D: Empty token
    r = client.get("/api/auth/me", params={"token": ""})
    if r.status_code in (401, 422):
        record("JWT", "Empty token rejected", PASS)
    else:
        record("JWT", "Empty token rejected", FAIL, f"HTTP {r.status_code}")

    # 3-E: Algorithm=none attack
    header_none = base64.urlsafe_b64encode(
        _json.dumps({"alg": "none", "typ": "JWT"}).encode()
    ).decode().rstrip("=")
    payload_none = base64.urlsafe_b64encode(
        _json.dumps({"user_id": "hacker_001", "email": "hacker@evil.com",
                     "exp": int(time.time()) + 9999, "iat": int(time.time())}).encode()
    ).decode().rstrip("=")
    alg_none_token = f"{header_none}.{payload_none}."
    r = client.get("/api/auth/me", params={"token": alg_none_token})
    if r.status_code == 401:
        record("JWT", "Algorithm=none attack token rejected", PASS)
    else:
        record("JWT", "Algorithm=none attack token rejected", FAIL,
               f"HTTP {r.status_code} -- CRITICAL: alg=none was accepted!")

    # 3-F: Expired token
    expired_payload = base64.urlsafe_b64encode(
        _json.dumps({"user_id": "expired_usr", "email": "x@x.com",
                     "exp": 1, "iat": 1}).encode()
    ).decode().rstrip("=")
    expired_token = f"{parts[0]}.{expired_payload}.BADSIG"
    r = client.get("/api/auth/me", params={"token": expired_token})
    if r.status_code == 401:
        record("JWT", "Expired token rejected", PASS)
    else:
        record("JWT", "Expired token rejected", FAIL, f"HTTP {r.status_code}")

    # 3-G: Payload privilege-escalation (change user_id, keep original sig)
    try:
        orig_payload = parts[1] + "=" * (-len(parts[1]) % 4)
        orig_data = _json.loads(base64.urlsafe_b64decode(orig_payload.encode()).decode())
        orig_data["user_id"] = "admin"
        tampered_p = base64.urlsafe_b64encode(
            _json.dumps(orig_data).encode()
        ).decode().rstrip("=")
        tampered_tok = f"{parts[0]}.{tampered_p}.{parts[2]}"
        r = client.get("/api/auth/me", params={"token": tampered_tok})
        if r.status_code == 401:
            record("JWT", "Payload privilege-escalation attempt rejected", PASS)
        else:
            record("JWT", "Payload privilege-escalation attempt rejected", FAIL,
                   f"HTTP {r.status_code} -- CRITICAL: escalated user_id was accepted!")
    except Exception as e:
        record("JWT", "Payload privilege-escalation attempt", WARN, str(e))


# ============================================================
#  4. INJECTION ATTACKS (SQLi & XSS)
# ============================================================
def test_injection():
    section("4. INJECTION ATTACKS (SQLi & XSS)")

    SQL_PAYLOADS = [
        "' OR '1'='1",
        "'; DROP TABLE users; --",
        "' UNION SELECT 1,2,3 --",
        "admin'--",
    ]
    XSS_PAYLOADS = [
        "<script>alert('xss')</script>",
        "javascript:alert(1)",
        "<img src=x onerror=alert(1)>",
        "<svg onload=alert(1)>",
    ]

    # SQLi in login email
    for payload in SQL_PAYLOADS:
        r = client.post("/api/auth/login", json={"email": payload, "password": "anything"})
        if r.status_code in (400, 401, 422):
            record("SQLi", f"Login SQLi blocked: {payload[:35]}", PASS)
        elif r.status_code == 200:
            record("SQLi", f"Login SQLi BYPASSED: {payload[:35]}", FAIL,
                   "CRITICAL -- SQL injection may have bypassed authentication!")
        else:
            record("SQLi", f"Login SQLi unexpected: {payload[:35]}", WARN, f"HTTP {r.status_code}")

    # SQLi in GET skills search
    for payload in SQL_PAYLOADS[:2]:
        r = client.get("/api/skills", params={"q": payload})
        if r.status_code == 200:
            record("SQLi", f"Skills search SQLi -- returned 200 (verify parameterized): {payload[:30]}", WARN)
        elif r.status_code in (400, 422):
            record("SQLi", f"Skills search SQLi rejected: {payload[:30]}", PASS)
        else:
            record("SQLi", f"Skills search SQLi: {payload[:30]}", WARN, f"HTTP {r.status_code}")

    # XSS in resume text (check if payload reflected raw)
    for payload in XSS_PAYLOADS[:3]:
        r = client.post("/api/twin/parse-resume-text", json={"text": payload})
        if r.status_code == 200 and payload in r.text:
            record("XSS", f"Resume XSS payload reflected unescaped", WARN,
                   f"Ensure frontend escapes output: {payload[:40]}")
        elif r.status_code == 200:
            record("XSS", f"Resume XSS payload not reflected raw: {payload[:30]}", PASS)
        else:
            record("XSS", f"Resume XSS: {payload[:30]}", WARN, f"HTTP {r.status_code}")

    # XSS in custom skill label
    for payload in XSS_PAYLOADS[:2]:
        ts = int(time.time())
        r = client.post("/api/skills", json={
            "id": f"xss_skill_{ts}", "label": payload, "category": "Test"
        })
        status = WARN if r.status_code == 200 else PASS
        record("XSS", f"Skill label XSS stored/sanitize on render: {payload[:30]}", status,
               f"HTTP {r.status_code}")


# ============================================================
#  5. CORS HEADERS
# ============================================================
def test_cors():
    section("5. CORS HEADERS")

    r = client.options("/api/health", headers={
        "Origin": "https://evil.com",
        "Access-Control-Request-Method": "POST"
    })
    acao = r.headers.get("access-control-allow-origin", "")
    acac = r.headers.get("access-control-allow-credentials", "")

    if acao == "*":
        record("CORS", "Wildcard CORS (allow_origins=['*'])", WARN,
               "Fine for public API. Restrict to your frontend origin in production.")
    elif acao == "https://evil.com":
        record("CORS", "Evil origin reflected in CORS header", FAIL,
               "CRITICAL -- any origin accepted")
    else:
        record("CORS", f"CORS origin: '{acao or '(none)'}'", PASS)

    if acac.lower() == "true" and acao == "*":
        record("CORS", "credentials=true with wildcard origin -- INVALID combo", FAIL)
    else:
        record("CORS", "No dangerous credentials+wildcard combo", PASS)


# ============================================================
#  6. HTTP SECURITY HEADERS AUDIT
# ============================================================
def test_security_headers():
    section("6. HTTP SECURITY HEADERS AUDIT")

    r = client.get("/api/health")
    headers = {k.lower(): v for k, v in r.headers.items()}

    missing_headers = [
        "x-content-type-options",
        "x-frame-options",
        "strict-transport-security",
        "content-security-policy",
        "referrer-policy",
        "permissions-policy",
    ]
    for h in missing_headers:
        val = headers.get(h)
        if val:
            record("Headers", f"Present: {h}: '{val}'", PASS)
        else:
            record("Headers", f"Missing security header: {h}", WARN,
                   "Add via FastAPI middleware or reverse proxy (nginx)")


# ============================================================
#  7. INPUT VALIDATION & DoS
# ============================================================
def test_input_validation():
    section("7. INPUT VALIDATION & DoS PROTECTION")

    # 7-A: 1 MB payload
    r = client.post("/api/twin/parse-resume-text", json={"text": "A" * (1024 * 1024)})
    if r.status_code in (400, 413, 422):
        record("DoS", "1 MB resume text payload rejected", PASS)
    else:
        record("DoS", "1 MB resume text payload accepted", WARN,
               f"HTTP {r.status_code} -- add request body size limit")

    # 7-B: Out-of-range numerics
    r = client.post("/api/twin/profile-overview", json={
        "college_tier": -5, "cgpa": 99.9, "dsa_problems": -100,
        "github_repos": 0, "github_commits": 0, "internships": 0,
        "project_complexity": 0, "skills": []
    })
    if r.status_code == 422:
        record("Validation", "Out-of-range numeric fields rejected by Pydantic", PASS)
    else:
        record("Validation", "Out-of-range numeric fields", WARN, f"HTTP {r.status_code}")

    # 7-C: Malformed JSON
    r = client.post("/api/auth/login", content=b"{not valid json!!!}",
                    headers={"Content-Type": "application/json"})
    if r.status_code == 422:
        record("Validation", "Malformed JSON body returns 422", PASS)
    else:
        record("Validation", "Malformed JSON body", WARN, f"HTTP {r.status_code}")

    # 7-D: 5000-char email
    r = client.post("/api/auth/signup", json={
        "email": "a" * 5000 + "@test.com", "name": "Test", "password": "Secure@123"
    })
    if r.status_code in (400, 422):
        record("Validation", "5000-char email rejected", PASS)
    else:
        record("Validation", "5000-char email accepted", WARN,
               f"HTTP {r.status_code} -- add max length validation on email")

    # 7-E: Null bytes in fields
    r = client.post("/api/auth/signup", json={
        "email": "null\x00byte@test.com", "name": "Test\x00User", "password": "Secure@123"
    })
    if r.status_code in (400, 422):
        record("Validation", "Null-byte in fields rejected", PASS)
    else:
        record("Validation", "Null-byte in fields accepted", WARN,
               f"HTTP {r.status_code} -- null bytes can truncate strings in some DBs")


# ============================================================
#  8. FILE UPLOAD SECURITY
# ============================================================
def test_file_upload():
    section("8. FILE UPLOAD SECURITY")

    # 8-A: Non-PDF (.exe) rejected
    r = client.post("/api/twin/upload-resume-pdf",
                    files={"file": ("malware.exe", b"MZ\x90\x00" * 100, "application/octet-stream")})
    if r.status_code == 400:
        record("Upload", "Non-PDF file (.exe) rejected", PASS)
    else:
        record("Upload", "Non-PDF file (.exe) rejected", FAIL, f"HTTP {r.status_code}")

    # 8-B: HTML file with .pdf extension (MIME spoofing)
    r = client.post("/api/twin/upload-resume-pdf",
                    files={"file": ("resume.pdf", b"<html><script>alert(1)</script>", "text/html")})
    if r.status_code == 400:
        record("Upload", "HTML spoofed as .pdf rejected", PASS)
    else:
        record("Upload", "HTML spoofed as .pdf -- check magic bytes too", WARN,
               f"HTTP {r.status_code} -- validate file magic bytes, not just extension")

    # 8-C: Path traversal in filename
    r = client.post("/api/twin/upload-resume-pdf",
                    files={"file": ("../../etc/passwd.pdf", b"%PDF-1.4 fake", "application/pdf")})
    record("Upload", "Path traversal filename (../../etc/passwd.pdf)",
           PASS if r.status_code != 500 else WARN,
           f"HTTP {r.status_code} -- ensure filename is never used for disk writes")

    # 8-D: Empty file
    r = client.post("/api/twin/upload-resume-pdf",
                    files={"file": ("empty.pdf", b"", "application/pdf")})
    record("Upload", "Empty PDF handled gracefully",
           PASS if r.status_code in (400, 500) else WARN,
           f"HTTP {r.status_code}")

    # 8-E: 5 MB file bomb
    r = client.post("/api/twin/upload-resume-pdf",
                    files={"file": ("big.pdf", b"%PDF " + b"A" * (5 * 1024 * 1024), "application/pdf")})
    if r.status_code in (400, 413):
        record("Upload", "5 MB file bomb rejected", PASS)
    else:
        record("Upload", "5 MB file bomb accepted", WARN,
               f"HTTP {r.status_code} -- add max_upload_size limit")


# ============================================================
#  9. OAUTH SECURITY
# ============================================================
def test_oauth_security():
    section("9. OAUTH / SOCIAL AUTH SECURITY")

    # Identity claims are accepted only from the provider's code-exchange flow.
    r = client.post("/api/auth/oauth", json={
        "provider": "google", "email": "attacker@example.com", "name": "Attacker"
    })
    record(
        "OAuth",
        "Client-asserted OAuth identity endpoint is disabled",
        PASS if r.status_code == 404 else WARN,
        f"HTTP {r.status_code}",
    )


# ============================================================
#  10. AUTHORIZATION / IDOR
# ============================================================
def test_access_control():
    section("10. AUTHORIZATION & IDOR")

    email_a, pw_a, token_a = register_temp_user("user_a")
    email_b, pw_b, token_b = register_temp_user("user_b")

    # Save secret state for User A
    client.post("/api/auth/save-twin", json={
        "token": token_a,
        "twin_state": {"cgpa": 9.9, "secret": "top_secret_data_a"}
    })

    # User B reads their own profile -- must NOT contain A's data
    r = client.get("/api/auth/me", params={"token": token_b})
    if r.status_code == 200 and "top_secret_data_a" in str(r.json()):
        record("IDOR", "User B cannot see User A twin state", FAIL, "CRITICAL -- cross-user data leak!")
    else:
        record("IDOR", "User B cannot see User A twin state", PASS)

    # No token on protected endpoint
    r = client.get("/api/auth/me")
    if r.status_code in (401, 422):
        record("IDOR", "Protected endpoint without token returns 401/422", PASS)
    else:
        record("IDOR", "Protected endpoint without token", FAIL, f"HTTP {r.status_code}")

    # save-twin with empty token
    r = client.post("/api/auth/save-twin", json={"token": "", "twin_state": {}})
    if r.status_code == 401:
        record("IDOR", "save-twin with empty token returns 401", PASS)
    else:
        record("IDOR", "save-twin with empty token", WARN, f"HTTP {r.status_code}")


# ============================================================
#  11. INFORMATION DISCLOSURE
# ============================================================
def test_info_disclosure():
    section("11. INFORMATION DISCLOSURE")

    # 11-A: 404 page must not leak stack traces
    r = client.get("/api/this-route-does-not-exist-xyz")
    body = r.text.lower()
    leaks = ["traceback", "file \"", "line ", "sqlalchemy", "psycopg", "sqlite"]
    leaked = [l for l in leaks if l in body]
    if r.status_code == 404 and not leaked:
        record("InfoLeak", "404 has no stack trace / internal paths", PASS)
    elif leaked:
        record("InfoLeak", "404 leaks internal details", WARN,
               f"Found in body: {leaked} -- disable debug mode in production")
    else:
        record("InfoLeak", f"404 returned HTTP {r.status_code}", PASS)

    # 11-B: Server header
    r = client.get("/api/health")
    server_hdr = r.headers.get("server", "")
    if "uvicorn" in server_hdr.lower() or "python" in server_hdr.lower():
        record("InfoLeak", f"Server header exposes technology: '{server_hdr}'", WARN,
               "Set server_header=False in uvicorn or proxy via nginx")
    else:
        record("InfoLeak", f"Server header: '{server_hdr or '(none)'}'", PASS)

    # 11-C: SQL injection error leakage
    r = client.post("/api/auth/login",
                    json={"email": "'; SELECT * FROM users --", "password": "x"})
    body = r.text.lower()
    sql_leaks = ["select", "from users", "syntax error", "psycopg", "sqlite3"]
    leaked = [l for l in sql_leaks if l in body]
    if leaked:
        record("InfoLeak", "Raw SQL error message leaked in response", FAIL,
               f"Found: {leaked} -- use generic error messages")
    else:
        record("InfoLeak", "No raw SQL error leaked in login response", PASS)


# ============================================================
#  12. SIMULATION ENDPOINT ABUSE
# ============================================================
def test_simulation_abuse():
    section("12. PROFILE OVERVIEW ENDPOINT ABUSE")

    # 12-A: 1000-skill list
    r = client.post("/api/twin/profile-overview", json={
        "college_tier": 1, "cgpa": 9.0, "dsa_problems": 500, "github_repos": 10,
        "github_commits": 1000, "internships": 2, "project_complexity": 8.0,
        "skills": [f"skill_{i}" for i in range(1000)]
    })
    record("Abuse", "Overview with 1000 skills list",
           WARN if r.status_code == 200 else PASS,
           f"HTTP {r.status_code} -- consider capping skills list length")

    # 12-B: Roadmap optimizer max params (potential CPU DoS)
    r = client.post("/api/twin/optimize-path", json={
        "profile": {
            "college_tier": 1, "cgpa": 9.9, "dsa_problems": 0, "github_repos": 0,
            "github_commits": 0, "internships": 0, "project_complexity": 1.0, "skills": []
        },
        "target_role": "Backend Systems Engineer",
        "timeline_months": 12, "daily_hours": 10.0
    })
    record("Abuse", "Roadmap optimizer with max timeline+hours",
           PASS if r.status_code == 200 else WARN,
           f"HTTP {r.status_code}")


# ============================================================
#  SUMMARY REPORT
# ============================================================
def print_summary():
    print(f"\n{'='*60}")
    print("  SECURITY TEST SUMMARY")
    print(f"{'='*60}")

    pass_count = sum(1 for r in results if r["status"] == PASS)
    fail_count = sum(1 for r in results if r["status"] == FAIL)
    warn_count = sum(1 for r in results if r["status"] == WARN)
    total = len(results)

    print(f"\n  Total Tests  : {total}")
    print(f"  PASS (OK)    : {pass_count}")
    print(f"  FAIL (ERR)   : {fail_count}")
    print(f"  WARN (WRN)   : {warn_count}")

    if fail_count > 0:
        print(f"\n{'--'*30}")
        print("  CRITICAL FAILURES -- Fix immediately:")
        for r in results:
            if r["status"] == FAIL:
                print(f"    * [{r['category']}] {r['test']}")
                if r["detail"]:
                    print(f"      {r['detail']}")

    if warn_count > 0:
        print(f"\n{'--'*30}")
        print("  WARNINGS -- Harden before production:")
        for r in results:
            if r["status"] == WARN:
                print(f"    * [{r['category']}] {r['test']}")
                if r["detail"]:
                    print(f"      {r['detail']}")

    print(f"\n{'='*60}")
    if fail_count > 0:
        overall = "NEEDS URGENT FIXES"
    elif warn_count > 0:
        overall = "MOSTLY SECURE (review warnings)"
    else:
        overall = "ALL CLEAR"
    print(f"  OVERALL STATUS: {overall}")
    print(f"{'='*60}\n")


# ============================================================
#  ENTRY POINT
# ============================================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("  CareerTwinX -- Security Test Suite v1.0")
    print("  Running against: http://127.0.0.1:8000")
    print("="*60)

    test_health()
    test_auth_security()
    test_jwt_security()
    test_injection()
    test_cors()
    test_security_headers()
    test_input_validation()
    test_file_upload()
    test_oauth_security()
    test_access_control()
    test_info_disclosure()
    test_simulation_abuse()

    print_summary()
