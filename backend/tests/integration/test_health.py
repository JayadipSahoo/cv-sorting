def test_health_endpoint_returns_ok(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["version"] == "0.1.0-test"
    assert payload["database"] == "connected"


def test_health_endpoint_reports_version(client):
    response = client.get("/api/v1/health")
    assert response.json()["version"] == "0.1.0-test"
