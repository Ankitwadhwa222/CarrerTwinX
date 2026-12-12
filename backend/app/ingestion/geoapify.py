"""India-only place autocomplete through Geoapify."""
import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..core.database import load_env_file


GEOAPIFY_API_URL = "https://api.geoapify.com/v1/geocode/autocomplete"
REQUEST_TIMEOUT_SECONDS = 10
MAX_RESPONSE_BYTES = 1 * 1024 * 1024
MAX_RESULTS = 10


class GeoapifySearchError(RuntimeError):
    """Raised when a configured Geoapify request fails or returns invalid data."""


class GeoapifyClient:
    def __init__(
        self,
        api_key: str | None = None,
        timeout_seconds: int = REQUEST_TIMEOUT_SECONDS,
    ):
        load_env_file()
        self.api_key = (
            api_key if api_key is not None else os.environ.get("GEOAPIFY_API_KEY", "")
        ).strip()
        self.timeout_seconds = timeout_seconds

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def autocomplete(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        if not self.configured:
            raise GeoapifySearchError("Geoapify location search is not configured.")
        if not 1 <= limit <= MAX_RESULTS:
            raise ValueError(f"limit must be between 1 and {MAX_RESULTS}.")

        params = {
            "text": query.strip(),
            "filter": "countrycode:in",
            "format": "json",
            "limit": str(limit),
            "apiKey": self.api_key,
        }
        request = Request(
            f"{GEOAPIFY_API_URL}?{urlencode(params)}",
            headers={"Accept": "application/json", "User-Agent": "CareerTwinX/1.0"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            status_code = error.code
            error.close()
            raise GeoapifySearchError(
                f"Geoapify returned HTTP {status_code} for its location-search request."
            ) from None
        except (URLError, TimeoutError):
            raise GeoapifySearchError(
                "Could not reach Geoapify for the location search."
            ) from None

        if len(body) > MAX_RESPONSE_BYTES:
            raise GeoapifySearchError("Geoapify response exceeded the 1 MB limit.")
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise GeoapifySearchError("Geoapify returned invalid JSON.") from None
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise GeoapifySearchError("Geoapify response did not contain a results list.")

        locations = []
        for result in payload["results"]:
            if not isinstance(result, dict):
                continue
            properties = result.get("properties", result)
            if not isinstance(properties, dict):
                continue
            country_code = properties.get("country_code")
            if not isinstance(country_code, str) or country_code.casefold() != "in":
                continue

            label = properties.get("formatted")
            if not isinstance(label, str) or not label.strip():
                continue
            city = _first_text(properties, "city", "town", "village", "municipality")
            district = _first_text(properties, "state_district", "county", "district")
            state = _first_text(properties, "state")
            location = city or district or state
            if not location:
                continue

            locations.append(
                {
                    "label": label.strip(),
                    "location": location,
                    "city": city,
                    "district": district,
                    "state": state,
                    "country_code": "in",
                }
            )
        return locations


def _first_text(properties: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = properties.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""
