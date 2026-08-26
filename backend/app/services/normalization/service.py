from pathlib import Path

from app.config import Settings
from app.domain.job import JobDescription
from app.domain.resume import Experience, Project, Resume
from app.services.normalization.alias_map import AliasMapSkillNormalizer
from app.services.normalization.base import SkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer

_PACKAGE_ALIASES_PATH = Path(__file__).resolve().parents[2] / "data" / "skill_aliases.json"


def resolve_aliases_path(settings: Settings) -> Path:
    configured = Path(settings.skill_aliases_path)
    if configured.is_file():
        return configured
    if _PACKAGE_ALIASES_PATH.is_file():
        return _PACKAGE_ALIASES_PATH
    return configured


def create_skill_normalizer(
    settings: Settings | None = None,
    *,
    aliases_path: Path | None = None,
) -> SkillNormalizer:
    """Build the configured skill normalizer. Falls back to identity if no map exists."""
    path = aliases_path
    if path is None and settings is not None:
        path = resolve_aliases_path(settings)
    if path is None or not path.is_file():
        return IdentitySkillNormalizer()
    return AliasMapSkillNormalizer.from_json_file(path)


def apply_to_resume(resume: Resume, normalizer: SkillNormalizer) -> Resume:
    experience = [
        Experience(
            company=item.company,
            role=item.role,
            years=item.years,
            skills=normalizer.normalize_many(item.skills),
            responsibilities=item.responsibilities,
        )
        for item in resume.experience
    ]
    projects = [
        Project(
            name=item.name,
            description=item.description,
            technologies=normalizer.normalize_many(item.technologies),
        )
        for item in resume.projects
    ]
    return resume.model_copy(
        update={
            "skills": normalizer.normalize_many(resume.skills),
            "experience": experience,
            "projects": projects,
        }
    )


def apply_to_job(job: JobDescription, normalizer: SkillNormalizer) -> JobDescription:
    required = normalizer.normalize_many(job.required_skills)
    preferred = normalizer.normalize_many(job.preferred_skills)
    required_keys = {skill.casefold() for skill in required}
    preferred = [skill for skill in preferred if skill.casefold() not in required_keys]
    return job.model_copy(
        update={
            "required_skills": required,
            "preferred_skills": preferred,
        }
    )
