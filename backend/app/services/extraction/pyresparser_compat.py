"""pyresparser-compatible structured field extraction from resume text.

The original ``pyresparser`` package is largely unmaintained for modern Python.
This module provides the same recruiter-facing fields (name, email, phone, skills,
education/experience cues) using regex and section heuristics on text already
extracted via PyMuPDF / python-docx — the maintained open-resume style path.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.services.extraction.deterministic import extract_deterministic_fields

_SKILL_SPLIT = re.compile(r"[,|;/•·]|\band\b", re.IGNORECASE)
_SECTION_HEADERS = {
    "skills": "skills",
    "technical skills": "skills",
    "technologies": "skills",
    "experience": "experience",
    "work experience": "experience",
    "education": "education",
    "projects": "projects",
}


@dataclass
class PyResparserCompatResult:
    """Subset of fields historically returned by pyresparser."""

    name: str | None = None
    email: str | None = None
    mobile_number: str | None = None
    skills: list[str] = field(default_factory=list)
    education: list[str] = field(default_factory=list)
    experience: list[str] = field(default_factory=list)
    raw_sections: dict[str, str] = field(default_factory=dict)


def extract_pyresparser_fields(text: str) -> PyResparserCompatResult:
    """Extract pyresparser-like fields from plain resume text."""
    deterministic = extract_deterministic_fields(text)
    sections = _split_sections(text)
    skills = _skills_from_section(sections.get("skills", ""))
    if not skills:
        skills = _skills_from_whole_text(text)

    return PyResparserCompatResult(
        name=deterministic.name,
        email=deterministic.email,
        mobile_number=deterministic.phone,
        skills=skills,
        education=_lines_from_section(sections.get("education", "")),
        experience=_lines_from_section(sections.get("experience", "")),
        raw_sections=sections,
    )


def _split_sections(text: str) -> dict[str, str]:
    lines = text.splitlines()
    current = "preamble"
    buckets: dict[str, list[str]] = {"preamble": []}
    for raw in lines:
        key = raw.strip().lower().rstrip(":")
        mapped = _SECTION_HEADERS.get(key)
        if mapped:
            current = mapped
            buckets.setdefault(current, [])
            continue
        buckets.setdefault(current, []).append(raw)
    return {name: "\n".join(parts).strip() for name, parts in buckets.items() if parts}


def _skills_from_section(section: str) -> list[str]:
    if not section.strip():
        return []
    skills: list[str] = []
    for part in _SKILL_SPLIT.split(section.replace("\n", ",")):
        cleaned = part.strip(" .-•\t")
        if 1 < len(cleaned) <= 40 and not cleaned.lower().startswith("skill"):
            skills.append(cleaned)
    return _dedupe(skills)


def _skills_from_whole_text(text: str) -> list[str]:
    # Lightweight fallback: capitalized tech-looking tokens are deferred to LLM;
    # here we only pull comma lists on a "Skills" inline line.
    for line in text.splitlines():
        if "skill" in line.lower() and ("," in line or "|" in line):
            return _skills_from_section(line.split(":", 1)[-1])
    return []


def _lines_from_section(section: str) -> list[str]:
    return [line.strip() for line in section.splitlines() if line.strip()][:12]


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out
