from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.domain.scoring import ScoringComponent
from app.services.normalization.base import SkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer


def _skill_universe(resume: Resume, normalizer: SkillNormalizer) -> set[str]:
    skills = list(resume.skills)
    for experience in resume.experience:
        skills.extend(experience.skills)
    for project in resume.projects:
        skills.extend(project.technologies)
    return {skill.casefold() for skill in normalizer.normalize_many(skills)}


def _overlap_score(required: list[str], available: set[str], normalizer: SkillNormalizer) -> int | None:
    if not required:
        return None
    normalized = normalizer.normalize_many(required)
    if not normalized:
        return None
    matches = sum(1 for skill in normalized if skill.casefold() in available)
    return int(round(100 * matches / len(normalized)))


def score_required_skills(
    resume: Resume,
    job: JobDescription,
    normalizer: SkillNormalizer | None = None,
) -> tuple[int | None, str | None]:
    normalizer = normalizer or IdentitySkillNormalizer()
    if not job.required_skills:
        return None, "No required skills defined on job"
    available = _skill_universe(resume, normalizer)
    return _overlap_score(job.required_skills, available, normalizer), None


def score_preferred_skills(
    resume: Resume,
    job: JobDescription,
    normalizer: SkillNormalizer | None = None,
) -> tuple[int | None, str | None]:
    normalizer = normalizer or IdentitySkillNormalizer()
    if not job.preferred_skills:
        return None, "No preferred skills defined on job"
    available = _skill_universe(resume, normalizer)
    return _overlap_score(job.preferred_skills, available, normalizer), None


def score_experience(
    resume: Resume,
    job: JobDescription,
) -> tuple[int | None, str | None]:
    if job.experience_required_years is None:
        return None, "No experience requirement on job"

    years = [
        experience.years
        for experience in resume.experience
        if experience.years is not None
    ]
    if not years:
        return None, "Candidate experience years not available"

    candidate_years = max(years)
    required = job.experience_required_years
    if required <= 0:
        return 100, None
    ratio = candidate_years / required
    return int(round(min(100.0, ratio * 100.0))), None


def score_projects(
    resume: Resume,
    job: JobDescription,
    normalizer: SkillNormalizer | None = None,
) -> tuple[int | None, str | None]:
    normalizer = normalizer or IdentitySkillNormalizer()
    if not resume.projects:
        return None, "No projects on candidate resume"
    if not job.required_skills:
        # Presence of projects without skill targets: partial credit
        return 50, None

    project_skills = normalizer.normalize_many(
        [tech for project in resume.projects for tech in project.technologies]
    )
    available = {skill.casefold() for skill in project_skills}
    return _overlap_score(job.required_skills, available, normalizer), None


def score_education(
    resume: Resume,
    job: JobDescription,
) -> tuple[int | None, str | None]:
    if not job.education_requirements:
        return None, "No education requirements on job"
    if not resume.education:
        return None, "No education listed on candidate resume"

    haystack = " ".join(
        " ".join(
            part
            for part in [item.degree, item.field or "", item.institution or ""]
            if part
        )
        for item in resume.education
    ).casefold()

    matches = 0
    for requirement in job.education_requirements:
        needle = requirement.strip().casefold()
        if needle and needle in haystack:
            matches += 1
    return int(round(100 * matches / len(job.education_requirements))), None


def score_semantic_similarity(
    similarity: float | None,
) -> tuple[int | None, str | None]:
    if similarity is None:
        return None, "Semantic similarity unavailable"
    clamped = max(0.0, min(1.0, float(similarity)))
    return int(round(clamped * 100)), None


COMPONENT_SCORERS = {
    ScoringComponent.REQUIRED_SKILLS: score_required_skills,
    ScoringComponent.PREFERRED_SKILLS: score_preferred_skills,
    ScoringComponent.EXPERIENCE: score_experience,
    ScoringComponent.PROJECTS: score_projects,
    ScoringComponent.EDUCATION: score_education,
}
