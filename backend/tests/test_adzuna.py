import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from app.ingestion.adzuna import (
    ADZUNA_API_URL,
    AdzunaClient,
    AdzunaSearchError,
    _normalize_job,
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


class AdzunaClientTests(unittest.TestCase):
    @patch("app.ingestion.adzuna.urlopen")
    def test_search_uses_bounded_location_filters_and_normalizes_apply_link(
        self, urlopen
    ):
        urlopen.return_value = FakeResponse(
            {
                "results": [
                    {
                        "id": 123,
                        "title": "Backend Engineer",
                        "company": {"display_name": "Example Co"},
                        "location": {"display_name": "Bengaluru"},
                        "redirect_url": "https://www.adzuna.in/jobs/123",
                        "description": "Build APIs.",
                        "created": "2026-12-01T10:00:00Z",
                        "contract_time": "full_time",
                        "contract_type": "permanent",
                    }
                ]
            }
        )

        jobs = AdzunaClient("test-id", "test-key").search(
            query="backend engineer",
            location="Bengaluru",
            distance_km=25,
            max_days_old=14,
            minimum_salary=500000,
            employment_type="full_time",
            count=20,
        )

        request = urlopen.call_args.args[0]
        self.assertEqual(urlsplit(request.full_url).scheme, "https")
        self.assertEqual(urlsplit(request.full_url).netloc, "api.adzuna.com")
        self.assertEqual(urlsplit(request.full_url).path, urlsplit(ADZUNA_API_URL).path)
        params = parse_qs(urlsplit(request.full_url).query)
        self.assertEqual(params["where"], ["Bengaluru"])
        self.assertEqual(params["distance"], ["25"])
        self.assertEqual(params["what"], ["backend engineer"])
        self.assertEqual(params["max_days_old"], ["14"])
        self.assertEqual(params["salary_min"], ["500000"])
        self.assertEqual(params["full_time"], ["1"])
        self.assertEqual(jobs[0]["source_provider"], "adzuna")
        self.assertEqual(jobs[0]["source_url"], "https://www.adzuna.in/jobs/123")
        self.assertEqual(jobs[0]["company_name"], "Example Co")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 15)

    def test_requires_credentials_and_rejects_unsafe_redirects(self):
        self.assertFalse(AdzunaClient("", "").configured)
        with self.assertRaisesRegex(AdzunaSearchError, "not configured"):
            AdzunaClient("", "").search()

        with self.assertRaisesRegex(AdzunaSearchError, "invalid redirect URL"):
            _normalize_job(
                {
                    "id": 1,
                    "title": "Engineer",
                    "redirect_url": "https://attacker.example/job",
                }
            )

    @patch("app.ingestion.adzuna.urlopen")
    def test_provider_http_errors_are_reported_without_request_credentials(self, urlopen):
        urlopen.side_effect = HTTPError(
            ADZUNA_API_URL, 429, "Too Many Requests", {}, None
        )
        with self.assertRaisesRegex(AdzunaSearchError, "HTTP 429"):
            AdzunaClient("test-id", "test-key").search()


if __name__ == "__main__":
    unittest.main()
