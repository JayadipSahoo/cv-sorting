from app.domain.resume import Experience, Resume
from app.services.matching.evidence import (
    build_candidate_evidence_corpus,
    evidence_traces_to_candidate,
)
from tests.fixtures.evaluation_samples import BACKEND_RESUME


def test_evidence_traces_when_company_mentioned():
    assert evidence_traces_to_candidate(
        "4 years Java experience at Acme Corp",
        BACKEND_RESUME,
    )


def test_evidence_traces_partial_company_token():
    assert evidence_traces_to_candidate(
        "Java experience at Acme",
        BACKEND_RESUME,
    )


def test_evidence_traces_when_project_mentioned():
    assert evidence_traces_to_candidate(
        "Used Kafka in Order Processing System project",
        BACKEND_RESUME,
    )


def test_skill_only_evidence_does_not_trace():
    assert not evidence_traces_to_candidate(
        "Candidate has Java listed in skills",
        BACKEND_RESUME,
    )


def test_fabricated_evidence_does_not_trace():
    assert not evidence_traces_to_candidate(
        "10 years Java at MegaCorp International",
        BACKEND_RESUME,
    )


def test_empty_evidence_does_not_trace():
    assert not evidence_traces_to_candidate("", BACKEND_RESUME)


def test_corpus_includes_skills_experience_projects():
    corpus = build_candidate_evidence_corpus(BACKEND_RESUME)
    assert "java" in corpus
    assert "acme corp" in corpus
    assert "order processing system" in corpus
