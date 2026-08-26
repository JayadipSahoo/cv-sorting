import pytest

from app.config import Settings
from app.providers.llm.exceptions import LLMResponseError, LLMUnavailableError
from app.providers.llm.fake import FakeLLMProvider
from app.providers.llm.json_utils import parse_structured
from app.services.extraction.job_extractor import JobStructuredExtractor
from app.services.extraction.job_schemas import LLMJobSemantics
from tests.fixtures.job_samples import (
    AMBIGUOUS_JD_TEXT,
    AMBIGUOUS_LLM_JOB_JSON,
    MALFORMED_LLM_JOB_RESPONSE,
    MINIMAL_JD_TEXT,
    MINIMAL_LLM_JOB_JSON,
    NORMAL_JD_TEXT,
    OVERLAPPING_LLM_JOB_JSON,
    VALID_LLM_JOB_JSON,
)


def test_normal_jd_extraction(test_settings: Settings):
    fake = FakeLLMProvider([VALID_LLM_JOB_JSON])
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    extractor = JobStructuredExtractor(settings, llm=fake)

    result = extractor.extract(
        job_id="JOB001",
        raw_text=NORMAL_JD_TEXT,
        title="Backend Engineer",
    )

    assert result.status == "extracted"
    assert result.job is not None
    assert result.job.required_skills == ["Java", "Spring Boot", "Kafka"]
    assert result.job.preferred_skills == ["Docker", "Amazon Web Services"]
    assert result.job.experience_required_years == 3.0
    assert "REST APIs" in result.job.responsibilities[0]


def test_ambiguous_jd_places_skills_in_required_only(test_settings: Settings):
    fake = FakeLLMProvider([AMBIGUOUS_LLM_JOB_JSON])
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    extractor = JobStructuredExtractor(settings, llm=fake)

    result = extractor.extract(job_id="JOB002", raw_text=AMBIGUOUS_JD_TEXT)

    assert result.status == "extracted"
    assert result.job is not None
    assert "Python" in result.job.required_skills
    assert result.job.preferred_skills == []


def test_missing_requirements_return_empty_lists(test_settings: Settings):
    fake = FakeLLMProvider([MINIMAL_LLM_JOB_JSON])
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    extractor = JobStructuredExtractor(settings, llm=fake)

    result = extractor.extract(job_id="JOB003", raw_text=MINIMAL_JD_TEXT)

    assert result.status == "extracted"
    assert result.job is not None
    assert result.job.required_skills == []
    assert result.job.preferred_skills == []
    assert result.job.experience_required_years is None


def test_malformed_llm_output_retries_then_succeeds(test_settings: Settings):
    fake = FakeLLMProvider([MALFORMED_LLM_JOB_RESPONSE, VALID_LLM_JOB_JSON])
    settings = test_settings.model_copy(update={"extraction_use_llm": True, "llm_max_retries": 2})
    extractor = JobStructuredExtractor(settings, llm=fake)

    result = extractor.extract(
        job_id="JOB004",
        raw_text=NORMAL_JD_TEXT,
        title="Backend Engineer",
    )

    assert result.status == "extracted"
    assert result.attempts == 2
    assert len(fake.calls) == 2


def test_malformed_llm_output_falls_back_without_crashing(test_settings: Settings):
    fake = FakeLLMProvider([MALFORMED_LLM_JOB_RESPONSE, MALFORMED_LLM_JOB_RESPONSE, MALFORMED_LLM_JOB_RESPONSE])
    settings = test_settings.model_copy(update={"extraction_use_llm": True, "llm_max_retries": 1})
    extractor = JobStructuredExtractor(settings, llm=fake)

    result = extractor.extract(
        job_id="JOB005",
        raw_text=NORMAL_JD_TEXT,
        title="Backend Engineer",
    )

    assert result.status == "partial"
    assert result.job is not None
    assert result.job.title == "Backend Engineer"
    assert result.job.required_skills == []
    assert result.error_code == "LLM_INVALID_RESPONSE"


def test_llm_unavailable_falls_back(test_settings: Settings):
    fake = FakeLLMProvider(error=LLMUnavailableError("down"))
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    extractor = JobStructuredExtractor(settings, llm=fake)

    result = extractor.extract(
        job_id="JOB006",
        raw_text=NORMAL_JD_TEXT,
        title="Backend Engineer",
    )

    assert result.status == "partial"
    assert result.job is not None
    assert result.job.experience_required_years == 3.0
    assert result.error_code == "LLM_UNAVAILABLE"


def test_llm_schema_removes_overlap_from_preferred():
    semantics = parse_structured(OVERLAPPING_LLM_JOB_JSON, LLMJobSemantics)
    assert semantics.required_skills == ["Java", "Kafka"]
    assert semantics.preferred_skills == ["Docker"]


def test_parse_structured_rejects_malformed_job_json():
    with pytest.raises(LLMResponseError):
        parse_structured(MALFORMED_LLM_JOB_RESPONSE, LLMJobSemantics)
