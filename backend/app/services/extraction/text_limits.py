"""Helpers for robust text handling before LLM calls."""

from __future__ import annotations


def truncate_for_extraction(text: str, max_chars: int) -> tuple[str, bool]:
    """Return (text, was_truncated). max_chars <= 0 disables truncation."""
    if max_chars <= 0 or len(text) <= max_chars:
        return text, False
    return text[:max_chars], True


def _tokens(text: str) -> set[str]:
    return {part for part in "".join(
        ch.lower() if ch.isalnum() else " " for ch in text
    ).split() if part}


def skill_grounded_in_text(skill: str, raw_text: str) -> bool:
    """True when skill is supported by resume text (literal or token overlap)."""
    needle = " ".join(skill.lower().split())
    if not needle:
        return False
    haystack = " ".join(raw_text.lower().split())
    if needle in haystack:
        return True

    skill_tokens = _tokens(skill)
    text_tokens = _tokens(raw_text)
    if not skill_tokens or not text_tokens:
        return False

    # Accept when a meaningful skill token overlaps a resume token
    # (covers JS/Java, Postgres/PostgreSQL style alias expansions).
    for skill_token in skill_tokens:
        if len(skill_token) < 2:
            continue
        for text_token in text_tokens:
            if len(text_token) < 2:
                continue
            if skill_token == text_token:
                return True
            if len(skill_token) >= 3 and len(text_token) >= 3:
                if skill_token in text_token or text_token in skill_token:
                    return True
    return False


def filter_skills_to_text(skills: list[str], raw_text: str) -> list[str]:
    """Drop LLM-invented skills that are not grounded in the source text."""
    return [skill for skill in skills if skill_grounded_in_text(skill, raw_text)]
