from app.domain.evaluation import CandidateEvaluation, Recommendation, RequirementScore
from app.domain.job import JobDescription
from app.domain.resume import Experience, Resume
from app.services.matching.embedding_matcher import SemanticSimilarityResult
from app.services.matching.llm_evaluator import CandidateEvaluationResult
from app.services.matches.service import MatchService


class _FakeEmbeddingMatcher:
    def compare(self, resume: Resume, job: JobDescription) -> SemanticSimilarityResult:
        return SemanticSimilarityResult(
            similarity=0.9,
            status="ok",
            candidate_text="Java",
            job_text="Java",
            model="fake",
        )


class _FailingLlmEvaluator:
    def evaluate(self, resume: Resume, job: JobDescription) -> CandidateEvaluationResult:
        raise RuntimeError("ollama down")


class _OkLlmEvaluator:
    def evaluate(self, resume: Resume, job: JobDescription) -> CandidateEvaluationResult:
        evaluation = CandidateEvaluation(
            candidate_id=resume.candidate_id,
            job_id=job.job_id,
            requirement_scores=[
                RequirementScore(
                    requirement="Java",
                    score=90,
                    evidence="Java used as Engineer at Acme",
                    source="llm",
                )
            ],
            strengths=["Strong Java"],
            gaps=[],
            recommendation=Recommendation.STRONG_MATCH,
        )
        return CandidateEvaluationResult(
            status="evaluated",
            evaluation=evaluation,
        )


def _sample_pair() -> tuple[JobDescription, Resume]:
    job = JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java"],
        preferred_skills=[],
        experience_required_years=2,
    )
    resume = Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java"],
        experience=[Experience(company="Acme", role="Engineer", years=3, skills=["Java"])],
    )
    return job, resume


def test_start_match_uses_injected_embedding_matcher(test_settings):
    from app.services.candidates.store import CandidateStore
    from app.services.jobs.service import JobService

    job, resume = _sample_pair()
    created = JobService(test_settings).create_from_text(
        title=job.title,
        text="Required skills: Java\nMinimum 2 years experience.",
    )
    CandidateStore(test_settings).save(resume.model_copy(update={"candidate_id": "C001"}))

    service = MatchService(
        test_settings,
        embedding_matcher=_FakeEmbeddingMatcher(),  # type: ignore[arg-type]
        llm_evaluator=_FailingLlmEvaluator(),  # type: ignore[arg-type]
    )
    # Enable LLM path so fail-soft is exercised; evaluator raises
    test_settings.match_use_llm = True

    match_id = service.start_match(job_id=created.job_id, candidate_ids=["C001"])
    explanations = service.list_explanations(match_id)
    assert len(explanations) == 1
    # LLM raise must not fail the match; hybrid score still produced
    assert explanations[0].overall_score is not None
    assert explanations[0].overall_score >= 0


def test_start_match_includes_llm_evaluation_when_available(test_settings):
    from app.services.candidates.store import CandidateStore
    from app.services.jobs.service import JobService

    _, resume = _sample_pair()
    created = JobService(test_settings).create_from_text(
        title="Backend Engineer",
        text="Required skills: Java\nMinimum 2 years experience.",
    )
    CandidateStore(test_settings).save(resume)

    test_settings.match_use_llm = True
    service = MatchService(
        test_settings,
        embedding_matcher=_FakeEmbeddingMatcher(),  # type: ignore[arg-type]
        llm_evaluator=_OkLlmEvaluator(),  # type: ignore[arg-type]
    )
    match_id = service.start_match(job_id=created.job_id, candidate_ids=["C001"])
    explanation = service.get_explanation(match_id, "C001")
    assert explanation is not None
    assert any(item.source.value == "llm" for item in explanation.requirement_scores)
    assert "Strong Java" in explanation.strengths


def test_match_use_llm_false_skips_evaluator(test_settings):
    from app.services.candidates.store import CandidateStore
    from app.services.jobs.service import JobService

    _, resume = _sample_pair()
    created = JobService(test_settings).create_from_text(
        title="Backend Engineer",
        text="Required skills: Java\nMinimum 2 years experience.",
    )
    CandidateStore(test_settings).save(resume)
    test_settings.match_use_llm = False

    calls: list[str] = []

    class Tracking:
        def evaluate(self, resume: Resume, job: JobDescription) -> CandidateEvaluationResult:
            calls.append(resume.candidate_id)
            return _OkLlmEvaluator().evaluate(resume, job)

    service = MatchService(
        test_settings,
        embedding_matcher=_FakeEmbeddingMatcher(),  # type: ignore[arg-type]
        llm_evaluator=Tracking(),  # type: ignore[arg-type]
    )
    service.start_match(job_id=created.job_id, candidate_ids=["C001"])
    assert calls == []
