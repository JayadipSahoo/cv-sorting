from __future__ import annotations

from app.config import Settings
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.evaluation.types import RankedCandidate, SystemRanking, assign_ranks
from app.providers.embeddings.base import EmbeddingProvider
from app.services.matching.embedding_matcher import EmbeddingMatcher


class EmbeddingBaseline:
    """Cosine similarity ranking using EmbeddingMatcher."""

    name = "embedding"

    def __init__(
        self,
        settings: Settings,
        provider: EmbeddingProvider | None = None,
        matcher: EmbeddingMatcher | None = None,
    ) -> None:
        self._matcher = matcher or EmbeddingMatcher(settings, provider=provider)
        self._provider_name = self._matcher.provider.model_name

    def rank(
        self,
        job: JobDescription,
        resumes: list[Resume],
    ) -> SystemRanking:
        rankings: list[RankedCandidate] = []
        for resume in resumes:
            result = self._matcher.compare(resume, job)
            if result.similarity is None:
                rankings.append(
                    RankedCandidate(
                        candidate_id=resume.candidate_id,
                        score=None,
                        status="unavailable",
                        detail={
                            "status": result.status,
                            "reason": result.reason,
                        },
                    )
                )
                continue
            rankings.append(
                RankedCandidate(
                    candidate_id=resume.candidate_id,
                    score=round(result.similarity * 100.0, 4),
                    status="scored",
                    detail={
                        "similarity": result.similarity,
                        "status": result.status,
                        "model": result.model,
                    },
                )
            )

        ranked = assign_ranks(rankings)
        available = any(item.score is not None for item in ranked)
        return SystemRanking(
            system=self.name,
            job_id=job.job_id,
            rankings=ranked,
            available=available,
            unavailable_reason=None if available else "No embedding similarities produced",
            metadata={"embedding_model": self._provider_name},
        )
