"""Location-aware India job search through Adzuna's documented API."""
import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from ..core.database import load_env_file


ADZUNA_API_URL = "https://api.adzuna.com/v1/api/jobs/in/search/1"
ADZUNA_URL = "https://www.adzuna.in"
ADZUNA_DOCS_URL = "https://developer.adzuna.com/docs/search"
REQUEST_TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
MAX_PAGE_SIZE = 50


class AdzunaSearchError(RuntimeError):
    """Raised when a configured Adzuna query fails or returns invalid data."""


class AdzunaClient:
    def __init__(
        self,
        app_id: str | None = None,
        app_key: str | None = None,
        timeout_seconds: int = REQUEST_TIMEOUT_SECONDS,
    ):
        load_env_file()
        self.app_id = (app_id if app_id is not None else os.environ.get("ADZUNA_APP_ID", "")).strip()
        self.app_key = (app_key if app_key is not None else os.environ.get("ADZUNA_APP_KEY", "")).strip()
        self.timeout_seconds = timeout_seconds

    @property
    def configured(self) -> bool:
        return bool(self.app_id and self.app_key)

    def search(
        self,
        *,
        query: str = "",
        location: str = "",
        distance_km: int = 25,
        max_days_old: int = 30,
        minimum_salary: int | None = None,
        employment_type: str = "all",
        count: int = 20,
    ) -> list[dict[str, Any]]:
        if not self.configured:
            raise AdzunaSearchError("Adzuna credentials are not configured.")
        if not 1 <= count <= MAX_PAGE_SIZE:
            raise ValueError(f"count must be between 1 and {MAX_PAGE_SIZE}.")
        if employment_type not in {"all", "full_time", "part_time", "contract"}:
            raise ValueError("Unsupported employment type.")

        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "results_per_page": str(count),
            "content-type": "application/json",
            "sort_by": "date",
            "max_days_old": str(max_days_old),
        }
        if query.strip():
            params["what"] = query.strip()
        if location.strip():
            params["where"] = location.strip()
            params["distance"] = str(distance_km)
        if minimum_salary is not None:
            params["salary_min"] = str(minimum_salary)
        if employment_type == "full_time":
            params["full_time"] = "1"
        elif employment_type == "part_time":
            params["part_time"] = "1"
        elif employment_type == "contract":
            params["contract"] = "1"

        request = Request(
            f"{ADZUNA_API_URL}?{urlencode(params)}",
            headers={"Accept": "application/json", "User-Agent": "CareerTwinX/1.0"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            error.close()
            raise AdzunaSearchError(
                f"Adzuna returned HTTP {error.code} for its job-search request."
            ) from error
        except URLError as error:
            raise AdzunaSearchError(
                f"Could not reach Adzuna: {error.reason}."
            ) from error
        except TimeoutError as error:
            raise AdzunaSearchError("The Adzuna job-search request timed out.") from error

        if len(body) > MAX_RESPONSE_BYTES:
            raise AdzunaSearchError("Adzuna response exceeded the 5 MB limit.")
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise AdzunaSearchError("Adzuna returned invalid JSON.") from error
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise AdzunaSearchError("Adzuna response did not contain a results list.")

        return [_normalize_job(item) for item in data["results"]]


def _required_text(job: dict[str, Any], key: str, max_length: int) -> str:
    value = job.get(key)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise AdzunaSearchError(f"Adzuna listing has a missing or invalid {key}.")
    return value.strip()


def _nested_text(job: dict[str, Any], key: str, subkey: str, fallback: str) -> str:
    value = job.get(key)
    if not isinstance(value, dict):
        return fallback
    text = value.get(subkey)
    if not isinstance(text, str) or not text.strip():
        return fallback
    return text.strip()[:255]


def _normalize_job(job: Any) -> dict[str, Any]:
    if not isinstance(job, dict):
        raise AdzunaSearchError("Adzuna returned an invalid job record.")

    external_id = job.get("id")
    if isinstance(external_id, bool) or not isinstance(external_id, (str, int)):
        raise AdzunaSearchError("Adzuna listing has an invalid identifier.")
    source_url = _required_text(job, "redirect_url", 2048)
    parsed_url = urlsplit(source_url)
    hostname = (parsed_url.hostname or "").lower()
    if (
        parsed_url.scheme != "https"
        or not hostname
        or not (
            hostname == "adzuna.in"
            or hostname.endswith(".adzuna.in")
            or hostname == "adzuna.co.in"
            or hostname.endswith(".adzuna.co.in")
        )
    ):
        raise AdzunaSearchError("Adzuna listing has an invalid redirect URL.")

    contract_time = job.get("contract_time")
    contract_type = job.get("contract_type")
    employment = " · ".join(
        value.replace("_", " ").title()
        for value in (contract_time, contract_type)
        if isinstance(value, str) and value.strip()
    )

    return {
        "id": str(external_id),
        "source_provider": "adzuna",
        "source_name": "Adzuna",
        "title": _required_text(job, "title", 255),
        "company_name": _nested_text(job, "company", "display_name", "Company not listed"),
        "location": _nested_text(job, "location", "display_name", "Location not listed"),
        "source_url": source_url,
        "description": (
            job.get("description", "")[:2000]
            if isinstance(job.get("description"), str)
            else ""
        ),
        "published_at": job.get("created") if isinstance(job.get("created"), str) else None,
        "employment_type": employment or "Not specified",
    }
