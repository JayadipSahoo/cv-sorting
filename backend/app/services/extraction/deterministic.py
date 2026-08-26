import re
from dataclasses import dataclass

EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
)
PHONE_RE = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,4}(?!\w)",
)
NAME_LINE_RE = re.compile(r"^[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z.'-]+){0,3}$")


@dataclass(frozen=True)
class DeterministicFields:
    name: str | None
    email: str | None
    phone: str | None


def extract_email(text: str) -> str | None:
    match = EMAIL_RE.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    """Extract a phone number; prefer explicitly labeled lines."""
    labeled_patterns = (
        re.compile(r"(?:phone|tel|mobile|cell)\s*[:#]?\s*(.+)$", re.IGNORECASE),
    )
    for line in text.splitlines():
        for pattern in labeled_patterns:
            match = pattern.search(line.strip())
            if not match:
                continue
            candidate = match.group(1).strip()
            digits = re.sub(r"\D", "", candidate)
            if 7 <= len(digits) <= 15:
                # Keep original formatting of the captured candidate
                return candidate.split()[0] if candidate else None

    # Fallback: any phone-like token in the document
    for match in PHONE_RE.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if 7 <= len(digits) <= 15:
            return candidate
    return None


def extract_name_heuristic(text: str) -> str | None:
    """Best-effort name from the first non-empty line that looks like a person name."""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or "@" in line or line.lower().startswith(("email", "phone", "tel")):
            continue
        # Skip section headers
        if line.lower().rstrip(":") in {
            "skills",
            "experience",
            "education",
            "projects",
            "summary",
            "objective",
            "certifications",
        }:
            continue
        if NAME_LINE_RE.match(line) and len(line.split()) <= 4:
            return line
        # Accept mixed-case first lines that are short
        words = line.split()
        if 1 <= len(words) <= 4 and all(w[:1].isalpha() for w in words) and len(line) <= 60:
            if not any(ch.isdigit() for ch in line):
                return line
        break
    return None


def extract_deterministic_fields(text: str) -> DeterministicFields:
    return DeterministicFields(
        name=extract_name_heuristic(text),
        email=extract_email(text),
        phone=extract_phone(text),
    )
