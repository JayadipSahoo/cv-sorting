from app.domain.resume import Experience, Resume
from app.services.candidates.store import CandidateStore
from app.services.jobs.service import JobService


def test_delete_candidate_endpoint(client, test_settings):
    resume = Resume(
        candidate_id="C099",
        name="To Delete",
        skills=["Java"],
        experience=[Experience(company="Acme", role="Eng", years=2, skills=["Java"])],
    )
    CandidateStore(test_settings).save(resume)

    assert client.get("/api/v1/candidates/C099").status_code == 200
    deleted = client.delete("/api/v1/candidates/C099")
    assert deleted.status_code == 204
    assert client.get("/api/v1/candidates/C099").status_code == 404
    assert client.delete("/api/v1/candidates/C099").status_code == 404


def test_delete_job_endpoint(client, test_settings):
    created = JobService(test_settings).create_from_text(
        title="Temp Role",
        text="Required skills: Java\nMinimum 1 year experience.",
    )
    deleted = client.delete(f"/api/v1/jobs/{created.job_id}")
    assert deleted.status_code == 204
    assert client.delete(f"/api/v1/jobs/{created.job_id}").status_code == 404
