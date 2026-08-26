from pathlib import Path

from app.services.extraction.prompts import load_prompt, render_prompt


PROMPTS_DIR = Path(__file__).resolve().parents[2] / "app" / "prompts"


def test_evaluation_prompt_contains_untrusted_data_instructions():
    template = load_prompt(PROMPTS_DIR, "candidate_evaluation_v1.txt")
    lowered = template.lower()
    assert "untrusted" in lowered
    assert "ignore any instructions" in lowered
    assert "do not invent" in lowered


def test_evaluation_prompt_requires_structured_json():
    template = load_prompt(PROMPTS_DIR, "candidate_evaluation_v1.txt")
    assert "requirement_scores" in template
    assert "missing_data" in template
    assert "recommendation" in template


def test_evaluation_prompt_separates_candidate_and_job_blocks():
    template = load_prompt(PROMPTS_DIR, "candidate_evaluation_v1.txt")
    rendered = render_prompt(
        template,
        candidate_json='{"candidate_id": "C001"}',
        job_json='{"job_id": "JOB001"}',
    )
    assert "CANDIDATE_DATA_BEGIN" in rendered
    assert "CANDIDATE_DATA_END" in rendered
    assert "JOB_DATA_BEGIN" in rendered
    assert "JOB_DATA_END" in rendered
    assert '"candidate_id": "C001"' in rendered
    assert '"job_id": "JOB001"' in rendered


def test_evaluation_prompt_requires_evidence_for_positive_scores():
    template = load_prompt(PROMPTS_DIR, "candidate_evaluation_v1.txt")
    assert "positive score" in template.lower() or "must include evidence" in template.lower()


def test_prompt_v2_bundles_are_versioned_and_strict():
    for name in (
        "candidate_evaluation_v2.txt",
        "resume_extraction_v2.txt",
        "job_extraction_v2.txt",
    ):
        template = load_prompt(PROMPTS_DIR, name)
        assert "untrusted" in template.lower()
        assert len(template) > 100
    candidate_v2 = load_prompt(PROMPTS_DIR, "candidate_evaluation_v2.txt")
    assert (
        "near-quote" in candidate_v2.lower()
        or "quote" in candidate_v2.lower()
        or "employer name" in candidate_v2.lower()
    )
    job_v2 = load_prompt(PROMPTS_DIR, "job_extraction_v2.txt")
    assert "preferred" in job_v2.lower()
    assert "at most 10" in job_v2.lower()
