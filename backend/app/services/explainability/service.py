from app.domain.evaluation import CandidateEvaluation, RequirementScore
from app.domain.explanation import MatchExplanation
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.domain.scoring import CandidateScore
from app.services.explainability.evidence_rules import (
    build_rule_requirement_scores,
    sanitize_requirement_scores,
)
from app.services.normalization.base import SkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer
from app.services.scoring.engine import recommendation_from_score


class ExplainabilityService:
    """Assemble recruiter-facing explanations without inventing evidence."""

    def __init__(self, normalizer: SkillNormalizer | None = None) -> None:
        self._normalizer = normalizer or IdentitySkillNormalizer()

    def build_explanation(
        self,
        *,
        match_id: str,
        resume: Resume,
        job: JobDescription,
        score: CandidateScore,
        evaluation: CandidateEvaluation | None = None,
    ) -> MatchExplanation:
        if evaluation and evaluation.requirement_scores:
            requirement_scores = sanitize_requirement_scores(
                evaluation.requirement_scores,
                resume,
            )
            strengths = [item.strip() for item in evaluation.strengths if item.strip()]
            gaps = [item.strip() for item in evaluation.gaps if item.strip()]
        else:
            requirement_scores = sanitize_requirement_scores(
                build_rule_requirement_scores(resume, job, self._normalizer),
                resume,
            )
            strengths, gaps = self._derive_strengths_and_gaps(requirement_scores)

        quality_notes: list[str] = []
        missing_count = sum(1 for item in requirement_scores if item.missing_data)
        if missing_count:
            quality_notes.append(
                f"{missing_count} requirement(s) have missing or unverifiable evidence"
            )
        excluded = [c for c in score.component_scores if not c.included]
        if excluded:
            quality_notes.append(
                f"{len(excluded)} scoring component(s) excluded due to missing data"
            )

        recommendation = score.recommendation
        if evaluation and evaluation.recommendation and not score.component_scores:
            recommendation = evaluation.recommendation
        elif (
            evaluation
            and evaluation.recommendation
            and score.component_scores
            and evaluation.recommendation != score.recommendation
        ):
            quality_notes.append(
                "LLM recommendation differed from hybrid score band; "
                f"using hybrid recommendation ({score.recommendation.value})"
            )

        expected = recommendation_from_score(score.overall_score)
        if score.recommendation != expected:
            quality_notes.append(
                "Stored recommendation inconsistent with overall score band"
            )

        return MatchExplanation(
            match_id=match_id,
            candidate_id=resume.candidate_id,
            job_id=job.job_id,
            overall_score=score.overall_score,
            component_scores=list(score.component_scores),
            requirement_scores=requirement_scores,
            strengths=strengths,
            gaps=gaps,
            recommendation=recommendation,
            rank=score.rank,
            quality_notes=quality_notes,
        )

    def _derive_strengths_and_gaps(
        self, requirement_scores: list[RequirementScore]
    ) -> tuple[list[str], list[str]]:
        strengths: list[str] = []
        gaps: list[str] = []
        for item in requirement_scores:
            if item.missing_data:
                gaps.append(
                    item.missing_reason
                    or f"Missing evidence for {item.requirement}"
                )
            elif item.score is not None and item.score >= 70 and item.evidence:
                strengths.append(item.evidence)
        return strengths, gaps
