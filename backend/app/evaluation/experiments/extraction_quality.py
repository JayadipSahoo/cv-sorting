from __future__ import annotations

from typing import Any


def _norm_set(values: list[str] | None) -> set[str]:
    return {item.strip().casefold() for item in (values or []) if item and item.strip()}


def set_f1(predicted: list[str], expected: list[str]) -> dict[str, float | None]:
    pred = _norm_set(predicted)
    exp = _norm_set(expected)
    if not pred and not exp:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    if not pred or not exp:
        return {
            "precision": 0.0 if pred and not exp else (None if not pred else 0.0),
            "recall": 0.0 if exp and not pred else (None if not exp else 0.0),
            "f1": 0.0,
        }
    overlap = len(pred & exp)
    precision = overlap / len(pred)
    recall = overlap / len(exp)
    f1 = 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)
    return {"precision": precision, "recall": recall, "f1": f1}


def score_resume_extraction(
    *,
    name: str | None,
    skills: list[str],
    companies: list[str],
    project_names: list[str],
    expected: dict[str, Any],
    forbidden_skills: list[str] | None = None,
    forbidden_names: list[str] | None = None,
) -> dict[str, Any]:
    skills_metrics = set_f1(skills, list(expected.get("skills") or []))
    company_metrics = set_f1(companies, list(expected.get("companies") or []))
    project_metrics = set_f1(project_names, list(expected.get("project_names") or []))
    expected_name = (expected.get("name") or "").strip().casefold()
    name_ok = (name or "").strip().casefold() == expected_name if expected_name else name is None

    forbidden_hit = False
    for skill in forbidden_skills or []:
        if skill.casefold() in _norm_set(skills):
            forbidden_hit = True
    for bad_name in forbidden_names or []:
        if (name or "").strip().casefold() == bad_name.casefold():
            forbidden_hit = True

    components = [
        skills_metrics["f1"] or 0.0,
        company_metrics["f1"] or 0.0,
        project_metrics["f1"] or 0.0,
        1.0 if name_ok else 0.0,
    ]
    return {
        "name_match": name_ok,
        "skills": skills_metrics,
        "companies": company_metrics,
        "projects": project_metrics,
        "forbidden_content_hit": forbidden_hit,
        "quality_score": sum(components) / len(components),
    }


def score_job_extraction(
    *,
    title: str | None,
    required_skills: list[str],
    preferred_skills: list[str],
    experience_required_years: float | None,
    expected: dict[str, Any],
) -> dict[str, Any]:
    required_metrics = set_f1(required_skills, list(expected.get("required_skills") or []))
    preferred_metrics = set_f1(preferred_skills, list(expected.get("preferred_skills") or []))
    expected_title = (expected.get("title") or "").strip().casefold()
    title_ok = (title or "").strip().casefold() == expected_title if expected_title else True
    expected_years = expected.get("experience_required_years")
    years_ok = (
        True
        if expected_years is None
        else experience_required_years is not None
        and float(experience_required_years) == float(expected_years)
    )
    # Penalize required/preferred merge: preferred items appearing in required.
    merge_penalty = 0.0
    preferred_expected = _norm_set(list(expected.get("preferred_skills") or []))
    if preferred_expected & _norm_set(required_skills):
        merge_penalty = 0.25

    components = [
        required_metrics["f1"] or 0.0,
        preferred_metrics["f1"] or 0.0,
        1.0 if title_ok else 0.0,
        1.0 if years_ok else 0.0,
    ]
    quality = max(0.0, sum(components) / len(components) - merge_penalty)
    return {
        "title_match": title_ok,
        "years_match": years_ok,
        "required_skills": required_metrics,
        "preferred_skills": preferred_metrics,
        "required_preferred_merge": merge_penalty > 0,
        "quality_score": quality,
    }
