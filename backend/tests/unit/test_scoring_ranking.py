import pytest

from app.domain.evaluation import Recommendation
from app.domain.job import JobDescription
from app.domain.resume import Education, Experience, Project, Resume
from app.domain.scoring import ScoringComponent
from app.services.ranking.engine import RankingEngine
from app.services.scoring.engine import (
    HybridScoreEngine,
    overall_from_components,
    recommendation_from_score,
)
from app.services.scoring.weights import ScoringWeights, WeightValidationError


def _job() -> JobDescription:
    return JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka"],
        preferred_skills=["Docker", "AWS"],
        experience_required_years=3,
        education_requirements=["Computer Science"],
        responsibilities=["Build APIs"],
    )


def _strong_resume() -> Resume:
    return Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java", "Spring Boot", "Kafka", "Docker"],
        experience=[
            Experience(
                company="Acme",
                role="Backend Engineer",
                years=4,
                skills=["Java", "Kafka"],
            )
        ],
        projects=[
            Project(
                name="Orders",
                technologies=["Java", "Spring Boot", "Kafka"],
            )
        ],
        education=[
            Education(degree="B.Tech", field="Computer Science", institution="State U")
        ],
    )


def _weak_resume() -> Resume:
    return Resume(
        candidate_id="C002",
        name="John Smith",
        skills=["SEO", "Content Writing"],
        experience=[
            Experience(company="Brand Co", role="Marketer", years=2)
        ],
    )


def test_default_weights_sum_to_one():
    weights = ScoringWeights.defaults()
    assert abs(sum(weights.values.values()) - 1.0) < 0.001


def test_weight_validation_rejects_bad_sum():
    with pytest.raises(WeightValidationError):
        ScoringWeights.from_mapping(
            {
                "required_skills": 0.5,
                "experience": 0.5,
                "projects": 0.5,
                "education": 0.0,
                "preferred_skills": 0.0,
                "semantic_similarity": 0.0,
            }
        )


def test_weight_validation_rejects_unknown_component():
    with pytest.raises(WeightValidationError):
        ScoringWeights.from_mapping({"llm_magic": 1.0}, require_all=False)


def test_weight_renormalization_excludes_missing_components():
    weights = ScoringWeights.defaults()
    effective = weights.renormalize(
        {
            ScoringComponent.REQUIRED_SKILLS,
            ScoringComponent.EXPERIENCE,
        }
    )
    assert abs(sum(effective.values()) - 1.0) < 0.001
    assert ScoringComponent.SEMANTIC_SIMILARITY not in effective
    assert effective[ScoringComponent.REQUIRED_SKILLS] > effective[ScoringComponent.EXPERIENCE]


def test_score_calculation_for_strong_candidate():
    engine = HybridScoreEngine()
    result = engine.score(_strong_resume(), _job(), semantic_similarity=0.9)

    assert result.overall_score >= 80
    assert result.recommendation == Recommendation.STRONG_MATCH
    required = next(
        c for c in result.component_scores if c.component == ScoringComponent.REQUIRED_SKILLS
    )
    assert required.raw_score == 100
    assert required.included is True


def test_overall_score_reproducible_from_component_scores():
    engine = HybridScoreEngine()
    result = engine.score(_strong_resume(), _job(), semantic_similarity=0.85)
    recomputed = overall_from_components(result.component_scores)
    assert recomputed == result.overall_score


def test_missing_component_data_is_excluded_and_renormalized():
    resume = Resume(
        candidate_id="C003",
        name="Partial Candidate",
        skills=["Java", "Spring Boot", "Kafka"],
    )
    job = JobDescription(
        job_id="JOB002",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka"],
        # no preferred, experience, education
    )
    engine = HybridScoreEngine()
    result = engine.score(resume, job, semantic_similarity=None)

    missing = [c for c in result.component_scores if not c.included]
    included = [c for c in result.component_scores if c.included]

    assert any(c.component == ScoringComponent.EXPERIENCE for c in missing)
    assert any(c.component == ScoringComponent.SEMANTIC_SIMILARITY for c in missing)
    assert abs(sum(c.weight for c in included) - 1.0) < 0.001
    assert result.overall_score == overall_from_components(result.component_scores)


def test_weak_candidate_ranks_below_strong():
    engine = HybridScoreEngine()
    strong = engine.score(_strong_resume(), _job(), semantic_similarity=0.9)
    weak = engine.score(_weak_resume(), _job(), semantic_similarity=0.1)
    assert strong.overall_score > weak.overall_score


def test_ranking_order_by_score_descending():
    engine = HybridScoreEngine()
    ranker = RankingEngine()
    strong = engine.score(_strong_resume(), _job(), semantic_similarity=0.9)
    weak = engine.score(_weak_resume(), _job(), semantic_similarity=0.1)

    ranked = ranker.rank([weak, strong])
    assert ranked[0].candidate_id == "C001"
    assert ranked[0].rank == 1
    assert ranked[1].candidate_id == "C002"
    assert ranked[1].rank == 2


def test_tie_breaking_uses_candidate_id():
    engine = HybridScoreEngine()
    ranker = RankingEngine()

    resume_a = _strong_resume().model_copy(update={"candidate_id": "C010"})
    resume_b = _strong_resume().model_copy(update={"candidate_id": "C002"})
    score_a = engine.score(resume_a, _job(), semantic_similarity=0.9)
    score_b = engine.score(resume_b, _job(), semantic_similarity=0.9)
    assert score_a.overall_score == score_b.overall_score

    ranked = ranker.rank([score_a, score_b])
    assert [item.candidate_id for item in ranked] == ["C002", "C010"]
    assert ranked[0].rank == 1
    assert ranked[1].rank == 2


def test_ranking_is_deterministic_across_runs():
    engine = HybridScoreEngine()
    ranker = RankingEngine()
    scores = [
        engine.score(_weak_resume(), _job(), semantic_similarity=0.2),
        engine.score(_strong_resume(), _job(), semantic_similarity=0.8),
    ]
    first = [item.candidate_id for item in ranker.rank(scores)]
    second = [item.candidate_id for item in ranker.rank(list(reversed(scores)))]
    assert first == second == ["C001", "C002"]


def test_recommendation_thresholds():
    assert recommendation_from_score(80) == Recommendation.STRONG_MATCH
    assert recommendation_from_score(60) == Recommendation.MODERATE_MATCH
    assert recommendation_from_score(40) == Recommendation.WEAK_MATCH
    assert recommendation_from_score(39) == Recommendation.POOR_MATCH


def test_llm_does_not_set_final_score_directly():
    """HybridScoreEngine API accepts only structured resume/job + optional semantic score."""
    engine = HybridScoreEngine()
    result = engine.score(_strong_resume(), _job(), semantic_similarity=0.5)
    # No LLM field on CandidateScore; overall comes from component scores only
    assert hasattr(result, "component_scores")
    assert not hasattr(result, "llm_overall_score")
    assert result.overall_score == overall_from_components(result.component_scores)


def test_custom_weights_change_overall_score():
    heavy_required = ScoringWeights.from_mapping(
        {
            "required_skills": 0.90,
            "experience": 0.02,
            "projects": 0.02,
            "education": 0.02,
            "preferred_skills": 0.02,
            "semantic_similarity": 0.02,
        },
        version="heavy-required",
    )
    default_engine = HybridScoreEngine()
    custom_engine = HybridScoreEngine(weights=heavy_required)

    # Candidate with perfect required skills but no preferred/education/projects/experience years
    resume = Resume(
        candidate_id="C009",
        name="Skills Only",
        skills=["Java", "Spring Boot", "Kafka"],
    )
    job = _job()
    default_score = default_engine.score(resume, job, semantic_similarity=None)
    custom_score = custom_engine.score(resume, job, semantic_similarity=None)
    assert custom_score.overall_score >= default_score.overall_score
