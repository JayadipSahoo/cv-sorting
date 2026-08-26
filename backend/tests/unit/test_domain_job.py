import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.domain.job import JobDescription
from app.services.extraction.job_deterministic import extract_deterministic_job_fields
from tests.fixtures.job_samples import NORMAL_JD_TEXT


def test_job_description_accepts_valid_payload():
    job = JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot"],
        preferred_skills=["Docker"],
        responsibilities=["Build APIs"],
        experience_required_years=3,
        education_requirements=["Computer Science"],
        keywords=["backend"],
    )
    assert job.title == "Backend Engineer"
    assert "Java" in job.required_skills


def test_job_description_dedupes_preferred_from_required():
    job = JobDescription(
        job_id="JOB002",
        title="Engineer",
        required_skills=["Java", "Kafka"],
        preferred_skills=["Java", "Docker"],
    )
    assert job.required_skills == ["Java", "Kafka"]
    assert job.preferred_skills == ["Docker"]


def test_job_missing_requirements_are_empty_or_null():
    job = JobDescription(job_id="JOB003", title="Open Role")
    assert job.required_skills == []
    assert job.preferred_skills == []
    assert job.experience_required_years is None


def test_job_rejects_empty_title():
    with pytest.raises(ValidationError):
        JobDescription(job_id="JOB004", title="   ")


def test_deterministic_extracts_experience_years():
    fields = extract_deterministic_job_fields(NORMAL_JD_TEXT, title="Backend Engineer")
    assert fields.experience_required_years == 3.0


def test_expected_job_fixture_matches_schema():
    fixture_path = (
        Path(__file__).resolve().parents[1] / "fixtures" / "expected" / "job_structured.json"
    )
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    job = JobDescription.model_validate(payload)
    assert job.required_skills == ["Java", "Spring Boot", "Kafka"]
    assert job.preferred_skills == ["Docker", "AWS"]
