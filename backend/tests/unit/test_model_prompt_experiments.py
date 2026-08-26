import json
from pathlib import Path

from app.config import Settings
from app.evaluation.experiments.extraction_quality import (
    score_job_extraction,
    score_resume_extraction,
)
from app.evaluation.experiments.runner import ExperimentMatrixConfig, run_model_prompt_experiments
from app.evaluation.experiments.tables import flatten_run_rows, write_comparison_csv


def test_extraction_quality_scores_expected_overlap():
    quality = score_resume_extraction(
        name="Jane Doe",
        skills=["Java", "Kafka"],
        companies=["Acme Corp"],
        project_names=["Order Processing System"],
        expected={
            "name": "Jane Doe",
            "skills": ["Java", "Spring Boot", "Kafka"],
            "companies": ["Acme Corp"],
            "project_names": ["Order Processing System"],
        },
    )
    assert quality["name_match"] is True
    assert quality["skills"]["recall"] == 2 / 3
    assert quality["forbidden_content_hit"] is False

    job_quality = score_job_extraction(
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka"],
        preferred_skills=["Docker"],
        experience_required_years=3,
        expected={
            "title": "Backend Engineer",
            "required_skills": ["Java", "Spring Boot", "Kafka"],
            "preferred_skills": ["Docker", "AWS"],
            "experience_required_years": 3,
        },
    )
    assert job_quality["title_match"] is True
    assert job_quality["years_match"] is True


def test_offline_model_prompt_experiments_write_artifacts(
    test_settings: Settings,
    tmp_path: Path,
):
    repo = Path(__file__).resolve().parents[3]
    artifact = run_model_prompt_experiments(
        test_settings,
        ExperimentMatrixConfig(
            mode="offline",
            models=("fake-offline",),
            prompt_ids=("v1", "v2"),
            dataset_path=repo / "data" / "evaluation" / "dataset_v1.json",
            extraction_cases_path=(
                repo / "data" / "evaluation" / "experiments" / "extraction_cases.json"
            ),
            results_dir=tmp_path,
            experiment_id="unit_model_prompt",
            fake_delay_seconds=0.0,
        ),
    )
    assert artifact["status"] == "measured"
    assert Path(artifact["artifact_json"]).is_file()
    assert Path(artifact["artifact_csv"]).is_file()
    assert len(artifact["runs"]) == 2
    for run in artifact["runs"]:
        assert run["ranking"]["map"] is not None
        assert run["extraction"]["quality_mean"] is not None
        assert run["latency"]["status"] == "measured"
        assert run["robustness"]["pass_rate"] is not None

    payload = json.loads(Path(artifact["artifact_json"]).read_text(encoding="utf-8"))
    assert payload["conclusions"]
    assert "unavailable" not in payload["conclusions"][0].lower() or "best measured" in payload[
        "conclusions"
    ][0].lower()


def test_live_mode_without_models_reports_unavailable(
    test_settings: Settings,
    tmp_path: Path,
    monkeypatch,
):
    from app.evaluation.experiments import runner as runner_mod

    monkeypatch.setattr(
        runner_mod,
        "list_ollama_models",
        lambda settings: {
            "available": False,
            "models": [],
            "error": "connection refused",
            "status": "unavailable",
        },
    )
    artifact = run_model_prompt_experiments(
        test_settings,
        ExperimentMatrixConfig(
            mode="live",
            models=(),
            prompt_ids=("v1",),
            results_dir=tmp_path,
            experiment_id="unit_live_unavailable",
        ),
    )
    assert artifact["status"] == "unavailable"
    assert artifact["runs"] == []


def test_csv_flatten_marks_null_as_unavailable(tmp_path: Path):
    rows = flatten_run_rows(
        [
            {
                "run_id": "r1",
                "mode": "offline",
                "model": "fake",
                "candidate_prompt": "candidate_evaluation_v1.txt",
                "resume_prompt": "resume_extraction_v1.txt",
                "job_prompt": "job_extraction_v1.txt",
                "ranking": {"map": None, "ndcg": None, "status": "unavailable"},
                "extraction": {"quality_mean": 1.0, "status": "measured"},
                "latency": {"latency_ms_mean": 12.5, "status": "measured"},
                "resources": {"max_rss_kb": 100, "status": "measured"},
                "robustness": {"pass_rate": 1.0, "status": "measured"},
                "notes": ["note"],
            }
        ]
    )
    path = write_comparison_csv(tmp_path / "out.csv", rows)
    text = path.read_text(encoding="utf-8")
    assert "unavailable" in text
    assert "1.000000" in text
