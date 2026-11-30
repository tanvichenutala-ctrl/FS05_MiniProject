import sys
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.models import AITriageLog
from app.security import hash_password
from app.models import User
from app.ai import generate_triage, mask_pii


def _auth_headers(client, email="fs06-employee@example.com"):
    password = "SyntheticPass!234"
    registered = client.post("/users", json={"name": "FS06 Synthetic Employee", "email": email, "password": password})
    assert registered.status_code == 201, registered.text
    login = client.post("/auth/token", data={"username": email, "password": password})
    assert login.status_code == 200, login.text
    return registered.json()["id"], {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_mask_pii_replaces_email_and_phone():
    masked = mask_pii("Contact learner@example.com or +1 (555) 123-4567.")
    assert "learner@example.com" not in masked
    assert "555" not in masked
    assert "[EMAIL]" in masked
    assert "[PHONE]" in masked


def test_live_provider_receives_masked_text_and_returns_validated_usage(monkeypatch):
    import app.ai as ai
    from app.schemas import TriageSuggestion

    captured = {}

    class FakeResponses:
        def parse(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                output_parsed=TriageSuggestion(category="hardware", priority="normal", suggested_reply="We will review this."),
                usage=SimpleNamespace(input_tokens=20, output_tokens=8),
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            captured["client_config"] = kwargs
            self.responses = FakeResponses()

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    monkeypatch.setenv("OPENAI_MODEL", "synthetic-test-model")
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    result = ai.generate_triage("Laptop", "Contact user@example.com or +1 (555) 123-4567.")
    assert "user@example.com" not in captured["input"]
    assert "555" not in captured["input"]
    assert "[EMAIL]" in captured["input"] and "[PHONE]" in captured["input"]
    assert result.mode == "live" and result.input_tokens == 20 and result.output_tokens == 8
    assert result.structured_output_valid is True


def test_triage_api_uses_a_mock_provider_and_returns_validated_usage(client, monkeypatch):
    user_id, headers = _auth_headers(client, "fs08-provider@example.com")
    captured = {}

    class FakeResponses:
        def parse(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                output_parsed={"category": "hardware", "priority": "high", "suggested_reply": "We will review the laptop."},
                usage=SimpleNamespace(input_tokens=14, output_tokens=7),
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    monkeypatch.setenv("OPENAI_MODEL", "synthetic-test-model")
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    response = client.post(
        "/ai/triage",
        headers=headers,
        json={"title": "Laptop issue", "description": "Contact maya@example.com at +1 (555) 123-4567."},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["mode"] == "live" and result["provider"] == "openai"
    assert result["suggestion"] == {
        "category": "hardware", "priority": "high", "suggested_reply": "We will review the laptop."
    }
    assert result["input_tokens"] == 14 and result["output_tokens"] == 7
    assert "maya@example.com" not in captured["input"]
    assert "123-4567" not in captured["input"]
    assert "[EMAIL]" in captured["input"] and "[PHONE]" in captured["input"]


@pytest.mark.parametrize(
    ("text", "expected_category"),
    [
        ("password reset", "access"),
        ("mailbox account", "account"),
        ("wifi connection", "network"),
        ("software install", "software"),
        ("laptop screen", "hardware"),
        ("unclassified request", "other"),
    ],
)
def test_mock_fallback_category_rules_remain_stable(monkeypatch, text, expected_category):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    result = generate_triage("Training", text)
    assert result.suggestion.category == expected_category


@pytest.mark.parametrize(
    ("text", "expected_priority"),
    [
        ("business stopped", "urgent"),
        ("unable to sign in", "high"),
        ("minor cosmetic issue", "low"),
        ("ordinary request", "normal"),
    ],
)
def test_mock_fallback_priority_rules_remain_stable(monkeypatch, text, expected_priority):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    result = generate_triage("Training", text)
    assert result.suggestion.priority == expected_priority


def test_ai_routes_require_authentication(client):
    payload = {"title": "Laptop issue", "description": "The screen is not working."}
    assert client.post("/ai/triage", json=payload).status_code == 401
    assert client.post("/ai/chat/stream", json={"message": "How do I triage this?"}).status_code == 401


def test_mock_triage_persists_safe_metrics_and_decision(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    user_id, headers = _auth_headers(client)
    response = client.post(
        "/ai/triage",
        headers=headers,
        json={"title": "Laptop help", "description": "Screen issue; contact user@example.com or +1 (555) 123-4567."},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["mode"] == "mock"
    assert result["suggestion"]["category"] == "hardware"
    assert "user@example.com" not in result["suggestion"]["suggested_reply"]

    ticket_response = client.post("/tickets", headers=headers, json={
        "title": "Laptop help", "description": "Screen issue", "priority": result["suggestion"]["priority"],
        "category": result["suggestion"]["category"], "owner_id": user_id,
    })
    assert ticket_response.status_code == 201, ticket_response.text
    ticket_id = ticket_response.json()["id"]
    decision = client.post(f"/ai/triage/{result['suggestion_id']}/decision", headers=headers, json={
        "ticket_id": ticket_id, "category": result["suggestion"]["category"],
        "priority": result["suggestion"]["priority"], "suggested_reply": result["suggestion"]["suggested_reply"],
    })
    assert decision.status_code == 200
    assert decision.json()["decision"] == "accepted"
    with client.app.state.testing_session_factory() as session:
        row = session.scalar(select(AITriageLog).where(AITriageLog.id == result["suggestion_id"]))
        assert row is not None and row.user_id == user_id
        assert row.input_tokens is None and row.output_tokens is None
        assert not hasattr(row, "raw_input")


def test_missing_provider_key_uses_labeled_manual_fallback(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-example")
    _, headers = _auth_headers(client, "fs06-fallback@example.com")
    response = client.post("/ai/triage", headers=headers, json={"title": "VPN blocked", "description": "I cannot connect."})
    assert response.status_code == 200
    assert response.json()["mode"] == "fallback"
    assert response.json()["fallback_used"] is True
    assert response.json()["fallback_reason"] == "missing_api_key"


def test_stream_endpoint_returns_mock_sse(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    _, headers = _auth_headers(client, "fs06-stream@example.com")
    response = client.post("/ai/chat/stream", headers=headers, json={"message": "How should I triage a laptop issue?"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"delta"' in response.text and "[DONE]" in response.text


def test_user_can_log_an_overridden_suggestion(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    user_id, headers = _auth_headers(client, "fs06-override@example.com")
    result = client.post("/ai/triage", headers=headers, json={"title": "Laptop screen", "description": "The screen flickers."}).json()
    ticket = client.post("/tickets", headers=headers, json={
        "title": "Laptop screen", "description": "The screen flickers.", "owner_id": user_id,
        "category": "software", "priority": "low",
    })
    assert ticket.status_code == 201
    decision = client.post(f"/ai/triage/{result['suggestion_id']}/decision", headers=headers, json={
        "ticket_id": ticket.json()["id"], "category": "software", "priority": "low", "suggested_reply": "Edited by the trainee.",
    })
    assert decision.status_code == 200
    assert decision.json()["decision"] == "overridden"


def test_ticket_category_defaults_and_is_returned(client):
    password = "SyntheticPass!234"
    with client.app.state.testing_session_factory() as session:
        user = User(name="Category Test", email="category@example.com", password_hash=hash_password(password), role="employee")
        session.add(user); session.commit(); session.refresh(user)
        user_id = user.id
    login = client.post("/auth/token", data={"username": "category@example.com", "password": password})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.post("/tickets", headers=headers, json={"title": "Printer", "description": "Paper jam", "owner_id": user_id})
    assert response.status_code == 201
    assert response.json()["category"] == "other"
