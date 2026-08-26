import math

import pytest

from app.domain.job import JobDescription
from app.domain.resume import Experience, Project, Resume
from app.providers.embeddings.base import EmbeddingVector
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.services.matching.embedding_cache import EmbeddingCache
from app.services.matching.embedding_matcher import EmbeddingMatcher
from app.services.matching.representations import (
    build_candidate_embedding_text,
    build_job_embedding_text,
)
from app.services.matching.similarity import cosine_similarity


BACKEND_VECTOR = [1.0, 0.0, 0.0, 0.0]
RELATED_BACKEND_VECTOR = [0.95, 0.05, 0.0, 0.0]
UNRELATED_MARKETING_VECTOR = [0.0, 1.0, 0.0, 0.0]


def _backend_job() -> JobDescription:
    return JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka"],
        responsibilities=["Build REST APIs", "Design event-driven microservices"],
    )


def _backend_resume() -> Resume:
    return Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java", "Spring Boot", "Kafka"],
        experience=[
            Experience(
                company="Acme",
                role="Backend Engineer",
                skills=["Java", "Kafka"],
                responsibilities=["Built REST APIs"],
            )
        ],
        projects=[
            Project(
                name="Order Processing System",
                description="Event-driven microservices pipeline",
                technologies=["Java", "Kafka"],
            )
        ],
    )


def _marketing_resume() -> Resume:
    return Resume(
        candidate_id="C002",
        name="John Smith",
        skills=["SEO", "Content Strategy", "Social Media"],
        experience=[
            Experience(
                company="Brand Co",
                role="Marketing Manager",
                responsibilities=["Managed ad campaigns"],
            )
        ],
    )


def _fake_provider() -> FakeEmbeddingProvider:
    return FakeEmbeddingProvider(
        profile_vectors={
            "backend engineer": BACKEND_VECTOR,
            "backend": BACKEND_VECTOR,
            "java": RELATED_BACKEND_VECTOR,
            "marketing": UNRELATED_MARKETING_VECTOR,
            "seo": UNRELATED_MARKETING_VECTOR,
        }
    )


def test_cosine_similarity_identical_vectors():
    assert cosine_similarity([1.0, 0.0, 0.0], [1.0, 0.0, 0.0]) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_vectors():
    assert cosine_similarity([1.0, 0.0, 0.0], [0.0, 1.0, 0.0]) == pytest.approx(0.0)


def test_cosine_similarity_handles_empty_vectors():
    assert cosine_similarity([], [1.0, 0.0]) == 0.0
    assert cosine_similarity([1.0, 0.0], []) == 0.0


def test_build_candidate_embedding_text_includes_skills_projects_experience():
    text = build_candidate_embedding_text(_backend_resume())
    assert "Java" in text
    assert "Order Processing System" in text
    assert "Backend Engineer" in text


def test_build_job_embedding_text_includes_title_required_skills_responsibilities():
    text = build_job_embedding_text(_backend_job())
    assert "Backend Engineer" in text
    assert "Required skills" in text
    assert "REST APIs" in text
    assert "Docker" not in text


def test_related_candidate_scores_higher_than_unrelated(test_settings):
    provider = _fake_provider()
    matcher = EmbeddingMatcher(test_settings, provider=provider)

    related = matcher.compare(_backend_resume(), _backend_job())
    unrelated = matcher.compare(_marketing_resume(), _backend_job())

    assert related.status == "computed"
    assert unrelated.status == "computed"
    assert related.similarity is not None
    assert unrelated.similarity is not None
    assert related.similarity > unrelated.similarity


def test_empty_candidate_text_is_handled_safely(test_settings):
    empty_resume = Resume(candidate_id="C003", name="Empty Candidate")
    matcher = EmbeddingMatcher(test_settings, provider=_fake_provider())

    result = matcher.compare(empty_resume, _backend_job())

    assert result.status == "missing_candidate_text"
    assert result.similarity is None
    assert result.reason is not None


def test_empty_job_text_is_handled_safely(test_settings, monkeypatch):
    monkeypatch.setattr(
        "app.services.matching.embedding_matcher.build_job_embedding_text",
        lambda _job: "",
    )
    matcher = EmbeddingMatcher(test_settings, provider=_fake_provider())

    result = matcher.compare(_backend_resume(), _backend_job())

    assert result.status == "missing_job_text"
    assert result.similarity is None


def test_embedding_cache_avoids_repeat_provider_calls(test_settings, tmp_path):
    provider = _fake_provider()
    cache = EmbeddingCache(tmp_path / "embedding_cache")
    matcher = EmbeddingMatcher(test_settings, provider=provider, cache=cache)

    first = matcher.compare(_backend_resume(), _backend_job())
    call_count_after_first = len(provider.calls)
    second = matcher.compare(_backend_resume(), _backend_job())

    assert first.status == "computed"
    assert second.status == "computed"
    assert first.similarity == second.similarity
    assert len(provider.calls) == call_count_after_first


def test_provider_can_be_replaced_without_changing_domain_code(test_settings):
    class CustomProvider(FakeEmbeddingProvider):
        @property
        def model_name(self) -> str:
            return "custom-model"

    provider = CustomProvider(profile_vectors={"backend": BACKEND_VECTOR})
    matcher = EmbeddingMatcher(test_settings, provider=provider)
    result = matcher.compare(_backend_resume(), _backend_job())

    assert result.model == "custom-model"
    assert result.status == "computed"


def test_fake_provider_normalizes_vectors():
    provider = FakeEmbeddingProvider(profile_vectors={"backend": [2.0, 0.0, 0.0, 0.0]})
    vector = provider.embed("backend engineer role")
    norm = math.sqrt(sum(v * v for v in vector.values))
    assert norm == pytest.approx(1.0)


def test_empty_embedding_vector_is_handled_safely(test_settings):
    provider = FakeEmbeddingProvider()
    matcher = EmbeddingMatcher(test_settings, provider=provider)
    result = matcher.compare(Resume(candidate_id="C004", name="No Data"), _backend_job())
    assert result.status == "missing_candidate_text"
    assert result.similarity is None
