from __future__ import annotations

import json
from collections.abc import Callable

from app.config import Settings
from app.domain.evaluation import CandidateEvaluation, Recommendation
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.evaluation.types import RankedCandidate, SystemRanking, assign_ranks
from app.providers.llm.base import LLMProvider
from app.providers.llm.fake import FakeLLMProvider
from app.services.matching.llm_evaluator import CandidateLLMEvaluator

StubLookup = Callable[[str, str], dict | None]

_RECOMMENDATION_SCORE = {
    Recommendation.STRONG_MATCH: 90.0,
    Recommendation.MODERATE_MATCH: 70.0,
    Recommendation.WEAK_MATCH: 45.0,
    Recommendation.POOR_MATCH: 20.0,
}


def score_from_evaluation(evaluation: CandidateEvaluation) -> float | None:
    """Aggregate LLM requirement scores into a single ranking score."""
    numeric = [
        float(item.score)
        for item in evaluation.requirement_scores
        if item.score is not None
    ]
    if numeric:
        return sum(numeric) / len(numeric)
    if evaluation.recommendation is not None:
        return _RECOMMENDATION_SCORE[evaluation.recommendation]
    return None


class LLMBaseline:
    """Requirement-level LLM evaluation baseline.

    Modes:
    - stub: use dataset `llm_stub_response` via FakeLLMProvider (offline / CI)
    - live: call configured LLM provider (LangChain → Ollama)
    """

    name = "llm"

    def __init__(
        self,
        settings: Settings,
        *,
        mode: str = "stub",
        llm: LLMProvider | None = None,
        stub_lookup: StubLookup | None = None,
        prompt_filename: str = "candidate_evaluation_v1.txt",
    ) -> None:
        if mode not in {"stub", "live"}:
            raise ValueError("mode must be 'stub' or 'live'")
        self._settings = settings
        self._mode = mode
        self._llm = llm
        self._stub_lookup = stub_lookup
        self._prompt_filename = prompt_filename

    def rank(
        self,
        job: JobDescription,
        resumes: list[Resume],
    ) -> SystemRanking:
        rankings: list[RankedCandidate] = []
        failures = 0

        for resume in resumes:
            try:
                evaluation = self._evaluate_one(resume, job)
            except Exception as exc:  # noqa: BLE001 — record and continue
                failures += 1
                rankings.append(
                    RankedCandidate(
                        candidate_id=resume.candidate_id,
                        score=None,
                        status="unavailable",
                        detail={"error": str(exc)},
                    )
                )
                continue

            if evaluation is None:
                failures += 1
                rankings.append(
                    RankedCandidate(
                        candidate_id=resume.candidate_id,
                        score=None,
                        status="unavailable",
                        detail={"reason": "LLM evaluation failed or missing stub"},
                    )
                )
                continue

            score = score_from_evaluation(evaluation)
            if score is None:
                failures += 1
                rankings.append(
                    RankedCandidate(
                        candidate_id=resume.candidate_id,
                        score=None,
                        status="unavailable",
                        detail={"reason": "No numeric requirement scores or recommendation"},
                    )
                )
                continue

            rankings.append(
                RankedCandidate(
                    candidate_id=resume.candidate_id,
                    score=round(score, 4),
                    status="scored",
                    detail={
                        "recommendation": (
                            evaluation.recommendation.value
                            if evaluation.recommendation
                            else None
                        ),
                        "requirement_count": len(evaluation.requirement_scores),
                    },
                )
            )

        ranked = assign_ranks(rankings)
        available = any(item.score is not None for item in ranked)
        reason = None
        if not available:
            reason = (
                "LLM baseline unavailable "
                f"(mode={self._mode}; failures={failures}/{len(resumes)})"
            )
        return SystemRanking(
            system=self.name,
            job_id=job.job_id,
            rankings=ranked,
            available=available,
            unavailable_reason=reason,
            metadata={
                "mode": self._mode,
                "prompt_version": self._prompt_filename,
                "llm_model": self._settings.llm_model if self._mode == "live" else "stub",
                "failures": failures,
            },
        )

    def _evaluate_one(
        self,
        resume: Resume,
        job: JobDescription,
    ) -> CandidateEvaluation | None:
        if self._mode == "stub":
            if self._stub_lookup is None:
                return None
            stub = self._stub_lookup(job.job_id, resume.candidate_id)
            if stub is None:
                return None
            llm = FakeLLMProvider([json.dumps(stub)])
            evaluator = CandidateLLMEvaluator(
                self._settings,
                llm=llm,
                prompt_filename=self._prompt_filename,
            )
            result = evaluator.evaluate(resume, job)
            return result.evaluation

        llm = self._llm
        evaluator = CandidateLLMEvaluator(
            self._settings,
            llm=llm,
            prompt_filename=self._prompt_filename,
        )
        result = evaluator.evaluate(resume, job)
        return result.evaluation
