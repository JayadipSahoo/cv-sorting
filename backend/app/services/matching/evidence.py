import re

from app.domain.resume import Resume

_STOPWORDS = frozenset(
    {
        "with",
        "from",
        "using",
        "that",
        "this",
        "have",
        "been",
        "were",
        "their",
        "about",
        "into",
        "over",
        "under",
        "and",
        "the",
        "for",
        "senior",
        "junior",
        "engineer",
        "developer",
        "software",
        "backend",
        "frontend",
        "full",
        "stack",
    }
)


def build_candidate_evidence_corpus(resume: Resume) -> str:
    """Flatten candidate fields into searchable text for evidence validation."""
    parts: list[str] = [resume.name, *resume.skills]

    if resume.contact.email:
        parts.append(resume.contact.email)
    if resume.contact.phone:
        parts.append(resume.contact.phone)

    for experience in resume.experience:
        parts.extend(
            [
                experience.company,
                experience.role,
                *experience.skills,
                *experience.responsibilities,
            ]
        )
        if experience.years is not None:
            parts.append(str(experience.years))

    for education in resume.education:
        parts.extend([education.degree, education.field or "", education.institution or ""])

    for project in resume.projects:
        parts.extend([project.name, project.description or "", *project.technologies])

    for certification in resume.certifications:
        parts.extend([certification.name, certification.issuer or ""])
        if certification.year is not None:
            parts.append(str(certification.year))

    return " ".join(part.strip() for part in parts if part and part.strip()).lower()


def _candidate_evidence_anchors(resume: Resume) -> list[str]:
    """Identity anchors: names of people/orgs/roles/projects (not bare skill labels)."""
    anchors: list[str] = []
    if resume.name.strip():
        anchors.append(resume.name.strip())

    for experience in resume.experience:
        if experience.company.strip():
            anchors.append(experience.company.strip())
        if experience.role.strip():
            anchors.append(experience.role.strip())
        anchors.extend(resp.strip() for resp in experience.responsibilities if resp.strip())
    for project in resume.projects:
        if project.name.strip():
            anchors.append(project.name.strip())
        if project.description and project.description.strip():
            anchors.append(project.description.strip())
    for education in resume.education:
        if education.institution and education.institution.strip():
            anchors.append(education.institution.strip())
        if education.degree and education.degree.strip():
            anchors.append(education.degree.strip())
    for certification in resume.certifications:
        if certification.name.strip():
            anchors.append(certification.name.strip())
    return anchors


def _anchor_match_phrases(anchor: str) -> list[str]:
    """Full phrase plus significant tokens so 'Acme' matches evidence citing Acme Corp."""
    normalized = " ".join(anchor.lower().split())
    phrases = [normalized] if len(normalized) >= 4 else []
    for token in normalized.split():
        if len(token) >= 4 and token not in _STOPWORDS:
            phrases.append(token)
    return phrases


def _phrase_in_text(phrase: str, text: str) -> bool:
    """Whole-word / whole-phrase match (avoids 'corp' matching inside 'MegaCorp')."""
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text) is not None


def evidence_traces_to_candidate(evidence: str, resume: Resume) -> bool:
    """Return True when evidence cites specific candidate facts, not generic skill overlap."""
    if not evidence or not evidence.strip():
        return False

    normalized = " ".join(evidence.lower().split())
    for anchor in _candidate_evidence_anchors(resume):
        for phrase in _anchor_match_phrases(anchor):
            if _phrase_in_text(phrase, normalized):
                return True
    return False
