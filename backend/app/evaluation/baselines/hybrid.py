from __future__ import annotations

from app.config import Settings
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.evaluation.types import RankedCandidate, SystemRanking, assign_ranks
from app.providers.embeddings.base import EmbeddingProvider
from app.services.matching.embedding_matcher import EmbeddingMatcher
from app.services.normalization.base import SkillNormalizer
from app.services.scoring.engine import HybridScoreEngine
from app.services.scoring.weights import ScoringWeights


class HybridBaseline:
    """Production hybrid scorer: rules + embeddings (LLM does not set rank)."""

    name = "hybrid"

    def __init__(
        self,
        settings: Settings,
        *,
        weights: ScoringWeights | None = None,
        normalizer: SkillNormalizer | None = None,
        provider: EmbeddingProvider | None = None,
        matcher: EmbeddingMatcher | None = None,
        score_engine: HybridScoreEngine | None = None,
    ) -> None:
        self._settings = settings
        self._engine = score_engine or HybridScoreEngine(
            settings=settings,
            weights=weights,
            normalizer=normalizer,
        )
        self._matcher = matcher or EmbeddingMatcher(settings, provider=provider)
        self._weights = self._engine.weights

    def rank(
        self,
        job: JobDescription,
        resumes: list[Resume],
    ) -> SystemRanking:
        rankings: list[RankedCandidate] = []
        for resume in resumes:
            semantic = self._matcher.compare(resume, job)
            score = self._engine.score(
                resume,
                job,
                semantic_similarity=semantic.similarity,
            )
            rankings.append(
                RankedCandidate(
                    candidate_id=resume.candidate_id,
                    score=float(score.overall_score),
                    status="scored",
                    detail={
                        "overall_score": score.overall_score,
                        "recommendation": score.recommendation.value,
                        "semantic_status": semantic.status,
                        "semantic_similarity": semantic.similarity,
                        "weights_version": score.weights_version,
                    },
                )
            )

        ranked = assign_ranks(rankings)
        return SystemRanking(
            system=self.name,
            job_id=job.job_id,
            rankings=ranked,
            available=True,
            unavailable_reason=None,
            metadata={
                "weights": {
                    key.value: weight for key, weight in self._weights.values.items()
                },
                "weights_version": self._weights.version,
                "embedding_model": self._matcher.provider.model_name,
            },
        )
