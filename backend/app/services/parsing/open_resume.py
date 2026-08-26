"""Open-resume / pyresparser-style document + field extraction.

open-resume is a full application (not a pip library). This module provides the
same capability: PDF/DOCX → plain text → structured contact/skills fields.
When the legacy ``pyresparser`` package is installed, file-based extraction
prefers it; otherwise we use PyMuPDF / python-docx + section heuristics.
"""

from __future__ import annotations

import logging
from pathlib import Path

from app.services.extraction.pyresparser_compat import (
    PyResparserCompatResult,
    extract_pyresparser_fields,
)
from app.services.parsing.service import TextExtractionService

logger = logging.getLogger(__name__)


class OpenResumeParser:
    """Resume Matcher document parser (open-resume style + optional pyresparser)."""

    def __init__(self, text_service: TextExtractionService | None = None) -> None:
        self._text_service = text_service or TextExtractionService()

    def extract_text(self, path: Path) -> str:
        return self._text_service.extract(path)

    def extract_fields_from_text(self, text: str) -> PyResparserCompatResult:
        return extract_pyresparser_fields(text)

    def extract_fields_from_file(self, path: Path) -> PyResparserCompatResult:
        pyresparser_result = _try_pyresparser(path)
        if pyresparser_result is not None:
            return pyresparser_result
        text = self.extract_text(path)
        return self.extract_fields_from_text(text)


def _try_pyresparser(path: Path) -> PyResparserCompatResult | None:
    try:
        from pyresparser import ResumeParser  # type: ignore[import-not-found]
    except ImportError:
        return None

    try:
        raw = ResumeParser(str(path)).get_extracted_data() or {}
    except Exception as exc:  # noqa: BLE001
        logger.info(
            "pyresparser failed; using open-resume text heuristics",
            extra={"extra_fields": {"path": str(path), "error": str(exc)}},
        )
        return None

    skills = raw.get("skills") or []
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]

    education = raw.get("education") or []
    if isinstance(education, str):
        education = [education]

    experience = raw.get("experience") or []
    if isinstance(experience, str):
        experience = [experience]

    return PyResparserCompatResult(
        name=raw.get("name"),
        email=raw.get("email"),
        mobile_number=raw.get("mobile_number") or raw.get("mobile"),
        skills=list(skills),
        education=[str(x) for x in education],
        experience=[str(x) for x in experience],
        raw_sections={"pyresparser": "true"},
    )
