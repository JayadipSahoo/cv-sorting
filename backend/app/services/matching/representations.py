from app.domain.job import JobDescription
from app.domain.resume import Resume


def build_candidate_embedding_text(resume: Resume) -> str:
    """Build candidate text: skills + projects + recent experience."""
    parts: list[str] = []

    if resume.skills:
        parts.append("Skills: " + ", ".join(resume.skills))

    for project in resume.projects:
        project_parts = [project.name]
        if project.description:
            project_parts.append(project.description)
        if project.technologies:
            project_parts.append("Technologies: " + ", ".join(project.technologies))
        parts.append("Project: " + " ".join(project_parts))

    for experience in resume.experience[:2]:
        exp_parts = [experience.role, experience.company]
        if experience.skills:
            exp_parts.append("Skills: " + ", ".join(experience.skills))
        if experience.responsibilities:
            exp_parts.extend(experience.responsibilities[:3])
        parts.append("Experience: " + " ".join(exp_parts))

    return "\n".join(part.strip() for part in parts if part.strip())


def build_job_embedding_text(job: JobDescription) -> str:
    """Build JD text: title + required skills + responsibilities."""
    parts: list[str] = [f"Title: {job.title}"]

    if job.required_skills:
        parts.append("Required skills: " + ", ".join(job.required_skills))

    if job.responsibilities:
        parts.extend(job.responsibilities)

    return "\n".join(part.strip() for part in parts if part.strip())
