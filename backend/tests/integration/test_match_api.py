from app.domain.job import JobDescription
from app.domain.resume import Experience, Resume
from app.services.candidates.store import CandidateStore
from app.services.jobs.service import JobService


def test_create_match_endpoint(client, test_settings):
    job = JobService(test_settings).create_from_text(
        title="Backend Engineer",
        text="Required skills: Java, Kafka\nMinimum 3 years experience.",
    )
    assert job.job is not None

    resume = Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["Java", "Kafka"],
        experience=[Experience(company="Acme", role="Engineer", years=4, skills=["Java"])],
    )
    CandidateStore(test_settings).save(resume)

    response = client.post(
        "/api/v1/matches",
        json={"job_id": job.job_id, "candidate_ids": ["C001"]},
    )
    assert response.status_code == 202
    payload = response.json()
    assert payload["match_id"].startswith("M")
    assert payload["status"] == "completed"

    detail = client.get(f"/api/v1/matches/{payload['match_id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["results"][0]["candidate_id"] == "C001"
    assert body["results"][0]["name"] == "Jane Doe"
