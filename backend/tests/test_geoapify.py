import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from app.ingestion.geoapify import (
    GEOAPIFY_API_URL,
    GeoapifyClient,
    GeoapifySearchError,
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


class GeoapifyClientTests(unittest.TestCase):
    @patch("app.ingestion.geoapify.urlopen")
    def test_autocomplete_requests_india_only_and_filters_response(self, urlopen):
        urlopen.return_value = FakeResponse(
            {
                "results": [
                    {
                        "formatted": "Pune, Maharashtra, India",
                        "city": "Pune",
                        "state_district": "Pune",
                        "state": "Maharashtra",
                        "country_code": "in",
                    },
                    {
                        "formatted": "London, United Kingdom",
                        "city": "London",
                        "country_code": "gb",
                    },
                ]
            }
        )

        locations = GeoapifyClient("test-key").autocomplete("Pune")

        request = urlopen.call_args.args[0]
        self.assertEqual(urlsplit(request.full_url).netloc, "api.geoapify.com")
        self.assertEqual(urlsplit(request.full_url).path, urlsplit(GEOAPIFY_API_URL).path)
        params = parse_qs(urlsplit(request.full_url).query)
        self.assertEqual(params["text"], ["Pune"])
        self.assertEqual(params["filter"], ["countrycode:in"])
        self.assertEqual(params["format"], ["json"])
        self.assertEqual(params["apiKey"], ["test-key"])
        self.assertEqual(
            locations,
            [
                {
                    "label": "Pune, Maharashtra, India",
                    "location": "Pune",
                    "city": "Pune",
                    "district": "Pune",
                    "state": "Maharashtra",
                    "country_code": "in",
                }
            ],
        )

    def test_requires_api_key(self):
        with self.assertRaisesRegex(GeoapifySearchError, "not configured"):
            GeoapifyClient("").autocomplete("Pune")

    def test_rejects_out_of_range_result_limit(self):
        with self.assertRaises(ValueError):
            GeoapifyClient("test-key").autocomplete("Pune", limit=11)


if __name__ == "__main__":
    unittest.main()
