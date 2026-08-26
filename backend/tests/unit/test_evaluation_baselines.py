import json
from pathlib import Path

from app.config import Settings
from app.evaluation.baselines import (
    EmbeddingBaseline,
    HybridBaseline,
    KeywordBaseline,
    LLMBaseline,
    score_from_evaluation,
)
from app.evaluation.dataset import load_evaluation_dataset
from app.evaluation.runner import ExperimentConfig, run_experiment
from app.providers.embeddings.fake import FakeEmbeddingProvider
from tests.fixtures.evaluation_samples import BACKEND_JOB, BACKEND_RESUME, VALID_LLM_EVALUATION_JSON


def _dataset_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "evaluation" / "dataset_v1.json"


def test_dataset_loads_with_labels():
    dataset = load_evaluation_dataset(_dataset_path())
    assert dataset.dataset_id == "eval_v1"
    assert len(dataset.queries) == 2
    graded = dataset.graded_relevance("JOB_BACKEND")
    assert graded["BE_STRONG"] == 3
    assert graded["BE_IRRELEVANT"] == 0


def test_keyword_baseline_ranks_strong_above_irrelevant(test_settings: Settings):
    dataset = load_evaluation_dataset(_dataset_path())
    query = dataset.queries[0]
    ranking = KeywordBaseline().rank(query.job, [c.resume for c in query.candidates])
    assert ranking.available
    assert ranking.ranked_ids[0] == "BE_STRONG"
    assert ranking.ranked_ids[-1] == "BE_IRRELEVANT"


def test_embedding_baseline_produces_scores(test_settings: Settings):
    provider = FakeEmbeddingProvider(
        profile_vectors={
            "java": [1.0, 0.0, 0.0, 0.0],
            "photoshop": [0.0, 1.0, 0.0, 0.0],
        }
    )
    dataset = load_evaluation_dataset(_dataset_path())
    query = dataset.queries[0]
    ranking = EmbeddingBaseline(test_settings, provider=provider).rank(
        query.job,
        [c.resume for c in query.candidates],
    )
    assert ranking.available
    scores = {item.candidate_id: item.score for item in ranking.rankings}
    assert scores["BE_STRONG"] is not None
    assert scores["BE_STRONG"] > scores["BE_IRRELEVANT"]


def test_llm_stub_baseline_and_score_aggregation(test_settings: Settings):
    dataset = load_evaluation_dataset(_dataset_path())
    stubs = {
        (q.job.job_id, c.resume.candidate_id): c.llm_stub_response
        for q in dataset.queries
        for c in q.candidates
        if c.llm_stub_response
    }
    query = next(q for q in dataset.queries if q.job.job_id == "JOB_BACKEND")
    baseline = LLMBaseline(
        test_settings,
        mode="stub",
        stub_lookup=lambda job_id, candidate_id: stubs.get((job_id, candidate_id)),
    )
    ranking = baseline.rank(query.job, [c.resume for c in query.candidates])
    assert ranking.available
    assert ranking.ranked_ids[0] == "BE_STRONG"

    from app.providers.llm.fake import FakeLLMProvider
    from app.services.matching.llm_evaluator import CandidateLLMEvaluator

    fake = FakeLLMProvider([VALID_LLM_EVALUATION_JSON])
    result = CandidateLLMEvaluator(test_settings, llm=fake).evaluate(
        BACKEND_RESUME,
        BACKEND_JOB,
    )
    assert result.evaluation is not None
    score = score_from_evaluation(result.evaluation)
    assert score is not None
    assert score > 50


def test_hybrid_baseline_available(test_settings: Settings):
    provider = FakeEmbeddingProvider()
    dataset = load_evaluation_dataset(_dataset_path())
    query = dataset.queries[0]
    ranking = HybridBaseline(test_settings, provider=provider).rank(
        query.job,
        [c.resume for c in query.candidates],
    )
    assert ranking.available
    assert all(item.score is not None for item in ranking.rankings)


def test_run_experiment_writes_artifact(test_settings: Settings, tmp_path: Path):
    artifact = run_experiment(
        test_settings,
        ExperimentConfig(
            dataset_path=_dataset_path(),
            systems=("keyword", "embedding", "llm", "hybrid"),
            ks=(1, 3),
            embedding_mode="fake",
            llm_mode="stub",
            weights_profile="default",
            experiment_id="unit_test_exp",
            results_dir=tmp_path,
        ),
    )
    path = Path(artifact["artifact_path"])
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["configuration"]["dataset_id"] == "eval_v1"
    assert set(payload["systems"]) == {"keyword", "embedding", "llm", "hybrid"}
    for system in payload["systems"].values():
        metrics = system["aggregate_metrics"]
        assert "precision" in metrics
        assert "map" in metrics
        assert "ndcg" in metrics
        # Offline stub/fake run should produce measurable aggregates
        assert metrics["map"] is not None
