from app.services.jobs.service import JobService
from tests.fixtures.job_samples import NORMAL_JD_TEXT


def test_create_job_json_endpoint(client):
    response = client.post(
        "/api/v1/jobs",
        json={"title": "Backend Engineer", "text": NORMAL_JD_TEXT},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["job_id"].startswith("JOB")
    assert payload["title"] == "Backend Engineer"
    assert payload["status"] in {"created", "partially_structured"}


def test_create_job_rejects_empty_text(client):
    response = client.post(
        "/api/v1/jobs",
        json={"title": "Backend Engineer", "text": "   "},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["detail"]["code"] == "EMPTY_TEXT"


def test_create_job_from_txt_upload(client):
    response = client.post(
        "/api/v1/jobs",
        data={"title": "Backend Engineer"},
        files={"file": ("job.txt", NORMAL_JD_TEXT.encode("utf-8"), "text/plain")},
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Backend Engineer"
