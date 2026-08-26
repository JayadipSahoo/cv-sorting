from __future__ import annotations

from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.evaluation.types import RankedCandidate, SystemRanking, assign_ranks
from app.services.normalization.base import SkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer
from app.services.scoring.components import (
    score_preferred_skills,
    score_required_skills,
)


class KeywordBaseline:
    """Normalized skill/keyword overlap baseline (no embeddings, no LLM)."""

    name = "keyword"

    def __init__(self, normalizer: SkillNormalizer | None = None) -> None:
        self._normalizer = normalizer or IdentitySkillNormalizer()

    def rank(
        self,
        job: JobDescription,
        resumes: list[Resume],
    ) -> SystemRanking:
        rankings: list[RankedCandidate] = []
        for resume in resumes:
            required, _ = score_required_skills(resume, job, self._normalizer)
            preferred, _ = score_preferred_skills(resume, job, self._normalizer)
            keyword_hits = _keyword_overlap(resume, job, self._normalizer)

            parts: list[tuple[float, float]] = []
            if required is not None:
                parts.append((float(required), 0.7))
            if preferred is not None:
                parts.append((float(preferred), 0.2))
            if keyword_hits is not None:
                parts.append((float(keyword_hits), 0.1))

            if not parts:
                rankings.append(
                    RankedCandidate(
                        candidate_id=resume.candidate_id,
                        score=None,
                        status="unavailable",
                        detail={"reason": "No keyword/skill signals available"},
                    )
                )
                continue

            weight_sum = sum(weight for _, weight in parts)
            score = sum(value * weight for value, weight in parts) / weight_sum
            rankings.append(
                RankedCandidate(
                    candidate_id=resume.candidate_id,
                    score=round(score, 4),
                    status="scored",
                    detail={
                        "required_skills": required,
                        "preferred_skills": preferred,
                        "keyword_overlap": keyword_hits,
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
            unavailable_reason=None if available else "No keyword scores produced",
            metadata={"normalizer": type(self._normalizer).__name__},
        )


def _keyword_overlap(
    resume: Resume,
    job: JobDescription,
    normalizer: SkillNormalizer,
) -> int | None:
    keywords = [item for item in job.keywords if item.strip()]
    if not keywords:
        return None
    haystack_parts = [
        resume.name,
        *resume.skills,
        *[exp.role for exp in resume.experience],
        *[exp.company for exp in resume.experience],
        *[resp for exp in resume.experience for resp in exp.responsibilities],
        *[project.name for project in resume.projects],
        *[project.description or "" for project in resume.projects],
    ]
    haystack = " ".join(haystack_parts).casefold()
    normalized = normalizer.normalize_many(keywords)
    if not normalized:
        return None
    hits = sum(1 for word in normalized if word.casefold() in haystack)
    return int(round(100 * hits / len(normalized)))
