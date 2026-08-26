from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import Settings
from app.domain.scoring import ScoringComponent
from app.evaluation.artifacts import write_experiment_artifact
from app.evaluation.baselines import (
    EmbeddingBaseline,
    HybridBaseline,
    KeywordBaseline,
    LLMBaseline,
)
from app.evaluation.dataset import EvaluationDataset, load_evaluation_dataset
from app.evaluation.metrics import RankingMetrics, compute_ranking_metrics, macro_average_metrics
from app.evaluation.types import SystemRanking
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.services.normalization.service import create_skill_normalizer
from app.services.scoring.weights import ScoringWeights

SYSTEMS = ("keyword", "embedding", "llm", "hybrid")

EQUAL_WEIGHTS = ScoringWeights.from_mapping(
    {
        ScoringComponent.REQUIRED_SKILLS.value: 1 / 6,
        ScoringComponent.EXPERIENCE.value: 1 / 6,
        ScoringComponent.PROJECTS.value: 1 / 6,
        ScoringComponent.EDUCATION.value: 1 / 6,
        ScoringComponent.PREFERRED_SKILLS.value: 1 / 6,
        ScoringComponent.SEMANTIC_SIMILARITY.value: 1 / 6,
    },
    version="equal",
)


@dataclass(frozen=True)
class ExperimentConfig:
    dataset_path: Path
    systems: tuple[str, ...] = SYSTEMS
    ks: tuple[int, ...] = (1, 3, 5)
    relevance_threshold: float = 2.0
    embedding_mode: str = "fake"  # fake | live
    llm_mode: str = "stub"  # stub | live
    prompt_version: str = "candidate_evaluation_v1.txt"
    weights_profile: str = "default"  # default | equal
    experiment_id: str | None = None
    results_dir: Path | None = None


def _fake_embedding_provider() -> FakeEmbeddingProvider:
    return FakeEmbeddingProvider(
        model_name="fake-embeddings-eval",
        profile_vectors={
            "java": [1.0, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "spring": [0.95, 0.25, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "kafka": [0.9, 0.3, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0],
            "pulsar": [0.85, 0.35, 0.15, 0.0, 0.0, 0.0, 0.0, 0.0],
            "jvm": [0.88, 0.28, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0],
            "backend": [0.8, 0.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "react": [0.0, 0.0, 1.0, 0.2, 0.0, 0.0, 0.0, 0.0],
            "typescript": [0.0, 0.05, 0.95, 0.25, 0.0, 0.0, 0.0, 0.0],
            "frontend": [0.0, 0.0, 0.85, 0.4, 0.0, 0.0, 0.0, 0.0],
            "vue": [0.0, 0.0, 0.55, 0.55, 0.0, 0.0, 0.0, 0.0],
            "photoshop": [0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
            "figma": [0.0, 0.0, 0.0, 0.0, 0.95, 0.1, 0.0, 0.0],
        },
    )


def _resolve_weights(profile: str, settings: Settings) -> ScoringWeights:
    if profile == "default":
        return ScoringWeights.from_mapping(settings.scoring_weights, version="default")
    if profile == "equal":
        return EQUAL_WEIGHTS
    raise ValueError(f"Unknown weights_profile: {profile}")


def _build_stub_lookup(dataset: EvaluationDataset):
    stubs: dict[tuple[str, str], dict] = {}
    for query in dataset.queries:
        for item in query.candidates:
            if item.llm_stub_response is not None:
                stubs[(query.job.job_id, item.resume.candidate_id)] = item.llm_stub_response

    def lookup(job_id: str, candidate_id: str) -> dict | None:
        return stubs.get((job_id, candidate_id))

    return lookup


def run_system(
    system: str,
    dataset: EvaluationDataset,
    settings: Settings,
    config: ExperimentConfig,
) -> list[SystemRanking]:
    normalizer = create_skill_normalizer(settings)
    embedding_provider = (
        None if config.embedding_mode == "live" else _fake_embedding_provider()
    )
    weights = _resolve_weights(config.weights_profile, settings)
    stub_lookup = _build_stub_lookup(dataset)

    if system == "keyword":
        baseline = KeywordBaseline(normalizer=normalizer)
    elif system == "embedding":
        baseline = EmbeddingBaseline(settings, provider=embedding_provider)
    elif system == "llm":
        baseline = LLMBaseline(
            settings,
            mode=config.llm_mode,
            stub_lookup=stub_lookup,
            prompt_filename=config.prompt_version,
        )
    elif system == "hybrid":
        baseline = HybridBaseline(
            settings,
            weights=weights,
            normalizer=normalizer,
            provider=embedding_provider,
        )
    else:
        raise ValueError(f"Unknown system: {system}")

    results: list[SystemRanking] = []
    for query in dataset.queries:
        resumes = [item.resume for item in query.candidates]
        results.append(baseline.rank(query.job, resumes))
    return results


def evaluate_system_rankings(
    rankings: list[SystemRanking],
    dataset: EvaluationDataset,
    *,
    relevance_threshold: float,
    ks: list[int],
) -> dict[str, Any]:
    per_query: list[dict[str, Any]] = []
    metrics_list: list[RankingMetrics] = []

    for ranking in rankings:
        graded = dataset.graded_relevance(ranking.job_id)
        if not ranking.available:
            metrics = RankingMetrics(
                precision=None,
                recall=None,
                precision_at_k={k: None for k in ks},
                recall_at_k={k: None for k in ks},
                map=None,
                ndcg=None,
                ndcg_at_k={k: None for k in ks},
                relevant_count=sum(1 for g in graded.values() if g >= relevance_threshold),
                ranked_count=0,
                notes=(ranking.unavailable_reason or "System unavailable",),
            )
        else:
            metrics = compute_ranking_metrics(
                ranking.ranked_ids,
                graded,
                relevance_threshold=relevance_threshold,
                ks=ks,
            )
        metrics_list.append(metrics)
        per_query.append(
            {
                "job_id": ranking.job_id,
                "ranking": ranking.to_dict(),
                "metrics": metrics.to_dict(),
            }
        )

    aggregate = macro_average_metrics(metrics_list, ks=ks)
    return {
        "per_query": per_query,
        "aggregate_metrics": aggregate.to_dict(),
    }


def run_experiment(
    settings: Settings,
    config: ExperimentConfig,
) -> dict[str, Any]:
    dataset = load_evaluation_dataset(config.dataset_path)
    ks = list(config.ks)
    systems_payload: dict[str, Any] = {}

    for system in config.systems:
        if system not in SYSTEMS:
            raise ValueError(f"Unsupported system '{system}'. Choose from {SYSTEMS}")
        rankings = run_system(system, dataset, settings, config)
        systems_payload[system] = evaluate_system_rankings(
            rankings,
            dataset,
            relevance_threshold=config.relevance_threshold,
            ks=ks,
        )

    artifact = {
        "experiment_id": config.experiment_id,
        "configuration": {
            "dataset_id": dataset.dataset_id,
            "dataset_version": dataset.version,
            "dataset_path": str(config.dataset_path),
            "systems": list(config.systems),
            "ks": ks,
            "relevance_threshold": config.relevance_threshold,
            "embedding_mode": config.embedding_mode,
            "embedding_model": (
                settings.embedding_model
                if config.embedding_mode == "live"
                else "fake-embeddings-eval"
            ),
            "llm_mode": config.llm_mode,
            "llm_model": settings.llm_model if config.llm_mode == "live" else "stub",
            "prompt_version": config.prompt_version,
            "weights_profile": config.weights_profile,
            "app_version": settings.app_version,
        },
        "systems": systems_payload,
        "notes": [
            "Metrics are computed from system rankings against hand-labeled relevance.",
            "Unavailable values are reported as null; results are not manufactured.",
        ],
    }

    path = write_experiment_artifact(
        artifact,
        results_dir=config.results_dir,
        experiment_id=config.experiment_id,
    )
    artifact["artifact_path"] = str(path)
    path.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return artifact
