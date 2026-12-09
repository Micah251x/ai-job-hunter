"""
this file turns Himalayas API job data into Job models
the API URL: https://himalayas.app/jobs/api/search?q={term}&page={n}
this file only translates. Fetching happens somewhere else.
"""

import logging
from typing import Any

from datetime import datetime, timezone

from pydantic import ValidationError

from job_hunter.adapters.html_text import strip_html
from job_hunter.models.job import Job, JobSource, JobStatus, RemoteStatus


logger = logging.getLogger(__name__)


def parse_postings(
    postings: list[dict[str, Any]], seen_at: datetime
) -> list[Job]:
    jobs = []
    for posting in postings:
        try:
            parsed_posting = parse_posting(posting, seen_at)
            jobs.append(parsed_posting)
        except ValidationError:
            logger.warning("Skipping invalid Himalayas posting %s", posting.get("guid"))
    return jobs


def parse_posting(
        posting: dict[str, Any], seen_at: datetime
) -> Job:

    salary_min, salary_max, salary_currency = _salary(posting)

    return Job(
        source=JobSource.HIMALAYAS,
        company=posting["companySlug"],
        title=posting["title"],
        url=posting["applicationLink"],
        source_job_id=_job_id(posting["guid"]),
        description=strip_html(posting.get("description", "")),
        salary_min=salary_min,
        salary_max=salary_max,
        salary_currency=salary_currency,
        location_raw=_location(posting),
        posted_at=_posted_at(posting.get("pubDate")),
        first_seen_at=seen_at,
        status=JobStatus.QUEUED,
        remote_status=RemoteStatus.REMOTE
    )


def _salary(
        posting: dict[str, Any]
) -> tuple[int | None, int | None, str | None]:

    """Return the yearly salary range, or three Nones if it isnt yearly."""

    if posting.get("salaryPeriod") != "annual":
        return None, None, None

    return posting.get("minSalary"), posting.get("maxSalary"), posting.get("currency")


def _job_id(
    guid: str
) -> str:
    """Return the last part of the guid URL as the job ID"""

    split_guid = guid.split("/")
    last = split_guid[-1]
    return last


def _location(
        posting: dict[str, Any]
) -> str | None:

    location_raw = posting.get("locationRestrictions", [])

    if location_raw:
        return "; ".join(location_raw)

    return None


def _posted_at(
        pub_date: int | None
) -> datetime | None:

    if pub_date is None:
        return None

    return datetime.fromtimestamp(pub_date, tz=timezone.utc)