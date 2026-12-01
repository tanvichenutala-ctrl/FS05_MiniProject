def test_health_checks_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_prometheus_metrics_expose_route_latency_and_error_counters(client):
    client.get("/health")
    client.get("/not-a-real-route")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "ticket_api_requests_total" in response.text
    assert "ticket_api_request_duration_seconds" in response.text
    assert 'route="/health"' in response.text
    assert "ticket_api_request_errors_total" in response.text


def test_mock_ai_call_is_counted_without_fabricating_cost(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    email = "fs10-observability@example.com"
    password = "FS10-Synthetic-Pass!234"
    registration = client.post("/users", json={"name": "FS10 Synthetic User", "email": email, "password": password})
    assert registration.status_code == 201
    login = client.post("/auth/token", data={"username": email, "password": password})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.post(
        "/ai/triage",
        headers=headers,
        json={"title": "Synthetic VPN issue", "description": "VPN connection drops."},
    )
    assert response.status_code == 200
    assert response.json()["provider"] == "mock"

    metrics = client.get("/metrics").text
    assert 'ticket_ai_estimated_cost_usd_total{provider="mock"' not in metrics
