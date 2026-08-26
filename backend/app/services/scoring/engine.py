from app.config import Settings
from app.domain.evaluation import Recommendation
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.domain.scoring import CandidateScore, ComponentScore, ScoringComponent
from app.services.normalization.base import SkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer
from app.services.normalization.service import create_skill_normalizer
from app.services.scoring.components import (
    score_education,
    score_experience,
    score_preferred_skills,
    score_projects,
    score_required_skills,
    score_semantic_similarity,
)
from app.services.scoring.weights import ScoringWeights


def recommendation_from_score(overall_score: int) -> Recommendation:
    if overall_score >= 80:
        return Recommendation.STRONG_MATCH
    if overall_score >= 60:
        return Recommendation.MODERATE_MATCH
    if overall_score >= 40:
        return Recommendation.WEAK_MATCH
    return Recommendation.POOR_MATCH


def overall_from_components(component_scores: list[ComponentScore]) -> int:
    """Recompute overall score from stored component scores (deterministic)."""
    total = sum(
        item.weighted_score
        for item in component_scores
        if item.included and item.raw_score is not None
    )
    return int(round(max(0.0, min(100.0, total))))


class HybridScoreEngine:
    """Deterministic hybrid scorer. LLM does not set the final score."""

    def __init__(
        self,
        settings: Settings | None = None,
        weights: ScoringWeights | None = None,
        normalizer: SkillNormalizer | None = None,
    ) -> None:
        if weights is not None:
            self._weights = weights
        elif settings is not None:
            self._weights = ScoringWeights.from_mapping(settings.scoring_weights)
        else:
            self._weights = ScoringWeights.defaults()

        if normalizer is not None:
            self._normalizer = normalizer
        elif settings is not None:
            self._normalizer = create_skill_normalizer(settings)
        else:
            self._normalizer = IdentitySkillNormalizer()

    @property
    def weights(self) -> ScoringWeights:
        return self._weights

    def score(
        self,
        resume: Resume,
        job: JobDescription,
        *,
        semantic_similarity: float | None = None,
    ) -> CandidateScore:
        raw_results: dict[ScoringComponent, tuple[int | None, str | None]] = {
            ScoringComponent.REQUIRED_SKILLS: score_required_skills(
                resume, job, self._normalizer
            ),
            ScoringComponent.PREFERRED_SKILLS: score_preferred_skills(
                resume, job, self._normalizer
            ),
            ScoringComponent.EXPERIENCE: score_experience(resume, job),
            ScoringComponent.PROJECTS: score_projects(resume, job, self._normalizer),
            ScoringComponent.EDUCATION: score_education(resume, job),
            ScoringComponent.SEMANTIC_SIMILARITY: score_semantic_similarity(
                semantic_similarity
            ),
        }

        included = {
            component
            for component, (raw_score, _) in raw_results.items()
            if raw_score is not None
        }
        effective_weights = self._weights.renormalize(included)

        component_scores: list[ComponentScore] = []
        for component in ScoringComponent:
            raw_score, missing_reason = raw_results[component]
            if raw_score is None:
                component_scores.append(
                    ComponentScore(
                        component=component,
                        raw_score=None,
                        weight=0.0,
                        weighted_score=0.0,
                        included=False,
                        missing_reason=missing_reason,
                    )
                )
                continue

            weight = effective_weights.get(component, 0.0)
            weighted = raw_score * weight
            component_scores.append(
                ComponentScore(
                    component=component,
                    raw_score=raw_score,
                    weight=weight,
                    weighted_score=weighted,
                    included=True,
                    missing_reason=None,
                )
            )

        overall = overall_from_components(component_scores)
        return CandidateScore(
            candidate_id=resume.candidate_id,
            job_id=job.job_id,
            overall_score=overall,
            component_scores=component_scores,
            recommendation=recommendation_from_score(overall),
            weights_version=self._weights.version,
        )
