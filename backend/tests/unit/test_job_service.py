from app.config import Settings
from app.providers.llm.fake import FakeLLMProvider
from app.services.extraction.job_extractor import JobStructuredExtractor
from app.services.jobs.service import JobService
from tests.fixtures.job_samples import NORMAL_JD_TEXT, VALID_LLM_JOB_JSON


def test_create_job_from_text(test_settings: Settings):
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    fake = FakeLLMProvider([VALID_LLM_JOB_JSON])
    service = JobService(
        settings=settings,
        structured_extractor=JobStructuredExtractor(settings, llm=fake),
    )

    result = service.create_from_text(title="Backend Engineer", text=NORMAL_JD_TEXT)

    assert result.job_id.startswith("JOB")
    assert result.status == "created"
    assert result.job is not None
    assert result.job.required_skills == ["Java", "Spring Boot", "Kafka"]


def test_create_job_persists_json(test_settings: Settings, tmp_path):
    settings = test_settings.model_copy(update={"extraction_use_llm": False})
    service = JobService(settings=settings)

    result = service.create_from_text(title="Backend Engineer", text=NORMAL_JD_TEXT)
    job_file = tmp_path / "uploads" / "jobs" / f"{result.job_id}.json"
    assert job_file.exists()
