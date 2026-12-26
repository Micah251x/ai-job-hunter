import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from job_hunter.adapters.himalayas import (
    _location,
    _job_id,
    _posted_at,
    _salary,
    parse_postings,
    parse_posting,
)
from job_hunter.models.job import JobSource, JobStatus, RemoteStatus

FIXTURE = Path(__file__).parent / "fixtures" / "himalayas_php.json"
SEEN_AT = datetime(2026, 11, 1, tzinfo=timezone.utc)


@pytest.fixture
def postings() ->list[dict]:
    return json.loads(FIXTURE.read_text())["jobs"]

def test_job_id():
    guid = "https://himalayas.app/companies/alien-intellect/jobs/senior-software-engineer-8699633569"

    assert _job_id(guid) == "senior-software-engineer-8699633569"


@pytest.mark.parametrize(
    "posting, expected",
    [
        (
            {"salaryPeriod": "annual", "minSalary": 120000, "maxSalary": 160000, "currency": "USD"},
            (120000, 160000, "USD"),
        ),
        (
            {"salaryPeriod": "monthly", "minSalary": 2000, "maxSalary": 3000, "currency": "USD"},
            (None, None, None),
        ),
        (
            {"salaryPeriod": "hourly", "minSalary": 20, "maxSalary": 30, "currency": "USD"},
            (None, None, None),
        ),
        (
            {}, (None, None, None),
        ),
    ],
)
def test_salary(posting, expected):
    assert _salary(posting) == expected


@pytest.mark.parametrize(
    "posting, expected",
    [
        ({"locationRestrictions": ["United States"]}, "United States"),
        ({"locationRestrictions": ["Spain", "Poland"]}, "Spain; Poland"),
        ({"locationRestrictions": []}, None),
        ({}, None),
    ]
)
def test_locations(posting, expected):
    assert _location(posting) == expected


def test_posted_at():
    assert _posted_at(1793013430) == datetime(2026, 10, 26, 11, 17, 10, tzinfo=timezone.utc)


def test_posted_at_none():
    assert _posted_at(None) is None


def test_parses_every_posting(postings):
    jobs = parse_postings(postings, SEEN_AT)

    assert len(jobs) == len(postings)


def test_maps_fields(postings):
    raw = postings[0]
    job = parse_posting(raw, SEEN_AT)

    assert job.source == JobSource.HIMALAYAS
    assert job.company == raw["companySlug"]
    assert job.title == raw["title"]
    assert job.url == raw["applicationLink"]
    assert job.source_job_id == "senior-software-engineer-8699633569"
    assert job.first_seen_at == SEEN_AT
    assert job.status == JobStatus.QUEUED
    assert job.remote_status == RemoteStatus.REMOTE


def test_bad_posting_is_skipped(postings, caplog):
    bad = dict(postings[0], title="")

    jobs = parse_postings([bad, postings[1]], SEEN_AT)

    assert len(jobs) == 1
    assert jobs[0].title == postings[1]["title"]
    assert bad["guid"] in caplog.text