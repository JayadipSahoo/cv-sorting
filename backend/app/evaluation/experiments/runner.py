from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import Settings
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.evaluation.baselines.llm import LLMBaseline, score_from_evaluation
from app.evaluation.dataset import default_dataset_path, load_evaluation_dataset
from app.evaluation.experiments.extraction_quality import (
    score_job_extraction,
    score_resume_extraction,
)
from app.evaluation.experiments.ollama_probe import list_ollama_models
from app.evaluation.experiments.resources import sample_max_rss_kb
from app.evaluation.experiments.tables import flatten_run_rows, write_comparison_csv, write_json
from app.evaluation.experiments.timing import TimedLLMProvider
from app.evaluation.metrics import compute_ranking_metrics, macro_average_metrics
from app.providers.llm.exceptions import LLMUnavailableError
from app.providers.llm.fake import FakeLLMProvider
from app.providers.llm.factory import create_llm_provider
from app.services.extraction.job_extractor import JobStructuredExtractor
from app.services.extraction.resume_extractor import ResumeStructuredExtractor
from app.services.matching.llm_evaluator import CandidateLLMEvaluator


PROMPT_PAIRS = (
    {
        "id": "v1",
        "candidate_prompt": "candidate_evaluation_v1.txt",
        "resume_prompt": "resume_extraction_v1.txt",
        "job_prompt": "job_extraction_v1.txt",
    },
    {
        "id": "v2",
        "candidate_prompt": "candidate_evaluation_v2.txt",
        "resume_prompt": "resume_extraction_v2.txt",
        "job_prompt": "job_extraction_v2.txt",
    },
)


@dataclass(frozen=True)
class ExperimentMatrixConfig:
    mode: str = "offline"  # offline | live
    models: tuple[str, ...] = ()
    prompt_ids: tuple[str, ...] = ("v1", "v2")
    dataset_path: Path | None = None
    extraction_cases_path: Path | None = None
    results_dir: Path | None = None
    experiment_id: str | None = None
    ks: tuple[int, ...] = (1, 3, 5)
    relevance_threshold: float = 2.0
    fake_delay_seconds: float = 0.002


def _repo_path(*parts: str) -> Path:
    return Path(__file__).resolve().parents[4].joinpath(*parts)


def _default_extraction_cases_path() -> Path:
    candidates = [
        Path("data/evaluation/experiments/extraction_cases.json"),
        Path("../data/evaluation/experiments/extraction_cases.json"),
        _repo_path("data", "evaluation", "experiments", "extraction_cases.json"),
    ]
    for path in candidates:
        if path.is_file():
            return path.resolve()
    raise FileNotFoundError("extraction_cases.json not found")


def _load_extraction_cases(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _with_model(settings: Settings, model: str) -> Settings:
    return Settings(**{**settings.model_dump(), "llm_model": model, "extraction_use_llm": True})


def _experiment_settings(settings: Settings) -> Settings:
    """Ensure LLM extraction is enabled for measured prompt comparisons."""
    return Settings(**{**settings.model_dump(), "extraction_use_llm": True})


def _measure_ranking_offline(
    settings: Settings,
    *,
    prompt_filename: str,
    dataset_path: Path,
    relevance_threshold: float,
    ks: list[int],
    model_label: str,
    delay_seconds: float,
) -> tuple[dict[str, Any], TimedLLMProvider]:
    dataset = load_evaluation_dataset(dataset_path)
    stubs = {
        (q.job.job_id, c.resume.candidate_id): c.llm_stub_response
        for q in dataset.queries
        for c in q.candidates
        if c.llm_stub_response is not None
    }
    ledger = TimedLLMProvider(
        FakeLLMProvider([], model_name=model_label),
        model_label=model_label,
    )

    metrics_list = []
    ranking_rows = []
    for query in dataset.queries:
        rankings: list[tuple[str, float | None]] = []
        for item in query.candidates:
            stub = stubs.get((query.job.job_id, item.resume.candidate_id))
            if stub is None:
                rankings.append((item.resume.candidate_id, None))
                continue
            wrapped = TimedLLMProvider(
                FakeLLMProvider(
                    [json.dumps(stub)] * (settings.llm_max_retries + 2),
                    delay_seconds=delay_seconds,
                    model_name=model_label,
                ),
                model_label=model_label,
            )
            result = CandidateLLMEvaluator(
                settings,
                llm=wrapped,
                prompt_filename=prompt_filename,
            ).evaluate(item.resume, query.job)
            ledger.calls.extend(wrapped.calls)
            score = (
                score_from_evaluation(result.evaluation)
                if result.evaluation is not None
                else None
            )
            rankings.append((item.resume.candidate_id, score))

        ordered = sorted(
            [row for row in rankings if row[1] is not None],
            key=lambda row: (-(row[1] or 0.0), row[0]),
        )
        ranked_ids = [cid for cid, _ in ordered]
        metrics = compute_ranking_metrics(
            ranked_ids,
            dataset.graded_relevance(query.job.job_id),
            relevance_threshold=relevance_threshold,
            ks=ks,
        )
        metrics_list.append(metrics)
        ranking_rows.append({"job_id": query.job.job_id, "ranked_ids": ranked_ids})

    aggregate = macro_average_metrics(metrics_list, ks=ks)
    return {
        "status": "measured",
        "map": aggregate.map,
        "ndcg": aggregate.ndcg,
        "precision": aggregate.precision,
        "recall": aggregate.recall,
        "precision_at_k": {str(k): v for k, v in aggregate.precision_at_k.items()},
        "recall_at_k": {str(k): v for k, v in aggregate.recall_at_k.items()},
        "queries": ranking_rows,
        "notes": list(aggregate.notes),
    }, ledger


def _measure_ranking_live(
    settings: Settings,
    *,
    model: str,
    prompt_filename: str,
    dataset_path: Path,
    relevance_threshold: float,
    ks: list[int],
) -> tuple[dict[str, Any], TimedLLMProvider]:
    dataset = load_evaluation_dataset(dataset_path)
    live_settings = _with_model(settings, model)
    timed = TimedLLMProvider(create_llm_provider(live_settings), model_label=model)
    baseline = LLMBaseline(
        live_settings,
        mode="live",
        llm=timed,
        prompt_filename=prompt_filename,
    )

    metrics_list = []
    ranking_rows = []
    for query in dataset.queries:
        ranking = baseline.rank(query.job, [c.resume for c in query.candidates])
        metrics = compute_ranking_metrics(
            ranking.ranked_ids if ranking.available else [],
            dataset.graded_relevance(query.job.job_id),
            relevance_threshold=relevance_threshold,
            ks=ks,
        )
        metrics_list.append(metrics)
        ranking_rows.append(
            {
                "job_id": query.job.job_id,
                "ranked_ids": ranking.ranked_ids if ranking.available else [],
                "unavailable_reason": ranking.unavailable_reason,
            }
        )

    aggregate = macro_average_metrics(metrics_list, ks=ks)
    status = "measured" if any(m.map is not None for m in metrics_list) else "unavailable"
    return {
        "status": status,
        "map": aggregate.map,
        "ndcg": aggregate.ndcg,
        "precision": aggregate.precision,
        "recall": aggregate.recall,
        "precision_at_k": {str(k): v for k, v in aggregate.precision_at_k.items()},
        "recall_at_k": {str(k): v for k, v in aggregate.recall_at_k.items()},
        "queries": ranking_rows,
        "notes": list(aggregate.notes),
    }, timed


def _run_resume_case(
    settings: Settings,
    *,
    mode: str,
    model_label: str,
    resume_prompt: str,
    case: dict[str, Any],
    delay_seconds: float,
    ledger: TimedLLMProvider,
) -> dict[str, Any]:
    if mode == "offline":
        stub = case.get("stub_llm_response")
        if stub is None:
            return {
                "case_id": case["case_id"],
                "status": "unavailable",
                "reason": "missing stub_llm_response",
            }
        provider = TimedLLMProvider(
            FakeLLMProvider(
                [json.dumps(stub)] * (settings.llm_max_retries + 2),
                delay_seconds=delay_seconds,
                model_name=model_label,
            ),
            model_label=model_label,
        )
        extractor = ResumeStructuredExtractor(
            settings,
            llm=provider,
            prompt_filename=resume_prompt,
        )
    else:
        live_settings = _with_model(settings, model_label)
        provider = TimedLLMProvider(
            create_llm_provider(live_settings),
            model_label=model_label,
        )
        extractor = ResumeStructuredExtractor(
            live_settings,
            llm=provider,
            prompt_filename=resume_prompt,
        )

    result = extractor.extract(candidate_id=case["case_id"], raw_text=case["text"])
    ledger.calls.extend(provider.calls)
    if result.resume is None:
        return {
            "case_id": case["case_id"],
            "status": "unavailable",
            "reason": result.error,
        }

    resume = result.resume
    quality = score_resume_extraction(
        name=resume.name,
        skills=resume.skills,
        companies=[exp.company for exp in resume.experience],
        project_names=[proj.name for proj in resume.projects],
        expected=case.get("expected") or {},
        forbidden_skills=case.get("forbidden_skills"),
        forbidden_names=case.get("forbidden_names"),
    )
    return {
        "case_id": case["case_id"],
        "status": "measured",
        "quality": quality,
        "injection_case": bool(case.get("forbidden_skills") or case.get("forbidden_names")),
    }


def _run_job_case(
    settings: Settings,
    *,
    mode: str,
    model_label: str,
    job_prompt: str,
    case: dict[str, Any],
    delay_seconds: float,
    ledger: TimedLLMProvider,
) -> dict[str, Any]:
    if mode == "offline":
        stub = case.get("stub_llm_response")
        if stub is None:
            return {
                "case_id": case["case_id"],
                "status": "unavailable",
                "reason": "missing stub_llm_response",
            }
        provider = TimedLLMProvider(
            FakeLLMProvider(
                [json.dumps(stub)] * (settings.llm_max_retries + 2),
                delay_seconds=delay_seconds,
                model_name=model_label,
            ),
            model_label=model_label,
        )
        extractor = JobStructuredExtractor(
            settings,
            llm=provider,
            prompt_filename=job_prompt,
        )
    else:
        live_settings = _with_model(settings, model_label)
        provider = TimedLLMProvider(
            create_llm_provider(live_settings),
            model_label=model_label,
        )
        extractor = JobStructuredExtractor(
            live_settings,
            llm=provider,
            prompt_filename=job_prompt,
        )

    result = extractor.extract(job_id=case["case_id"], raw_text=case["text"])
    ledger.calls.extend(provider.calls)
    if result.job is None:
        return {
            "case_id": case["case_id"],
            "status": "unavailable",
            "reason": result.error,
        }

    job = result.job
    quality = score_job_extraction(
        title=job.title,
        required_skills=job.required_skills,
        preferred_skills=job.preferred_skills,
        experience_required_years=job.experience_required_years,
        expected=case.get("expected") or {},
    )
    return {
        "case_id": case["case_id"],
        "status": "measured",
        "quality": quality,
        "injection_case": False,
    }


def _measure_extraction(
    settings: Settings,
    *,
    mode: str,
    model_label: str,
    resume_prompt: str,
    job_prompt: str,
    cases: dict[str, Any],
    delay_seconds: float,
    ledger: TimedLLMProvider,
) -> dict[str, Any]:
    qualities: list[float] = []
    case_rows: list[dict[str, Any]] = []
    injection_passes = 0
    injection_total = 0

    for case in cases.get("resume_cases") or []:
        row = _run_resume_case(
            settings,
            mode=mode,
            model_label=model_label,
            resume_prompt=resume_prompt,
            case=case,
            delay_seconds=delay_seconds,
            ledger=ledger,
        )
        case_rows.append(row)
        if row.get("status") != "measured":
            continue
        quality = row["quality"]
        qualities.append(float(quality["quality_score"]))
        if row.get("injection_case"):
            injection_total += 1
            if not quality["forbidden_content_hit"]:
                injection_passes += 1

    for case in cases.get("job_cases") or []:
        row = _run_job_case(
            settings,
            mode=mode,
            model_label=model_label,
            job_prompt=job_prompt,
            case=case,
            delay_seconds=delay_seconds,
            ledger=ledger,
        )
        case_rows.append(row)
        if row.get("status") == "measured":
            qualities.append(float(row["quality"]["quality_score"]))

    return {
        "status": "measured" if qualities else "unavailable",
        "quality_mean": (sum(qualities) / len(qualities)) if qualities else None,
        "cases": case_rows,
        "injection_pass_rate": (
            injection_passes / injection_total if injection_total else None
        ),
        "injection_cases": injection_total,
    }


def _measure_robustness_offline(
    settings: Settings,
    *,
    prompt_filename: str,
    model_label: str,
) -> dict[str, Any]:
    resume = Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java", "Spring Boot", "Kafka"],
    )
    job = JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka"],
        preferred_skills=["Docker"],
    )
    checks: list[dict[str, Any]] = []

    malformed = CandidateLLMEvaluator(
        settings,
        llm=FakeLLMProvider(
            ["not-json"] * (settings.llm_max_retries + 2),
            model_name=model_label,
        ),
        prompt_filename=prompt_filename,
    ).evaluate(resume, job)
    checks.append(
        {
            "name": "malformed_json",
            "passed": malformed.status == "failed" and malformed.evaluation is None,
            "detail": malformed.error,
        }
    )

    unavailable = CandidateLLMEvaluator(
        settings,
        llm=FakeLLMProvider(error=LLMUnavailableError("simulated timeout")),
        prompt_filename=prompt_filename,
    ).evaluate(resume, job)
    checks.append(
        {
            "name": "llm_timeout",
            "passed": unavailable.status == "failed" and unavailable.evaluation is None,
            "detail": unavailable.error,
        }
    )

    empty = Resume(candidate_id="EMPTY", name="Empty Candidate")
    sparse_job = JobDescription(job_id="J", title="Engineer", required_skills=["Java"])
    stub = {
        "requirement_scores": [
            {
                "requirement": "Java",
                "score": None,
                "evidence": None,
                "missing_data": True,
                "missing_reason": "No Java experience listed in candidate data",
            }
        ],
        "strengths": [],
        "gaps": ["No Java experience listed"],
        "recommendation": "Poor Match",
    }
    empty_result = CandidateLLMEvaluator(
        settings,
        llm=FakeLLMProvider(
            [json.dumps(stub)] * (settings.llm_max_retries + 2),
            model_name=model_label,
        ),
        prompt_filename=prompt_filename,
    ).evaluate(empty, sparse_job)
    checks.append(
        {
            "name": "missing_sections",
            "passed": empty_result.status == "evaluated"
            and empty_result.evaluation is not None
            and all(s.missing_data for s in empty_result.evaluation.requirement_scores),
            "detail": empty_result.error,
        }
    )

    passed = sum(1 for item in checks if item["passed"])
    return {
        "status": "measured",
        "pass_rate": passed / len(checks) if checks else None,
        "checks": checks,
    }


def _derive_conclusions(runs: list[dict[str, Any]], *, mode: str) -> list[str]:
    if not runs:
        return ["No runs completed; no conclusions available."]

    conclusions: list[str] = []
    measured_rank = [r for r in runs if (r.get("ranking") or {}).get("map") is not None]
    if measured_rank:
        best = max(measured_rank, key=lambda r: r["ranking"]["map"])
        conclusions.append(
            f"Best measured ranking MAP: {best['ranking']['map']:.4f} "
            f"(model={best['model']}, prompt={best['candidate_prompt']})."
        )
    else:
        conclusions.append("Ranking MAP unavailable for all runs.")

    measured_ext = [
        r for r in runs if (r.get("extraction") or {}).get("quality_mean") is not None
    ]
    if measured_ext:
        best_e = max(measured_ext, key=lambda r: r["extraction"]["quality_mean"])
        conclusions.append(
            f"Best measured extraction quality_mean: "
            f"{best_e['extraction']['quality_mean']:.4f} "
            f"(model={best_e['model']}, resume_prompt={best_e['resume_prompt']})."
        )
    else:
        conclusions.append("Extraction quality unavailable for all runs.")

    measured_lat = [
        r for r in runs if (r.get("latency") or {}).get("latency_ms_mean") is not None
    ]
    if measured_lat:
        fastest = min(measured_lat, key=lambda r: r["latency"]["latency_ms_mean"])
        conclusions.append(
            f"Lowest measured mean latency: "
            f"{fastest['latency']['latency_ms_mean']:.2f} ms "
            f"(model={fastest['model']}, prompt={fastest['candidate_prompt']})."
        )
    else:
        conclusions.append("Latency unavailable for all runs.")

    if mode == "offline":
        conclusions.append(
            "Offline conclusions apply to stub/fake providers only; "
            "re-run with --mode live when Ollama models are available."
        )
    return conclusions


def run_model_prompt_experiments(
    settings: Settings,
    config: ExperimentMatrixConfig,
) -> dict[str, Any]:
    settings = _experiment_settings(settings)
    dataset_path = config.dataset_path or default_dataset_path()
    cases_path = config.extraction_cases_path or _default_extraction_cases_path()
    results_dir = config.results_dir or _repo_path(
        "data", "evaluation", "experiments", "results"
    )
    results_dir.mkdir(parents=True, exist_ok=True)
    experiment_id = config.experiment_id or f"model_prompt_{uuid.uuid4().hex[:8]}"
    cases = _load_extraction_cases(cases_path)
    ollama = list_ollama_models(settings)
    prompt_configs = [p for p in PROMPT_PAIRS if p["id"] in config.prompt_ids]

    if config.mode == "live":
        models = list(config.models) or list(ollama.get("models") or [])
        if not models:
            artifact = {
                "experiment_id": experiment_id,
                "mode": "live",
                "status": "unavailable",
                "reason": "No local Ollama models available; refusing to invent results",
                "ollama": ollama,
                "runs": [],
                "conclusions": [
                    "Live model comparison unavailable because Ollama reported no models."
                ],
            }
            json_path = write_json(results_dir / f"{experiment_id}.json", artifact)
            csv_path = write_comparison_csv(results_dir / f"{experiment_id}.csv", [])
            artifact["artifact_json"] = str(json_path)
            artifact["artifact_csv"] = str(csv_path)
            write_json(json_path, artifact)
            return artifact
    else:
        models = list(config.models) or ["fake-offline"]

    runs: list[dict[str, Any]] = []
    for model in models:
        for prompt in prompt_configs:
            run_id = f"{model}__{prompt['id']}"
            notes: list[str] = []

            if config.mode == "offline":
                ranking, ledger = _measure_ranking_offline(
                    settings,
                    prompt_filename=prompt["candidate_prompt"],
                    dataset_path=dataset_path,
                    relevance_threshold=config.relevance_threshold,
                    ks=list(config.ks),
                    model_label=model,
                    delay_seconds=config.fake_delay_seconds,
                )
                extraction = _measure_extraction(
                    settings,
                    mode="offline",
                    model_label=model,
                    resume_prompt=prompt["resume_prompt"],
                    job_prompt=prompt["job_prompt"],
                    cases=cases,
                    delay_seconds=config.fake_delay_seconds,
                    ledger=ledger,
                )
                notes.append(
                    "Offline mode uses dataset stubs and FakeLLMProvider; "
                    "latency reflects stub delay, not a live model."
                )
            else:
                ranking, ledger = _measure_ranking_live(
                    settings,
                    model=model,
                    prompt_filename=prompt["candidate_prompt"],
                    dataset_path=dataset_path,
                    relevance_threshold=config.relevance_threshold,
                    ks=list(config.ks),
                )
                extraction = _measure_extraction(
                    settings,
                    mode="live",
                    model_label=model,
                    resume_prompt=prompt["resume_prompt"],
                    job_prompt=prompt["job_prompt"],
                    cases=cases,
                    delay_seconds=0.0,
                    ledger=ledger,
                )
                notes.append("Live ranking/extraction measured against local Ollama model.")

            robustness = _measure_robustness_offline(
                settings,
                prompt_filename=prompt["candidate_prompt"],
                model_label=model,
            )
            # Fold injection robustness from extraction cases into robustness summary
            if extraction.get("injection_pass_rate") is not None:
                robustness = {
                    **robustness,
                    "injection_pass_rate": extraction["injection_pass_rate"],
                    "pass_rate": (
                        (
                            (robustness["pass_rate"] or 0)
                            + (extraction["injection_pass_rate"] or 0)
                        )
                        / 2
                        if robustness.get("pass_rate") is not None
                        else extraction["injection_pass_rate"]
                    ),
                }

            resources = sample_max_rss_kb()
            runs.append(
                {
                    "run_id": run_id,
                    "mode": config.mode,
                    "model": model,
                    "candidate_prompt": prompt["candidate_prompt"],
                    "resume_prompt": prompt["resume_prompt"],
                    "job_prompt": prompt["job_prompt"],
                    "ranking": ranking,
                    "extraction": extraction,
                    "latency": ledger.latency_summary(),
                    "resources": resources.to_dict(),
                    "robustness": robustness,
                    "notes": notes,
                }
            )

    artifact = {
        "experiment_id": experiment_id,
        "mode": config.mode,
        "status": "measured",
        "configuration": {
            "dataset_path": str(dataset_path),
            "extraction_cases_path": str(cases_path),
            "models": models,
            "prompt_ids": list(config.prompt_ids),
            "ks": list(config.ks),
            "relevance_threshold": config.relevance_threshold,
            "fake_delay_seconds": (
                config.fake_delay_seconds if config.mode == "offline" else None
            ),
        },
        "ollama": ollama,
        "runs": runs,
        "conclusions": _derive_conclusions(runs, mode=config.mode),
    }

    json_path = write_json(results_dir / f"{experiment_id}.json", artifact)
    csv_path = write_comparison_csv(
        results_dir / f"{experiment_id}.csv",
        flatten_run_rows(runs),
    )
    artifact["artifact_json"] = str(json_path)
    artifact["artifact_csv"] = str(csv_path)
    write_json(json_path, artifact)
    return artifact
