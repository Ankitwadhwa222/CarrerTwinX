"""Read public GitHub repository metadata for portfolio evidence."""
import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


GITHUB_API_URL = "https://api.github.com/users/{username}/repos"
GITHUB_PROFILE_URL = "https://github.com/{username}"
REQUEST_TIMEOUT_SECONDS = 12
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
MAX_REPOSITORIES = 100
_USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


class GitHubPortfolioError(RuntimeError):
    """Raised when public GitHub metadata cannot be retrieved or validated."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def fetch_public_github_repositories(username: str) -> dict[str, Any]:
    cleaned_username = username.strip()
    if (
        not _USERNAME_PATTERN.fullmatch(cleaned_username)
        or "--" in cleaned_username
    ):
        raise ValueError("Enter a valid GitHub username.")

    query = urlencode(
        {
            "type": "owner",
            "sort": "pushed",
            "direction": "desc",
            "per_page": str(MAX_REPOSITORIES),
            "page": "1",
        }
    )
    request = Request(
        f"{GITHUB_API_URL.format(username=cleaned_username)}?{query}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "CareerTwinX/1.0",
            "X-GitHub-Api-Version": "2026-03-10",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as error:
        error.close()
        if error.code == 404:
            raise GitHubPortfolioError(
                "That GitHub username was not found.", 404
            ) from error
        if error.code in {403, 429}:
            raise GitHubPortfolioError(
                "GitHub's free unauthenticated API limit was reached. Try again later.",
                429,
            ) from error
        raise GitHubPortfolioError(
            f"GitHub returned HTTP {error.code} while loading public repositories."
        ) from error
    except (URLError, TimeoutError) as error:
        raise GitHubPortfolioError(
            "Could not reach GitHub. Try again in a moment."
        ) from error

    if len(body) > MAX_RESPONSE_BYTES:
        raise GitHubPortfolioError("GitHub's response exceeded the 5 MB limit.")
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise GitHubPortfolioError("GitHub returned invalid JSON.") from error
    if not isinstance(data, list):
        raise GitHubPortfolioError(
            "GitHub's response did not contain a repository list."
        )

    repositories = [_normalize_repository(item) for item in data]
    return {
        "status": "success",
        "username": cleaned_username,
        "profile_url": GITHUB_PROFILE_URL.format(username=cleaned_username),
        "repositories_returned": len(repositories),
        "repository_limit": MAX_REPOSITORIES,
        "repositories": repositories,
    }


def _normalize_repository(repository: Any) -> dict[str, Any]:
    if not isinstance(repository, dict):
        raise GitHubPortfolioError("GitHub returned an invalid repository record.")

    external_id = repository.get("id")
    if isinstance(external_id, bool) or not isinstance(external_id, int):
        raise GitHubPortfolioError("GitHub returned a repository with an invalid ID.")

    name = repository.get("name")
    full_name = repository.get("full_name")
    if (
        not isinstance(name, str)
        or not name.strip()
        or len(name) > 255
        or not isinstance(full_name, str)
        or len(full_name) > 400
        or "/" not in full_name
    ):
        raise GitHubPortfolioError("GitHub returned a repository with an invalid name.")

    html_url = repository.get("html_url")
    if (
        not isinstance(html_url, str)
        or not re.fullmatch(
            r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?",
            html_url,
            flags=re.IGNORECASE,
        )
    ):
        raise GitHubPortfolioError("GitHub returned an unsafe repository URL.")

    language = repository.get("language")
    if language is not None and (
        not isinstance(language, str) or len(language) > 100
    ):
        raise GitHubPortfolioError("GitHub returned an invalid repository language.")

    raw_topics = repository.get("topics")
    if not isinstance(raw_topics, list):
        raise GitHubPortfolioError("GitHub returned invalid repository topics.")
    topics = [
        topic.strip()[:100]
        for topic in raw_topics[:30]
        if isinstance(topic, str) and topic.strip()
    ]

    description = repository.get("description")
    if description is not None and not isinstance(description, str):
        raise GitHubPortfolioError("GitHub returned an invalid repository description.")

    fork = repository.get("fork")
    archived = repository.get("archived")
    if not isinstance(fork, bool) or not isinstance(archived, bool):
        raise GitHubPortfolioError(
            "GitHub returned invalid repository status metadata."
        )

    return {
        "id": external_id,
        "name": name.strip(),
        "full_name": full_name.strip(),
        "url": html_url,
        "description": description[:500] if description else "",
        "language": language,
        "topics": topics,
        "fork": fork,
        "archived": archived,
    }
