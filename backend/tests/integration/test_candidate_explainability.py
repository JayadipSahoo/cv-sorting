from app.domain.job import JobDescription
from app.domain.resume import Experience, Project, Resume
from app.services.candidates.store import CandidateStore
from app.services.matches.service import MatchService


def _resume() -> Resume:
    return Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java", "Spring Boot", "Kafka"],
        experience=[
            Experience(
                company="Acme Corp",
                role="Backend Engineer",
                years=4,
                skills=["Java", "Kafka"],
            )
        ],
        projects=[
            Project(name="Order Processing System", technologies=["Java", "Kafka"])
        ],
    )


def _job() -> JobDescription:
    return JobDescription(
        job_id="JOB001",
        title="Backend Engineer",
        required_skills=["Java", "Spring Boot", "Kafka"],
        preferred_skills=["Docker"],
        experience_required_years=3,
    )


def test_candidate_detail_with_match_explanation(client, test_settings):
    candidates = CandidateStore(test_settings)
    candidates.save(_resume())

    match_service = MatchService(test_settings)
    match_id, explanations = match_service.create_completed_match(
        job=_job(),
        resumes=[_resume()],
        semantic_scores={"C001": 0.85},
    )
    assert explanations[0].requirement_scores

    response = client.get(f"/api/v1/candidates/C001?match_id={match_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["candidate_id"] == "C001"
    assert payload["name"] == "Jane Doe"
    assert payload["match_result"] is not None
    match_result = payload["match_result"]
    assert match_result["overall_score"] >= 0
    assert "component_scores" in match_result
    assert "requirement_scores" in match_result
    assert "strengths" in match_result
    assert "gaps" in match_result
    assert "recommendation" in match_result

    for item in match_result["requirement_scores"]:
        if item.get("score") and item["score"] > 0:
            assert item.get("evidence")
            assert item.get("missing_data") is False
        if item.get("missing_data"):
            assert item.get("evidence") is None
            assert item.get("missing_reason")


def test_candidate_not_found(client):
    response = client.get("/api/v1/candidates/C999")
    assert response.status_code == 404


def test_match_candidate_explanation_endpoint(client, test_settings):
    CandidateStore(test_settings).save(_resume())
    match_id, _ = MatchService(test_settings).create_completed_match(
        job=_job(),
        resumes=[_resume()],
        semantic_scores={"C001": 0.7},
    )

    response = client.get(f"/api/v1/matches/{match_id}/candidates/C001")
    assert response.status_code == 200
    payload = response.json()
    assert payload["match_id"] == match_id
    assert payload["candidate_id"] == "C001"
    assert isinstance(payload["component_scores"], list)
    assert isinstance(payload["requirement_scores"], list)


def test_match_summary_lists_ranked_candidates(client, test_settings):
    weak = Resume(candidate_id="C002", name="Weak", skills=["SEO"])
    CandidateStore(test_settings).save(_resume())
    CandidateStore(test_settings).save(weak)
    match_id, _ = MatchService(test_settings).create_completed_match(
        job=_job(),
        resumes=[_resume(), weak],
        semantic_scores={"C001": 0.9, "C002": 0.1},
    )

    response = client.get(f"/api/v1/matches/{match_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert len(payload["results"]) == 2
    assert payload["results"][0]["rank"] == 1
