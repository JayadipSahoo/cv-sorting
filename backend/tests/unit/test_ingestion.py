from pathlib import Path

from app.config import Settings
from app.providers.llm.fake import FakeLLMProvider
from app.providers.storage.filesystem import FilesystemStorageProvider
from app.services.extraction.resume_extractor import ResumeStructuredExtractor
from app.services.ingestion.service import ResumeIngestionService
from app.services.parsing.service import TextExtractionService
from tests.fixtures.builders import write_corrupt_pdf, write_sample_docx, write_sample_pdf
from tests.fixtures.resume_samples import VALID_LLM_RESUME_JSON


def test_ingest_pdf_success(test_settings: Settings, tmp_path: Path):
    pdf_path = write_sample_pdf(tmp_path / "jane.pdf")
    service = ResumeIngestionService(
        settings=test_settings,
        storage=FilesystemStorageProvider(Path(test_settings.upload_dir)),
        extractor=TextExtractionService(),
    )

    result = service.ingest(
        filename="jane.pdf",
        content=pdf_path.read_bytes(),
        content_type="application/pdf",
    )

    assert result.status == "uploaded"
    assert result.extraction_status == "extracted"
    assert result.structured_status == "extracted"
    assert result.candidate_id.startswith("C")
    assert result.extracted_text is not None
    assert "Jane Doe" in result.extracted_text
    assert result.resume is not None
    assert result.resume.name == "Jane Doe"
    assert Path(result.storage_path).exists()


def test_ingest_docx_success(test_settings: Settings, tmp_path: Path):
    docx_path = write_sample_docx(tmp_path / "jane.docx")
    service = ResumeIngestionService(settings=test_settings)

    result = service.ingest(
        filename="jane.docx",
        content=docx_path.read_bytes(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    assert result.status == "uploaded"
    assert result.extraction_status == "extracted"
    assert "Kafka" in (result.extracted_text or "")


def test_ingest_corrupt_pdf_marks_extraction_failed(test_settings: Settings, tmp_path: Path):
    pdf_path = write_corrupt_pdf(tmp_path / "bad.pdf")
    service = ResumeIngestionService(settings=test_settings)

    result = service.ingest(
        filename="bad.pdf",
        content=pdf_path.read_bytes(),
        content_type="application/pdf",
    )

    assert result.status == "extraction_failed"
    assert result.extraction_status == "failed"
    assert result.error_code == "CORRUPT_DOCUMENT"
    assert result.extracted_text is None
    assert result.resume is None


def test_ingest_with_llm_produces_structured_resume(test_settings: Settings, tmp_path: Path):
    pdf_path = write_sample_pdf(tmp_path / "jane.pdf")
    settings = test_settings.model_copy(update={"extraction_use_llm": True})
    fake = FakeLLMProvider([VALID_LLM_RESUME_JSON])
    service = ResumeIngestionService(
        settings=settings,
        structured_extractor=ResumeStructuredExtractor(settings, llm=fake),
    )

    result = service.ingest(
        filename="jane.pdf",
        content=pdf_path.read_bytes(),
        content_type="application/pdf",
    )

    assert result.status == "uploaded"
    assert result.resume is not None
    assert result.resume.skills == ["Java", "Spring Boot", "Kafka"]
    assert result.resume.experience[0].company == "Acme Corp"
