from app.domain.evaluation import (
    CandidateEvaluation,
    Recommendation,
    RequirementScore,
    RequirementScoreSource,
)
from app.domain.job import JobDescription
from app.domain.resume import Experience, Project, Resume
from app.services.explainability.evidence_rules import (
    build_rule_requirement_scores,
    sanitize_requirement_scores,
)
from app.services.explainability.service import ExplainabilityService
from app.services.scoring.engine import HybridScoreEngine


def _resume() -> Resume:
    return Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java", "Spring Boot", "Kafka"],
        experience=[
            Experience(
                company="Acme Corp",
                role="Backend Engineer",
                years=4,
                skills=["Java", "Kafka"],
                responsibilities=["Built REST APIs"],
            )
        ],
        projects=[
            Project(
                name="Order Processing System",
                technologies=["Java", "Kafka", "Spring Boot"],
            )
        ],
    )


def _job() -> JobDescription:
    return JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka", "Docker"],
        preferred_skills=["AWS"],
    )


def test_explanation_includes_required_fields():
    service = ExplainabilityService()
    score = HybridScoreEngine().score(_resume(), _job(), semantic_similarity=0.8)
    explanation = service.build_explanation(
        match_id="M001",
        resume=_resume(),
        job=_job(),
        score=score,
    )

    payload = explanation.model_dump(mode="json")
    assert payload["overall_score"] == explanation.overall_score
    assert "component_scores" in payload
    assert "requirement_scores" in payload
    assert "strengths" in payload
    assert "gaps" in payload
    assert "recommendation" in payload
    assert explanation.recommendation in {
        Recommendation.STRONG_MATCH,
        Recommendation.MODERATE_MATCH,
        Recommendation.WEAK_MATCH,
        Recommendation.POOR_MATCH,
    }


def test_explanation_serialization_round_trip():
    from app.domain.explanation import MatchExplanation

    service = ExplainabilityService()
    score = HybridScoreEngine().score(_resume(), _job(), semantic_similarity=0.7)
    explanation = service.build_explanation(
        match_id="M001",
        resume=_resume(),
        job=_job(),
        score=score,
    )
    restored = MatchExplanation.model_validate(explanation.model_dump(mode="json"))
    assert restored.overall_score == explanation.overall_score
    assert len(restored.requirement_scores) == len(explanation.requirement_scores)


def test_rule_evidence_traces_to_candidate():
    scores = build_rule_requirement_scores(_resume(), _job())
    java = next(item for item in scores if item.requirement == "Java")
    assert java.missing_data is False
    assert java.evidence is not None
    assert "Acme Corp" in java.evidence or "Order Processing System" in java.evidence


def test_missing_requirement_is_explicit():
    scores = build_rule_requirement_scores(_resume(), _job())
    docker = next(item for item in scores if item.requirement == "Docker")
    assert docker.missing_data is True
    assert docker.evidence is None
    assert docker.score is None
    assert docker.missing_reason is not None


def test_sanitize_removes_fabricated_evidence():
    fabricated = [
        RequirementScore(
            requirement="Java",
            score=95,
            evidence="10 years Java at MegaCorp International",
            source=RequirementScoreSource.LLM,
        )
    ]
    sanitized = sanitize_requirement_scores(fabricated, _resume())
    assert len(sanitized) == 1
    assert sanitized[0].missing_data is True
    assert sanitized[0].evidence is None
    assert "verified" in (sanitized[0].missing_reason or "").lower()


def test_sanitize_keeps_grounded_evidence():
    grounded = [
        RequirementScore(
            requirement="Java",
            score=95,
            evidence="Java used as Backend Engineer at Acme Corp",
            source=RequirementScoreSource.LLM,
        )
    ]
    sanitized = sanitize_requirement_scores(grounded, _resume())
    assert sanitized[0].missing_data is False
    assert sanitized[0].evidence is not None


def test_llm_evaluation_is_sanitized_into_explanation():
    service = ExplainabilityService()
    score = HybridScoreEngine().score(_resume(), _job(), semantic_similarity=0.8)
    evaluation = CandidateEvaluation(
        candidate_id="C001",
        job_id="JOB001",
        requirement_scores=[
            RequirementScore(
                requirement="Java",
                score=90,
                evidence="Java used as Backend Engineer at Acme Corp",
                source=RequirementScoreSource.LLM,
            ),
            RequirementScore(
                requirement="Docker",
                score=100,
                evidence="Docker expert at FakeCorp nowhere",
                source=RequirementScoreSource.LLM,
            ),
        ],
        strengths=["Strong Java experience"],
        gaps=["No Docker"],
        recommendation=Recommendation.STRONG_MATCH,
    )
    explanation = service.build_explanation(
        match_id="M001",
        resume=_resume(),
        job=_job(),
        score=score,
        evaluation=evaluation,
    )
    docker = next(item for item in explanation.requirement_scores if item.requirement == "Docker")
    assert docker.missing_data is True
    assert docker.evidence is None
    java = next(item for item in explanation.requirement_scores if item.requirement == "Java")
    assert java.evidence is not None
