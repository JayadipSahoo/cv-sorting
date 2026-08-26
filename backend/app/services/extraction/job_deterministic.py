import re
from dataclasses import dataclass


EXPERIENCE_YEARS_RE = re.compile(
    r"(?:minimum|min\.?|at least|\+)?\s*(\d+(?:\.\d+)?)\+?\s*(?:\+?\s*)?(?:years?(?:\s+of\s+experience)?|yrs?\.?)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DeterministicJobFields:
    title: str | None
    experience_required_years: float | None


def extract_experience_years(text: str) -> float | None:
    """Best-effort extraction of minimum years of experience from JD text."""
    matches = EXPERIENCE_YEARS_RE.findall(text)
    if not matches:
        return None
    values = [float(m) for m in matches]
    return max(values)


def extract_title_heuristic(text: str) -> str | None:
    """Use the first non-empty line as a title candidate when none is provided."""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lower = line.lower().rstrip(":")
        if lower in {"job description", "about the role", "overview", "requirements"}:
            continue
        if len(line) <= 120:
            return line
        break
    return None


def extract_deterministic_job_fields(text: str, *, title: str | None = None) -> DeterministicJobFields:
    return DeterministicJobFields(
        title=title.strip() if title and title.strip() else extract_title_heuristic(text),
        experience_required_years=extract_experience_years(text),
    )
