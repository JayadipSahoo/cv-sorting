import logging

from app.config import Settings
from app.domain.evaluation import CandidateEvaluation
from app.domain.explanation import MatchExplanation
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.providers.embeddings import create_embedding_provider
from app.services.candidates.store import CandidateStore
from app.services.explainability.service import ExplainabilityService
from app.services.jobs.service import JobService
from app.services.matching.embedding_matcher import EmbeddingMatcher
from app.services.matching.llm_evaluator import CandidateLLMEvaluator
from app.services.matches.store import MatchStore
from app.services.ranking.engine import RankingEngine
from app.services.scoring.engine import HybridScoreEngine

logger = logging.getLogger(__name__)


class MatchService:
    """Build and persist match explanations for recruiter detail views."""

    def __init__(
        self,
        settings: Settings,
        *,
        score_engine: HybridScoreEngine | None = None,
        explainability: ExplainabilityService | None = None,
        store: MatchStore | None = None,
        ranking: RankingEngine | None = None,
        embedding_matcher: EmbeddingMatcher | None = None,
        llm_evaluator: CandidateLLMEvaluator | None = None,
        candidate_store: CandidateStore | None = None,
        job_service: JobService | None = None,
    ) -> None:
        self._settings = settings
        self._score_engine = score_engine or HybridScoreEngine(settings)
        self._explainability = explainability or ExplainabilityService()
        self._store = store or MatchStore(settings)
        self._ranking = ranking or RankingEngine()
        self._embedding_matcher = embedding_matcher
        self._llm_evaluator = llm_evaluator
        self._candidate_store = candidate_store or CandidateStore(settings)
        self._job_service = job_service or JobService(settings)

    def create_completed_match(
        self,
        *,
        job: JobDescription,
        resumes: list[Resume],
        evaluations: dict[str, CandidateEvaluation] | None = None,
        semantic_scores: dict[str, float | None] | None = None,
        match_id: str | None = None,
    ) -> tuple[str, list[MatchExplanation]]:
        evaluations = evaluations or {}
        if semantic_scores is None:
            semantic_scores = self._compute_semantic_scores(job, resumes)

        scores = [
            self._score_engine.score(
                resume,
                job,
                semantic_similarity=semantic_scores.get(resume.candidate_id),
            )
            for resume in resumes
        ]
        ranked = self._ranking.rank(scores)
        score_by_id = {item.candidate_id: item for item in ranked}

        match_id = self._store.create_match(
            job=job,
            candidate_ids=[resume.candidate_id for resume in resumes],
            match_id=match_id,
            status="completed",
        )
        self._store.update_match_status(
            match_id,
            status="completed",
            completed=len(resumes),
            total=len(resumes),
        )

        explanations: list[MatchExplanation] = []
        for resume in resumes:
            explanation = self._explainability.build_explanation(
                match_id=match_id,
                resume=resume,
                job=job,
                score=score_by_id[resume.candidate_id],
                evaluation=evaluations.get(resume.candidate_id),
            )
            self._store.save_explanation(explanation)
            explanations.append(explanation)

        explanations = sorted(
            explanations,
            key=lambda item: (item.rank or 10**9, item.candidate_id),
        )
        return match_id, explanations

    def start_match(self, *, job_id: str, candidate_ids: list[str]) -> str:
        job = self._job_service.get(job_id)
        if job is None:
            raise ValueError("JOB_NOT_FOUND")

        resumes: list[Resume] = []
        for candidate_id in candidate_ids:
            resume = self._candidate_store.get(candidate_id)
            if resume is None:
                raise ValueError(f"CANDIDATE_NOT_FOUND:{candidate_id}")
            resumes.append(resume)

        match_id = self._store.create_match(
            job=job,
            candidate_ids=candidate_ids,
            status="processing",
        )
        # Synchronous completion (demo-friendly). Clients may still poll until completed.
        evaluations = self._evaluate_candidates(job, resumes)
        self.create_completed_match(
            job=job,
            resumes=resumes,
            evaluations=evaluations,
            match_id=match_id,
        )
        return match_id

    def _get_embedding_matcher(self) -> EmbeddingMatcher:
        if self._embedding_matcher is not None:
            return self._embedding_matcher
        provider = create_embedding_provider(self._settings)
        return EmbeddingMatcher(self._settings, provider=provider)

    def _compute_semantic_scores(
        self, job: JobDescription, resumes: list[Resume]
    ) -> dict[str, float | None]:
        try:
            matcher = self._get_embedding_matcher()
        except Exception as exc:  # noqa: BLE001 — fail soft; renormalize without semantic
            logger.warning(
                "Embedding matcher unavailable; semantic scores omitted",
                extra={"extra_fields": {"error": str(exc)}},
            )
            return {resume.candidate_id: None for resume in resumes}

        scores: dict[str, float | None] = {}
        for resume in resumes:
            try:
                result = matcher.compare(resume, job)
                scores[resume.candidate_id] = result.similarity
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Semantic comparison failed for candidate",
                    extra={
                        "extra_fields": {
                            "candidate_id": resume.candidate_id,
                            "error": str(exc),
                        }
                    },
                )
                scores[resume.candidate_id] = None
        return scores

    def _evaluate_candidates(
        self,
        job: JobDescription,
        resumes: list[Resume],
    ) -> dict[str, CandidateEvaluation]:
        """Best-effort LLM requirement evaluation. Failures omit evaluation (rules fallback)."""
        if not self._settings.match_use_llm:
            return {}

        evaluator = self._llm_evaluator or CandidateLLMEvaluator(self._settings)
        evaluations: dict[str, CandidateEvaluation] = {}
        for resume in resumes:
            try:
                result = evaluator.evaluate(resume, job)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "LLM candidate evaluation raised; using rules-only explanation",
                    extra={
                        "extra_fields": {
                            "candidate_id": resume.candidate_id,
                            "error": str(exc),
                        }
                    },
                )
                continue
            if result.status == "evaluated" and result.evaluation is not None:
                evaluations[resume.candidate_id] = result.evaluation
            else:
                logger.info(
                    "LLM candidate evaluation unavailable; using rules-only explanation",
                    extra={
                        "extra_fields": {
                            "candidate_id": resume.candidate_id,
                            "status": result.status,
                            "error_code": result.error_code,
                        }
                    },
                )
        return evaluations

    def get_explanation(self, match_id: str, candidate_id: str) -> MatchExplanation | None:
        return self._store.get_explanation(match_id, candidate_id)

    def list_explanations(self, match_id: str) -> list[MatchExplanation]:
        return self._store.list_explanations(match_id)
