"""Jobicy public API adapter and idempotent job-posting ingestion."""
import argparse
import json
import math
import re
import sys
import time
import uuid
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from ..core.database import get_database_connection


PROVIDER = "jobicy"
JOBICY_URL = "https://jobicy.com"
JOBICY_API_URL = f"{JOBICY_URL}/api/jobs"
JOBICY_STATUS_URL = f"{JOBICY_API_URL}/status"
JOBICY_DOCS_URL = "https://jobicy.com/jobs-rss-feed"
ATTRIBUTION_REQUIRED = True
MAX_PAGE_SIZE = 100
MAX_PAGES = 10
MAX_STORED_STATUS_CHECKS = 1000
MIN_INGESTION_INTERVAL_SECONDS = 60 * 60
REQUEST_TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 20 * 1024 * 1024
EXCERPT_MAX_CHARACTERS = 2000
_FILTER_PATTERN = re.compile(r"^[a-z0-9-]{1,80}$")


class JobicyIngestionError(RuntimeError):
    """Raised when source data cannot be safely retrieved or stored."""


class JobicyRateLimitError(JobicyIngestionError):
    """Raised when another Jobicy synchronization is too recent."""


class JobicyClient:
    def __init__(self, timeout_seconds: int = REQUEST_TIMEOUT_SECONDS):
        self.timeout_seconds = timeout_seconds

    def _get_json(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        request = Request(
            f"{url}?{urlencode(params)}",
            headers={"Accept": "application/json", "User-Agent": "CareerTwinX/1.0"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            error.close()
            raise JobicyIngestionError(
                f"Jobicy returned HTTP {error.code} for {urlsplit(url).path}."
            ) from error
        except URLError as error:
            raise JobicyIngestionError(
                f"Could not reach Jobicy: {error.reason}."
            ) from error
        except TimeoutError as error:
            raise JobicyIngestionError("The Jobicy request timed out.") from error

        if len(body) > MAX_RESPONSE_BYTES:
            raise JobicyIngestionError("Jobicy response exceeded the 20 MB limit.")
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise JobicyIngestionError("Jobicy returned invalid JSON.") from error
        if not isinstance(data, dict) or data.get("success") is False:
            message = data.get("error") if isinstance(data, dict) else None
            raise JobicyIngestionError(
                f"Jobicy rejected the request: {message or 'invalid response'}."
            )
        return data

    def fetch_page(
        self,
        region: str,
        industry: str,
        cursor: str | None,
        count: int,
    ) -> dict[str, Any]:
        params = {"geo": region, "industry": industry, "count": str(count)}
        if cursor:
            params["cursor"] = cursor
        data = self._get_json(JOBICY_API_URL, params)
        jobs = data.get("jobs")
        if not isinstance(jobs, list):
            raise JobicyIngestionError("Jobicy response did not contain a jobs list.")
        next_cursor = data.get("nextCursor")
        if next_cursor is not None and not isinstance(next_cursor, str):
            raise JobicyIngestionError("Jobicy returned an invalid pagination cursor.")
        return {
            "jobs": jobs,
            "next_cursor": next_cursor,
            "last_update": data.get("lastUpdate"),
        }

    def get_statuses(self, job_ids: list[str]) -> dict[str, str]:
        if not job_ids:
            return {}
        data = self._get_json(JOBICY_STATUS_URL, {"ids": ",".join(job_ids)})
        jobs = data.get("jobs")
        if not isinstance(jobs, list):
            raise JobicyIngestionError(
                "Jobicy status response did not contain a jobs list."
            )
        statuses: dict[str, str] = {}
        for item in jobs:
            if not isinstance(item, dict) or "id" not in item:
                raise JobicyIngestionError(
                    "Jobicy returned an invalid job status record."
                )
            status = item.get("status")
            if status not in {"active", "closed", "unknown"}:
                raise JobicyIngestionError(
                    f"Jobicy returned an unsupported job status: {status!r}."
                )
            statuses[str(item["id"])] = status
        return statuses


def _required_text(job: dict[str, Any], key: str, max_length: int) -> str:
    value = job.get(key)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise JobicyIngestionError(f"Jobicy listing has a missing or invalid {key}.")
    return value.strip()


def _optional_text(job: dict[str, Any], key: str, max_length: int) -> str | None:
    value = job.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or len(value.strip()) > max_length:
        raise JobicyIngestionError(f"Jobicy listing has an invalid {key} value.")
    return value.strip() or None


def _text_list(job: dict[str, Any], key: str) -> list[str]:
    values = job.get(key, [])
    if values is None:
        return []
    if not isinstance(values, list):
        raise JobicyIngestionError(f"Jobicy listing has an invalid {key} value.")
    return [value.strip()[:100] for value in values if isinstance(value, str) and value.strip()][:50]


def _salary_value(job: dict[str, Any], key: str) -> float | None:
    value = job.get(key)
    if value is None:
        return None
    if isinstance(value, bool):
        raise JobicyIngestionError(f"Jobicy listing has an invalid {key} value.")
    try:
        salary = float(value)
    except (TypeError, ValueError) as error:
        raise JobicyIngestionError(
            f"Jobicy listing has an invalid {key} value."
        ) from error
    if not math.isfinite(salary) or salary < 0:
        raise JobicyIngestionError(f"Jobicy listing has an invalid {key} value.")
    return salary


def _location_text(job: dict[str, Any]) -> str:
    value = job.get("jobGeo")
    if value is None or (isinstance(value, str) and not value.strip()):
        return "Location not listed"
    if not isinstance(value, str):
        raise JobicyIngestionError("Jobicy listing has an invalid jobGeo value.")
    location = value.strip()
    return location if len(location) <= 255 else "Multiple locations"


def _normalize_listing(
    job: dict[str, Any], region: str, industry: str
) -> dict[str, Any]:
    if not isinstance(job, dict):
        raise JobicyIngestionError("Jobicy returned an invalid listing record.")
    external_id = job.get("id")
    if isinstance(external_id, bool) or not str(external_id).isdigit():
        raise JobicyIngestionError("Jobicy listing has an invalid identifier.")
    source_url = _required_text(job, "url", 2048)
    parsed_url = urlsplit(source_url)
    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname != "jobicy.com"
        or not parsed_url.path.startswith("/jobs/")
    ):
        raise JobicyIngestionError("Jobicy listing has an invalid source URL.")

    excerpt = _optional_text(job, "jobExcerpt", 20_000)
    publication_date = _optional_text(job, "pubDate", 64)

    return {
        "id": f"{PROVIDER}:{external_id}",
        "provider": PROVIDER,
        "source_job_id": str(external_id),
        "source_url": source_url,
        "title": _required_text(job, "jobTitle", 255),
        "company_name": _required_text(job, "companyName", 255),
        "location": _location_text(job),
        "region": region,
        "industry_filter": industry,
        "job_level": _optional_text(job, "jobLevel", 100),
        "employment_types_json": json.dumps(_text_list(job, "jobType")),
        "industries_json": json.dumps(_text_list(job, "jobIndustry")),
        "salary_min": _salary_value(job, "salaryMin"),
        "salary_max": _salary_value(job, "salaryMax"),
        "salary_currency": _optional_text(job, "salaryCurrency", 10),
        "salary_period": _optional_text(job, "salaryPeriod", 50),
        "excerpt": excerpt[:EXCERPT_MAX_CHARACTERS] if excerpt else None,
        "published_at": publication_date,
    }


class JobicyIngestion:
    def __init__(
        self,
        client: JobicyClient | None = None,
        connection_factory=get_database_connection,
        min_interval_seconds: int = MIN_INGESTION_INTERVAL_SECONDS,
    ):
        self.client = client or JobicyClient()
        self.connection_factory = connection_factory
        self.min_interval_seconds = min_interval_seconds

    def ingest(
        self,
        region: str = "apac",
        industry: str = "engineering",
        max_pages: int = 1,
        count: int = MAX_PAGE_SIZE,
    ) -> dict[str, Any]:
        if not _FILTER_PATTERN.fullmatch(region) or not _FILTER_PATTERN.fullmatch(industry):
            raise ValueError("Region and industry must be valid lowercase Jobicy slugs.")
        if not 1 <= max_pages <= MAX_PAGES:
            raise ValueError(f"max_pages must be between 1 and {MAX_PAGES}.")
        if not 1 <= count <= MAX_PAGE_SIZE:
            raise ValueError(f"count must be between 1 and {MAX_PAGE_SIZE}.")

        connection = self.connection_factory()
        run_id = uuid.uuid4().hex
        started_at = time.time()
        try:
            recent = connection.execute(
                "SELECT started_at FROM job_ingestion_runs "
                "WHERE provider = :provider ORDER BY started_at DESC LIMIT 1",
                {"provider": PROVIDER},
            ).fetchone()
            if recent and started_at - recent["started_at"] < self.min_interval_seconds:
                wait_seconds = math.ceil(
                    self.min_interval_seconds - (started_at - recent["started_at"])
                )
                raise JobicyRateLimitError(
                    f"Jobicy was synchronized recently; retry in about {wait_seconds} seconds."
                )

            query = {
                "region": region,
                "industry": industry,
                "max_pages": max_pages,
                "count": count,
            }
            with connection:
                connection.execute(
                    """
                    INSERT INTO job_ingestion_runs
                        (id, provider, source_api_url, source_docs_url,
                         attribution_required, query_json, started_at, status)
                    VALUES
                        (:id, :provider, :source_api_url, :source_docs_url,
                         :attribution_required, :query_json, :started_at, 'running')
                    """,
                    {
                        "id": run_id,
                        "provider": PROVIDER,
                        "source_api_url": JOBICY_API_URL,
                        "source_docs_url": JOBICY_DOCS_URL,
                        "attribution_required": True,
                        "query_json": json.dumps(query),
                        "started_at": started_at,
                    },
                )

            listings: dict[str, dict[str, Any]] = {}
            cursors: set[str] = set()
            cursor = None
            provider_updated_at = None
            for _ in range(max_pages):
                page = self.client.fetch_page(region, industry, cursor, count)
                provider_updated_at = page.get("last_update") or provider_updated_at
                for raw_job in page["jobs"]:
                    listing = _normalize_listing(raw_job, region, industry)
                    listings[listing["source_job_id"]] = listing
                next_cursor = page["next_cursor"]
                if next_cursor and next_cursor in cursors:
                    raise JobicyIngestionError(
                        "Jobicy repeated a pagination cursor; ingestion was stopped."
                    )
                if not next_cursor:
                    break
                cursors.add(next_cursor)
                cursor = next_cursor

            existing_active = connection.execute(
                """
                SELECT source_job_id
                FROM job_postings
                WHERE provider = :provider AND source_status = 'active'
                ORDER BY source_status_checked_at ASC
                LIMIT :limit
                """,
                {
                    "provider": PROVIDER,
                    "limit": MAX_STORED_STATUS_CHECKS,
                },
            ).fetchall()
            identifiers = list(
                dict.fromkeys(
                    [*listings, *(row["source_job_id"] for row in existing_active)]
                )
            )
            source_statuses: dict[str, str] = {}
            for offset in range(0, len(identifiers), MAX_PAGE_SIZE):
                source_statuses.update(
                    self.client.get_statuses(
                        identifiers[offset : offset + MAX_PAGE_SIZE]
                    )
                )

            retrieved_at = time.time()
            inserted_count = 0
            updated_count = 0
            closed_count = 0
            completed_at = time.time()
            with connection:
                for external_id in identifiers:
                    status = source_statuses.get(external_id, "unknown")
                    if status == "closed":
                        closed_count += 1
                    listing = listings.get(external_id)
                    if listing is None:
                        connection.execute(
                            """
                            UPDATE job_postings SET
                                source_status = :source_status,
                                source_status_checked_at = :checked_at,
                                ingestion_run_id = :run_id
                            WHERE provider = :provider AND source_job_id = :source_job_id
                            """,
                            {
                                "provider": PROVIDER,
                                "source_job_id": external_id,
                                "source_status": status,
                                "checked_at": retrieved_at,
                                "run_id": run_id,
                            },
                        )
                        continue

                    listing["source_status"] = status
                    listing["source_status_checked_at"] = retrieved_at
                    listing["retrieved_at"] = retrieved_at
                    listing["last_seen_at"] = retrieved_at
                    listing["ingestion_run_id"] = run_id
                    exists = connection.execute(
                        "SELECT id FROM job_postings "
                        "WHERE provider = :provider AND source_job_id = :source_job_id",
                        {"provider": PROVIDER, "source_job_id": external_id},
                    ).fetchone()
                    if exists:
                        updated_count += 1
                    else:
                        inserted_count += 1
                    connection.execute(
                        """
                        INSERT INTO job_postings
                            (id, provider, source_job_id, source_url, title, company_name,
                             location, region, industry_filter, job_level, employment_types_json,
                             industries_json, salary_min, salary_max, salary_currency,
                             salary_period, excerpt, published_at, source_status,
                             source_status_checked_at, retrieved_at, last_seen_at,
                             ingestion_run_id)
                        VALUES
                            (:id, :provider, :source_job_id, :source_url, :title,
                             :company_name, :location, :region, :industry_filter, :job_level,
                             :employment_types_json, :industries_json, :salary_min,
                             :salary_max, :salary_currency, :salary_period, :excerpt,
                             :published_at, :source_status, :source_status_checked_at,
                             :retrieved_at, :last_seen_at, :ingestion_run_id)
                        ON CONFLICT (provider, source_job_id) DO UPDATE SET
                            source_url = excluded.source_url,
                            title = excluded.title,
                            company_name = excluded.company_name,
                            location = excluded.location,
                            region = excluded.region,
                            industry_filter = excluded.industry_filter,
                            job_level = excluded.job_level,
                            employment_types_json = excluded.employment_types_json,
                            industries_json = excluded.industries_json,
                            salary_min = excluded.salary_min,
                            salary_max = excluded.salary_max,
                            salary_currency = excluded.salary_currency,
                            salary_period = excluded.salary_period,
                            excerpt = excluded.excerpt,
                            published_at = excluded.published_at,
                            source_status = excluded.source_status,
                            source_status_checked_at = excluded.source_status_checked_at,
                            retrieved_at = excluded.retrieved_at,
                            last_seen_at = excluded.last_seen_at,
                            ingestion_run_id = excluded.ingestion_run_id
                        """,
                        listing,
                    )

                connection.execute(
                    """
                    UPDATE job_ingestion_runs SET
                        status = 'succeeded',
                        completed_at = :completed_at,
                        rows_received = :rows_received,
                        rows_inserted = :rows_inserted,
                        rows_updated = :rows_updated,
                        rows_status_checked = :rows_status_checked,
                        rows_closed = :rows_closed
                    WHERE id = :id
                    """,
                    {
                        "id": run_id,
                        "completed_at": completed_at,
                        "rows_received": len(listings),
                        "rows_inserted": inserted_count,
                        "rows_updated": updated_count,
                        "rows_status_checked": len(identifiers),
                        "rows_closed": closed_count,
                    },
                )

            return {
                "run_id": run_id,
                "provider": PROVIDER,
                "region": region,
                "industry": industry,
                "status": "succeeded",
                "provider_updated_at": provider_updated_at,
                "rows_received": len(listings),
                "rows_inserted": inserted_count,
                "rows_updated": updated_count,
                "rows_status_checked": len(identifiers),
                "rows_closed": closed_count,
                "completed_at": completed_at,
            }
        except JobicyRateLimitError:
            raise
        except Exception as error:
            try:
                with connection:
                    connection.execute(
                        """
                        UPDATE job_ingestion_runs SET
                            status = 'failed',
                            completed_at = :completed_at,
                            error_message = :error_message
                        WHERE id = :id AND status = 'running'
                        """,
                        {
                            "id": run_id,
                            "completed_at": time.time(),
                            "error_message": str(error)[:2000],
                        },
                    )
            except Exception as persistence_error:
                raise JobicyIngestionError(
                    f"Ingestion failed ({error}) and the failure status could not be recorded."
                ) from persistence_error
            raise
        finally:
            connection.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest attributed Jobicy listings.")
    parser.add_argument("--region", default="apac")
    parser.add_argument("--industry", default="engineering")
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--count", type=int, default=MAX_PAGE_SIZE)
    args = parser.parse_args(argv)
    try:
        result = JobicyIngestion().ingest(
            region=args.region,
            industry=args.industry,
            max_pages=args.max_pages,
            count=args.count,
        )
    except (JobicyIngestionError, ValueError) as error:
        print(f"Jobicy ingestion failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
