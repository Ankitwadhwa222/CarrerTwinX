"""
Test Authentication & OAuth Engine
"""
import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from app.core.auth import auth_engine

def test_auth():
    print("--- 1. Testing Registration ---")
    reg = auth_engine.register_user("testuser@college.edu", "Test Student", "securepassword123")
    print(f"Registered user ID: {reg['user']['id']}, Token generated: {reg['token'][:25]}...")
    assert reg['user']['email'] == "testuser@college.edu"

    print("\n--- 2. Testing Login ---")
    login = auth_engine.login_user("testuser@college.edu", "securepassword123")
    print(f"Logged in user: {login['user']['name']}")
    assert login['user']['id'] == reg['user']['id']

    print("\n--- 3. Testing Token Decoding ---")
    decoded = auth_engine.decode_jwt_token(login['token'])
    print(f"Decoded token payload: {decoded}")
    assert decoded['user_id'] == reg['user']['id']

    print("\n--- 4. Testing OAuth Social Login (Google & GitHub) ---")
    oauth_google = auth_engine.oauth_login("google", "googleuser@gmail.com", "Google Dev", "https://avatar.url/g")
    print(f"Google OAuth User: {oauth_google['user']['name']} ({oauth_google['user']['provider']})")
    assert oauth_google['user']['provider'] == "google"

    oauth_github = auth_engine.oauth_login("github", "ghuser@github.com", "GitHub Hacker", "https://avatar.url/gh")
    print(f"GitHub OAuth User: {oauth_github['user']['name']} ({oauth_github['user']['provider']})")
    assert oauth_github['user']['provider'] == "github"

    print("\n--- 5. Testing Twin State Persistence ---")
    sample_twin = {
        "cgpa": 8.8,
        "dsa_problems": 350,
        "skills": ["java", "spring_boot", "docker", "kubernetes"]
    }
    auth_engine.save_user_twin_state(reg['user']['id'], sample_twin)
    reloaded_user = auth_engine.get_user_by_id(reg['user']['id'])
    print(f"Reloaded saved twin state from PostgreSQL: {reloaded_user['twin_state']}")
    assert reloaded_user['twin_state']['dsa_problems'] == 350

    print("\n" + "=" * 50)
    print("✅ AUTHENTICATION & OAUTH ENGINE PASSED ALL TESTS!")
    print("=" * 50)

if __name__ == "__main__":
    test_auth()
