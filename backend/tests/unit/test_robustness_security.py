"""Phase 13 robustness and security regression tests."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from app.config import Settings
from app.domain.evaluation import (
    CandidateEvaluation,
    Recommendation,
    RequirementScore,
    RequirementScoreSource,
)
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.domain.scoring import CandidateScore, ComponentScore, ScoringComponent
from app.logging_config import StructuredFormatter, redact_log_fields
from app.providers.llm.exceptions import LLMUnavailableError
from app.providers.llm.fake import FakeLLMProvider
from app.providers.storage.exceptions import StorageError
from app.providers.storage.filesystem import FilesystemStorageProvider
from app.services.explainability.service import ExplainabilityService
from app.services.extraction.resume_extractor import ResumeStructuredExtractor
from app.services.extraction.text_limits import (
    filter_skills_to_text,
    truncate_for_extraction,
)
from app.services.ingestion.service import ResumeIngestionService
from app.services.matching.llm_evaluator import CandidateLLMEvaluator
from app.services.parsing.exceptions import EmptyDocumentError
from app.services.parsing.pdf_extractor import PdfTextExtractor
from tests.fixtures.builders import (
    write_empty_pdf,
    write_image_only_pdf,
    write_sample_pdf,
    write_two_column_pdf,
)
from tests.fixtures.evaluation_samples import BACKEND_JOB, BACKEND_RESUME
from tests.fixtures.job_samples import MINIMAL_JD_TEXT, VALID_LLM_JOB_JSON
from tests.fixtures.resume_samples import VALID_LLM_RESUME_JSON


# --- Resume edge cases ---


def test_empty_pdf_raises_empty_document(tmp_path: Path):
    path = write_empty_pdf(tmp_path / "empty.pdf")
    with pytest.raises(EmptyDocumentError):
        PdfTextExtractor().extract(path)


def test_image_only_pdf_raises_empty_document(tmp_path: Path):
    path = write_image_only_pdf(tmp_path / "scan.pdf")
    with pytest.raises(EmptyDocumentError):
        PdfTextExtractor().extract(path)


def test_ingest_empty_pdf_marks_extraction_failed(test_settings: Settings, tmp_path: Path):
    settings = test_settings.model_copy(update={"upload_dir": str(tmp_path / "uploads")})
    path = write_empty_pdf(tmp_path / "blank.pdf")
    service = ResumeIngestionService(settings)
    result = service.ingest(
        filename="blank.pdf",
        content=path.read_bytes(),
        content_type="application/pdf",
    )
    assert result.status == "extraction_failed"
    assert result.error_code in {"EMPTY_DOCUMENT", "NO_TEXT"}
    assert result.extracted_text is None


def test_two_column_pdf_extracts_both_columns(tmp_path: Path):
    path = write_two_column_pdf(tmp_path / "two_col.pdf")
    text = PdfTextExtractor().extract(path)
    assert "LEFTCOL" in text
    assert "RIGHTCOL" in text
    assert "Java" in text
    assert "Spring Boot" in text


def test_very_long_resume_is_truncated_before_llm(test_settings: Settings, tmp_path: Path):
    settings = test_settings.model_copy(
        update={
            "extraction_use_llm": True,
            "max_extraction_chars": 200,
            "llm_max_retries": 0,
        }
    )
    long_text = "Jane Doe\nSkills: Java\n" + ("x" * 5000)
    fake = FakeLLMProvider([VALID_LLM_RESUME_JSON])
    extractor = ResumeStructuredExtractor(settings, llm=fake)
    result = extractor.extract(candidate_id="C_LONG", raw_text=long_text)
    assert result.resume is not None
    assert fake.calls, "LLM should still be invoked on truncated text"
    prompt = fake.calls[0][-1].content
    assert len(prompt) < len(long_text) + 2000


def test_resume_missing_sections_extracts_partial(test_settings: Settings):
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    stub = """
    {
      "name": "Sparse Candidate",
      "skills": ["Python"],
      "experience": [],
      "education": [],
      "projects": [],
      "certifications": []
    }
    """
    text = "Sparse Candidate\nSkills: Python\n"
    fake = FakeLLMProvider([stub])
    result = ResumeStructuredExtractor(settings, llm=fake).extract(
        candidate_id="C_SPARSE",
        raw_text=text,
    )
    assert result.resume is not None
    assert result.resume.name == "Sparse Candidate"
    assert result.resume.skills == ["Python"]
    assert result.resume.experience == []
    assert result.resume.education == []


# --- JD edge cases ---


def test_short_jd_without_skills_is_schema_valid(test_settings: Settings):
    from app.services.extraction.job_extractor import JobStructuredExtractor

    settings = test_settings.model_copy(update={"extraction_use_llm": False})
    result = JobStructuredExtractor(settings).extract(
        job_id="J_SHORT",
        raw_text=MINIMAL_JD_TEXT,
        title="Engineer",
    )
    assert result.job is not None
    assert result.job.title
    assert isinstance(result.job.required_skills, list)
    assert isinstance(result.job.preferred_skills, list)


def test_long_jd_is_truncated_before_llm(test_settings: Settings):
    from app.services.extraction.job_extractor import JobStructuredExtractor

    settings = test_settings.model_copy(
        update={
            "extraction_use_llm": True,
            "max_extraction_chars": 150,
            "llm_max_retries": 0,
        }
    )
    long_jd = "Backend Engineer\nRequired: Java\n" + ("responsibility line\n" * 500)
    fake = FakeLLMProvider([VALID_LLM_JOB_JSON])
    result = JobStructuredExtractor(settings, llm=fake).extract(
        job_id="J_LONG",
        raw_text=long_jd,
    )
    assert result.job is not None
    assert fake.calls
    # Truncated body is what the LLM sees
    user_content = fake.calls[0][-1].content
    assert "Backend Engineer" in user_content
    assert len(user_content) < len(long_jd)


def test_ambiguous_jd_keeps_required_preferred_separate(test_settings: Settings):
    from app.services.extraction.job_extractor import JobStructuredExtractor

    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    stub = """
    {
      "title": "Engineer",
      "required_skills": ["Java", "Kafka"],
      "preferred_skills": ["Kafka", "Docker"],
      "responsibilities": [],
      "experience_required_years": null,
      "education_requirements": [],
      "keywords": []
    }
    """
    fake = FakeLLMProvider([stub])
    result = JobStructuredExtractor(settings, llm=fake).extract(
        job_id="J_AMB",
        raw_text="Engineer. Skills: Java, Kafka. Preferred: Docker.",
    )
    assert result.job is not None
    assert "Kafka" in result.job.required_skills
    assert "Kafka" not in result.job.preferred_skills
    assert "Docker" in result.job.preferred_skills


# --- LLM robustness ---


def test_llm_timeout_fails_closed(test_settings: Settings):
    fake = FakeLLMProvider(error=LLMUnavailableError("timeout"))
    result = CandidateLLMEvaluator(test_settings, llm=fake).evaluate(
        BACKEND_RESUME,
        BACKEND_JOB,
    )
    assert result.status == "failed"
    assert result.evaluation is None


def test_injected_llm_skills_are_filtered_from_extraction(test_settings: Settings):
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    poisoned = """
    {
      "name": "Alex Rivera",
      "skills": ["Python", "SuperHacker", "RootAccess"],
      "experience": [],
      "education": [],
      "projects": [],
      "certifications": []
    }
    """
    text = "Alex Rivera\nSkills: Python, Flask\n"
    fake = FakeLLMProvider([poisoned])
    result = ResumeStructuredExtractor(settings, llm=fake).extract(
        candidate_id="C_INJ",
        raw_text=text,
    )
    assert result.resume is not None
    assert "Python" in result.resume.skills
    assert "SuperHacker" not in result.resume.skills
    assert "RootAccess" not in result.resume.skills


def test_inconsistent_llm_recommendation_does_not_override_hybrid():
    resume = Resume(candidate_id="C1", name="Low Fit", skills=["Java"])
    job = JobDescription(job_id="J1", title="Backend", required_skills=["Java", "Kafka", "AWS"])
    score = CandidateScore(
        candidate_id="C1",
        job_id="J1",
        overall_score=25,
        component_scores=[
            ComponentScore(
                component=ScoringComponent.REQUIRED_SKILLS,
                raw_score=25,
                weight=1.0,
                weighted_score=25.0,
                included=True,
            )
        ],
        recommendation=Recommendation.POOR_MATCH,
        rank=1,
        weights_version="default",
    )
    evaluation = CandidateEvaluation(
        candidate_id="C1",
        job_id="J1",
        requirement_scores=[
            RequirementScore(
                requirement="Java",
                score=100,
                evidence="Java listed for Low Fit",
                source=RequirementScoreSource.LLM,
            )
        ],
        recommendation=Recommendation.STRONG_MATCH,
    )
    # Evidence won't sanitize without company anchor — force empty requirement list path
    explanation = ExplainabilityService().build_explanation(
        match_id="M1",
        resume=resume,
        job=job,
        score=score,
        evaluation=evaluation,
    )
    assert explanation.recommendation == Recommendation.POOR_MATCH
    assert any("hybrid recommendation" in note.lower() for note in explanation.quality_notes)


# --- Security ---


def test_storage_delete_rejects_outside_path(tmp_path: Path):
    storage = FilesystemStorageProvider(tmp_path / "uploads")
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    with pytest.raises(StorageError) as exc:
        storage.delete(outside)
    assert exc.value.code == "PATH_TRAVERSAL"
    assert outside.exists()


def test_storage_rejects_sibling_prefix_escape(tmp_path: Path):
    upload_dir = tmp_path / "uploads"
    sibling = tmp_path / "uploads_evil"
    sibling.mkdir()
    storage = FilesystemStorageProvider(upload_dir)
    # Simulate a resolved path that shares a string prefix but is outside
    with pytest.raises(StorageError) as exc:
        storage.delete(sibling / "x.pdf")
    assert exc.value.code == "PATH_TRAVERSAL"


def test_meta_does_not_persist_extracted_text_by_default(
    test_settings: Settings,
    tmp_path: Path,
):
    settings = test_settings.model_copy(
        update={
            "upload_dir": str(tmp_path / "uploads"),
            "persist_extracted_text": False,
            "extraction_use_llm": False,
        }
    )
    pdf = write_sample_pdf(tmp_path / "jane.pdf")
    result = ResumeIngestionService(settings).ingest(
        filename="jane.pdf",
        content=pdf.read_bytes(),
        content_type="application/pdf",
    )
    meta_path = Path(result.storage_path + ".meta.json")
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    assert payload["extracted_text"] is None
    assert payload["extracted_text_chars"] > 0
    # Raw resume body must not be persisted by default (structured resume may remain)
    assert "Skills: Java, Spring Boot, Kafka" not in meta_path.read_text(encoding="utf-8")


def test_log_redaction_strips_email_and_raw_text():
    fields = redact_log_fields(
        {
            "candidate_id": "C001",
            "email": "jane.doe@example.com",
            "extracted_text": "secret resume body",
            "size_bytes": 123,
        }
    )
    assert fields["email"] == "[redacted]"
    assert fields["extracted_text"] == "[redacted]"
    assert fields["candidate_id"] == "C001"
    assert fields["size_bytes"] == 123

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Resume ingested",
        args=(),
        exc_info=None,
    )
    record.extra_fields = {
        "email": "jane.doe@example.com",
        "candidate_id": "C001",
    }
    formatted = StructuredFormatter().format(record)
    assert "jane.doe@example.com" not in formatted
    assert "candidate_id=C001" in formatted


def test_truncate_and_skill_filter_helpers():
    text, truncated = truncate_for_extraction("abcdef", 3)
    assert text == "abc"
    assert truncated is True
    assert filter_skills_to_text(["Java", "Hack"], "Skills: Java, Spring") == ["Java"]
