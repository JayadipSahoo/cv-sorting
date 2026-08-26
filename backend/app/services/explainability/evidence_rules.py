from app.domain.evaluation import RequirementScore, RequirementScoreSource
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.services.matching.evidence import evidence_traces_to_candidate
from app.services.normalization.base import SkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer


def _skill_universe(resume: Resume, normalizer: SkillNormalizer) -> set[str]:
    skills = list(resume.skills)
    for experience in resume.experience:
        skills.extend(experience.skills)
    for project in resume.projects:
        skills.extend(project.technologies)
    return {skill.casefold() for skill in normalizer.normalize_many(skills)}


def _contextual_skill_evidence(resume: Resume, skill: str) -> str | None:
    skill_key = skill.casefold()
    for experience in resume.experience:
        exp_skills = {s.casefold() for s in experience.skills}
        if skill_key in exp_skills:
            return f"{skill} used as {experience.role} at {experience.company}"
    for project in resume.projects:
        tech = {s.casefold() for s in project.technologies}
        if skill_key in tech:
            return f"{skill} used in project {project.name}"
    resume_skills = {s.casefold() for s in resume.skills}
    if skill_key in resume_skills:
        return f"{skill} listed in candidate skills"
    return None


def build_rule_requirement_scores(
    resume: Resume,
    job: JobDescription,
    normalizer: SkillNormalizer | None = None,
) -> list[RequirementScore]:
    """Deterministic requirement scores with evidence grounded in candidate data."""
    normalizer = normalizer or IdentitySkillNormalizer()
    available = _skill_universe(resume, normalizer)
    scores: list[RequirementScore] = []

    for raw_skill in job.required_skills:
        skill = normalizer.normalize(raw_skill)
        if skill.casefold() in available:
            evidence = _contextual_skill_evidence(resume, skill)
            if evidence and (
                evidence_traces_to_candidate(evidence, resume)
                or evidence.endswith("listed in candidate skills")
            ):
                scores.append(
                    RequirementScore(
                        requirement=skill,
                        score=100,
                        evidence=evidence,
                        source=RequirementScoreSource.RULE,
                        missing_data=False,
                    )
                )
            else:
                scores.append(
                    RequirementScore(
                        requirement=skill,
                        score=None,
                        evidence=None,
                        source=RequirementScoreSource.RULE,
                        missing_data=True,
                        missing_reason="Skill present but supporting evidence could not be verified",
                    )
                )
        else:
            scores.append(
                RequirementScore(
                    requirement=skill,
                    score=None,
                    evidence=None,
                    source=RequirementScoreSource.RULE,
                    missing_data=True,
                    missing_reason=f"No evidence of {skill} in candidate data",
                )
            )

    for raw_skill in job.preferred_skills:
        skill = normalizer.normalize(raw_skill)
        if skill.casefold() in available:
            evidence = _contextual_skill_evidence(resume, skill)
            if evidence and (
                evidence_traces_to_candidate(evidence, resume)
                or evidence.endswith("listed in candidate skills")
            ):
                scores.append(
                    RequirementScore(
                        requirement=f"Preferred: {skill}",
                        score=80,
                        evidence=evidence,
                        source=RequirementScoreSource.RULE,
                        missing_data=False,
                    )
                )
            else:
                scores.append(
                    RequirementScore(
                        requirement=f"Preferred: {skill}",
                        score=None,
                        evidence=None,
                        source=RequirementScoreSource.RULE,
                        missing_data=True,
                        missing_reason="Preferred skill present but evidence unverified",
                    )
                )
        else:
            scores.append(
                RequirementScore(
                    requirement=f"Preferred: {skill}",
                    score=None,
                    evidence=None,
                    source=RequirementScoreSource.RULE,
                    missing_data=True,
                    missing_reason=f"No evidence of preferred skill {skill}",
                )
            )

    return scores


def sanitize_requirement_scores(
    scores: list[RequirementScore],
    resume: Resume,
) -> list[RequirementScore]:
    """Drop invented evidence; convert unverifiable items to explicit missing data."""
    sanitized: list[RequirementScore] = []
    for item in scores:
        if item.missing_data:
            sanitized.append(
                RequirementScore(
                    requirement=item.requirement,
                    score=None,
                    evidence=None,
                    source=item.source,
                    missing_data=True,
                    missing_reason=item.missing_reason or "Missing candidate data for this requirement",
                )
            )
            continue

        if item.score is not None and item.score > 0:
            if not item.evidence:
                sanitized.append(
                    RequirementScore(
                        requirement=item.requirement,
                        score=None,
                        evidence=None,
                        source=item.source,
                        missing_data=True,
                        missing_reason="Positive score had no supporting evidence",
                    )
                )
                continue

            allowed = evidence_traces_to_candidate(item.evidence, resume) or (
                item.source == RequirementScoreSource.RULE
                and item.evidence.endswith("listed in candidate skills")
            )
            if not allowed:
                sanitized.append(
                    RequirementScore(
                        requirement=item.requirement,
                        score=None,
                        evidence=None,
                        source=item.source,
                        missing_data=True,
                        missing_reason="Evidence could not be verified against candidate data",
                    )
                )
                continue

        sanitized.append(item)
    return sanitized
