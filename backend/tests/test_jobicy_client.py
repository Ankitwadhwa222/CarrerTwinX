import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from app.ingestion.jobicy import (
    JOBICY_API_URL,
    JOBICY_STATUS_URL,
    JobicyClient,
    JobicyIngestionError,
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


class JobicyClientTests(unittest.TestCase):
    @patch("app.ingestion.jobicy.urlopen")
    def test_fetch_page_uses_documented_filters_and_cursor(self, urlopen):
        urlopen.return_value = FakeResponse(
            {
                "jobs": [{"id": 123}],
                "nextCursor": "next-page",
                "lastUpdate": "2026-01-01T00:00:00+00:00",
            }
        )

        page = JobicyClient().fetch_page(
            region="apac",
            industry="engineering",
            cursor="previous-page",
            count=100,
        )

        request = urlopen.call_args.args[0]
        self.assertEqual(urlsplit(request.full_url).scheme, "https")
        self.assertEqual(urlsplit(request.full_url).netloc, "jobicy.com")
        self.assertEqual(urlsplit(request.full_url).path, urlsplit(JOBICY_API_URL).path)
        self.assertEqual(
            parse_qs(urlsplit(request.full_url).query),
            {
                "geo": ["apac"],
                "industry": ["engineering"],
                "count": ["100"],
                "cursor": ["previous-page"],
            },
        )
        self.assertEqual(page["jobs"], [{"id": 123}])
        self.assertEqual(page["next_cursor"], "next-page")
        self.assertEqual(request.get_header("User-agent"), "CareerTwinX/1.0")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 20)

    @patch("app.ingestion.jobicy.urlopen")
    def test_status_checks_use_batches_and_fail_on_provider_rate_limit(self, urlopen):
        urlopen.return_value = FakeResponse(
            {"jobs": [{"id": 123, "status": "active"}]}
        )
        statuses = JobicyClient().get_statuses(["123"])
        request = urlopen.call_args.args[0]
        self.assertEqual(urlsplit(request.full_url).path, urlsplit(JOBICY_STATUS_URL).path)
        self.assertEqual(parse_qs(urlsplit(request.full_url).query), {"ids": ["123"]})
        self.assertEqual(statuses, {"123": "active"})

        urlopen.side_effect = HTTPError(
            JOBICY_STATUS_URL, 429, "Too Many Requests", {}, None
        )
        with self.assertRaisesRegex(JobicyIngestionError, "HTTP 429"):
            JobicyClient().get_statuses(["123"])


if __name__ == "__main__":
    unittest.main()
