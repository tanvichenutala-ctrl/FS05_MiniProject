from fastapi.testclient import TestClient


def register_and_login(client: TestClient, email: str):
    password = "Synthetic-FS09-Password!234"
    registered = client.post("/users", json={"name": "FS09 Synthetic User", "email": email, "password": password})
    assert registered.status_code == 201, registered.text
    token = client.post("/auth/token", data={"username": email, "password": password})
    assert token.status_code == 200, token.text
    return registered.json()["id"], {"Authorization": f"Bearer {token.json()['access_token']}"}


def create_ticket(client: TestClient, user_id: int, headers: dict[str, str], title: str):
    response = client.post("/tickets", headers=headers, json={
        "title": title,
        "description": "Synthetic test ticket description.",
        "owner_id": user_id,
        "priority": "normal",
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_similar_resolved_tickets_returns_three_scored_seeded_examples(client, monkeypatch, tmp_path):
    monkeypatch.setenv("FS09_VECTOR_DB_PATH", str(tmp_path / "fs09-test-vectors.sqlite3"))
    monkeypatch.setenv("FS09_EMBEDDING_PROVIDER", "mock")
    user_id, headers = register_and_login(client, "fs09-search@example.com")
    ticket_id = create_ticket(client, user_id, headers, "Wireless network has no internet")

    response = client.post(f"/ai/similar-tickets/{ticket_id}", headers=headers)

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["ticket_id"] == ticket_id
    assert result["embedding_provider"] == "mock"
    assert len(result["items"]) == 3
    assert all(0 <= item["score"] <= 1 for item in result["items"])
    assert result["items"][0]["id"] == "KB-004"


def test_similar_resolved_tickets_requires_authentication(client):
    response = client.post("/ai/similar-tickets/1")
    assert response.status_code == 401


def test_employee_cannot_search_similar_tickets_for_another_users_ticket(client, monkeypatch, tmp_path):
    monkeypatch.setenv("FS09_VECTOR_DB_PATH", str(tmp_path / "fs09-test-vectors.sqlite3"))
    owner_id, owner_headers = register_and_login(client, "fs09-owner@example.com")
    other_id, other_headers = register_and_login(client, "fs09-other@example.com")
    other_ticket_id = create_ticket(client, other_id, other_headers, "Printer queue is stuck")

    response = client.post(f"/ai/similar-tickets/{other_ticket_id}", headers=owner_headers)

    assert response.status_code == 403
    assert response.json()["status"] == 403


def test_mock_similarity_evaluation_cases_have_a_relevant_top_three_match(monkeypatch, tmp_path):
    from app.vector_store import search_similar_tickets

    monkeypatch.setenv("FS09_VECTOR_DB_PATH", str(tmp_path / "fs09-eval.sqlite3"))
    monkeypatch.setenv("FS09_EMBEDDING_PROVIDER", "mock")
    result = search_similar_tickets("My laptop display flickers with lines across the screen", 3)
    assert "KB-001" in [item["id"] for item in result["items"]]
