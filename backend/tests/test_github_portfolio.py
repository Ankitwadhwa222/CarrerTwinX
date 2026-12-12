import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from app.ingestion.github_portfolio import (
    GITHUB_API_URL,
    GitHubPortfolioError,
    fetch_public_github_repositories,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size):
        return self.payload[:size]


class GitHubPortfolioTests(unittest.TestCase):
    @patch("app.ingestion.github_portfolio.urlopen")
    def test_fetches_only_public_repository_metadata_without_a_token(self, urlopen):
        urlopen.return_value = FakeResponse(
            [
                {
                    "id": 42,
                    "name": "career-api",
                    "full_name": "candidate/career-api",
                    "html_url": "https://github.com/candidate/career-api",
                    "description": "A Python and FastAPI portfolio project.",
                    "language": "Python",
                    "topics": ["fastapi", "career-tools"],
                    "pushed_at": "2026-12-01T10:00:00Z",
                    "stargazers_count": 3,
                    "fork": False,
                    "archived": False,
                }
            ]
        )

        result = fetch_public_github_repositories("candidate")

        request = urlopen.call_args.args[0]
        self.assertEqual(
            urlsplit(request.full_url).path,
            urlsplit(GITHUB_API_URL.format(username="candidate")).path,
        )
        self.assertEqual(
            parse_qs(urlsplit(request.full_url).query),
            {
                "type": ["owner"],
                "sort": ["pushed"],
                "direction": ["desc"],
                "per_page": ["100"],
                "page": ["1"],
            },
        )
        self.assertEqual(request.get_header("Accept"), "application/vnd.github+json")
        self.assertEqual(request.get_header("X-github-api-version"), "2026-03-10")
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 12)
        self.assertEqual(result["repositories_returned"], 1)
        self.assertEqual(
            result["repositories"][0]["topics"], ["fastapi", "career-tools"]
        )
        self.assertEqual(
            result["profile_url"], "https://github.com/candidate"
        )

    def test_rejects_invalid_usernames_before_making_a_request(self):
        for username in ("../private", "-leading", "trailing-", "two--hyphens", "x" * 40):
            with self.subTest(username=username):
                with patch("app.ingestion.github_portfolio.urlopen") as urlopen:
                    with self.assertRaisesRegex(ValueError, "valid GitHub username"):
                        fetch_public_github_repositories(username)
                    urlopen.assert_not_called()

    @patch("app.ingestion.github_portfolio.urlopen")
    def test_reports_missing_users_and_rate_limits(self, urlopen):
        urlopen.side_effect = HTTPError(GITHUB_API_URL, 404, "Not Found", {}, None)
        with self.assertRaisesRegex(GitHubPortfolioError, "username was not found") as missing:
            fetch_public_github_repositories("missing-user")
        self.assertEqual(missing.exception.status_code, 404)

        urlopen.side_effect = HTTPError(
            GITHUB_API_URL, 403, "rate limit exceeded", {}, None
        )
        with self.assertRaisesRegex(GitHubPortfolioError, "free unauthenticated API limit") as limited:
            fetch_public_github_repositories("popular-user")
        self.assertEqual(limited.exception.status_code, 429)

    @patch("app.ingestion.github_portfolio.urlopen")
    def test_rejects_unsafe_repository_urls(self, urlopen):
        urlopen.return_value = FakeResponse(
            [
                {
                    "id": 1,
                    "name": "unsafe",
                    "full_name": "candidate/unsafe",
                    "html_url": "https://attacker.example/candidate/unsafe",
                    "language": "Python",
                }
            ]
        )
        with self.assertRaisesRegex(GitHubPortfolioError, "unsafe repository URL"):
            fetch_public_github_repositories("candidate")


if __name__ == "__main__":
    unittest.main()
