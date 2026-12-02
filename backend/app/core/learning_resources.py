"""Normalize skill-linked learning resource metadata without fetching page content."""
import hashlib
import json
import time
from urllib.parse import urlsplit


def resource_records_for_skill(
    skill_id: str,
    resources_json: str | None,
    catalog_origin: str = "seeded_skill_resource",
) -> list[dict[str, str]]:
    if not resources_json:
        return []

    try:
        resources = json.loads(resources_json)
    except json.JSONDecodeError as error:
        raise ValueError(f"Skill {skill_id!r} has invalid resource JSON.") from error
    if not isinstance(resources, list):
        raise ValueError(f"Skill {skill_id!r} resources must be a JSON list.")

    records = []
    seen_urls: set[str] = set()
    for resource in resources:
        if not isinstance(resource, dict):
            raise ValueError(f"Skill {skill_id!r} contains an invalid resource entry.")
        title = resource.get("title")
        url = resource.get("url")
        resource_type = resource.get("type")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (title, url, resource_type)
        ):
            raise ValueError(
                f"Skill {skill_id!r} resource entries require title, URL, and type."
            )

        title = title.strip()
        url = url.strip()
        resource_type = resource_type.strip().lower()
        parsed_url = urlsplit(url)
        if (
            len(title) > 255
            or len(url) > 2048
            or len(resource_type) > 50
            or parsed_url.scheme != "https"
            or not parsed_url.hostname
            or parsed_url.username is not None
            or parsed_url.password is not None
        ):
            raise ValueError(f"Skill {skill_id!r} has an invalid resource URL or field.")
        if url in seen_urls:
            continue
        seen_urls.add(url)

        records.append(
            {
                "id": hashlib.sha256(url.encode("utf-8")).hexdigest(),
                "skill_id": skill_id,
                "title": title,
                "url": url,
                "resource_type": resource_type,
                "source_domain": parsed_url.hostname.lower(),
                "catalog_origin": catalog_origin,
            }
        )
    return records


def catalog_skill_resources(
    connection,
    skill_id: str,
    resources_json: str | None,
    catalog_origin: str = "seeded_skill_resource",
) -> None:
    if not connection.has_table("learning_resources") or not connection.has_table(
        "skill_learning_resources"
    ):
        return

    linked_at = time.time()
    for record in resource_records_for_skill(skill_id, resources_json, catalog_origin):
        existing = connection.execute(
            "SELECT id FROM learning_resources WHERE id = :id",
            {"id": record["id"]},
        ).fetchone()
        if existing is None:
            connection.execute(
                """
                INSERT INTO learning_resources
                    (id, title, url, resource_type, source_domain, created_at)
                VALUES
                    (:id, :title, :url, :resource_type, :source_domain, :created_at)
                """,
                {**record, "created_at": linked_at},
            )

        link = connection.execute(
            """
            SELECT resource_id FROM skill_learning_resources
            WHERE skill_id = :skill_id AND resource_id = :resource_id
            """,
            {"skill_id": skill_id, "resource_id": record["id"]},
        ).fetchone()
        if link is None:
            connection.execute(
                """
                INSERT INTO skill_learning_resources
                    (skill_id, resource_id, catalog_origin, linked_at)
                VALUES
                    (:skill_id, :resource_id, :catalog_origin, :linked_at)
                """,
                {
                    "skill_id": skill_id,
                    "resource_id": record["id"],
                    "catalog_origin": catalog_origin,
                    "linked_at": linked_at,
                },
            )
