from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app.models import Ticket, User
from app.security import JWT_ALGORITHM, JWT_AUDIENCE, JWT_ISSUER


def register_user(client, email, name="Training User", password="SyntheticPass!234"):
    response = client.post(
        "/users",
        json={"name": name, "email": email, "password": password},
    )
    assert response.status_code == 201, response.text
    token_response = client.post("/auth/token", data={"username": email, "password": password})
    assert token_response.status_code == 200, token_response.text
    return response.json()["id"], {"Authorization": f"Bearer {token_response.json()['access_token']}"}


def promote_to_agent(client, user_id):
    with client.app.state.testing_session_factory() as session:
        user = session.get(User, user_id)
        user.role = "agent"
        session.commit()


def test_task_crud_and_http_semantics(client):
    created = client.post("/tasks", json={"title": "Repair laptop", "description": "Synthetic task"})
    assert created.status_code == 201
    task_id = created.json()["id"]
    assert client.get(f"/tasks/{task_id}").json()["title"] == "Repair laptop"
    replaced = client.put(f"/tasks/{task_id}", json={"title": "Replace laptop", "description": "Updated"})
    assert replaced.status_code == 200
    patched = client.patch(f"/tasks/{task_id}", json={"description": "Part ordered"})
    assert patched.json()["title"] == "Replace laptop"
    assert patched.json()["description"] == "Part ordered"
    assert client.delete(f"/tasks/{task_id}").status_code == 204
    assert client.get(f"/tasks/{task_id}").status_code == 404


def test_validation_and_problem_details(client):
    invalid = client.post("/tasks", json={"title": ""})
    assert invalid.status_code == 422
    assert invalid.headers["content-type"].startswith("application/problem+json")
    assert invalid.json()["title"] == "Validation Error"
    missing = client.get("/tasks/999")
    assert missing.status_code == 404
    assert missing.json()["status"] == 404
    assert "Traceback" not in missing.text


def test_patch_does_not_allow_null_for_required_fields(client):
    task_id = client.post("/tasks", json={"title": "Keep title"}).json()["id"]
    response = client.patch(f"/tasks/{task_id}", json={"title": None})
    assert response.status_code == 422


def test_ticket_relationship_filters_pagination_and_comments(client):
    owner_id, headers = register_user(client, "sample@example.com", "Sample Learner")
    first = client.post("/tickets", headers=headers, json={"title": "Printer issue", "description": "Synthetic", "priority": "high", "owner_id": owner_id})
    second = client.post("/tickets", headers=headers, json={"title": "Account access", "description": "Synthetic", "status": "in_progress", "owner_id": owner_id})
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["sla_due_at"].endswith("Z")
    assert first.json()["is_overdue"] is False
    with client.app.state.testing_session_factory() as session:
        stored = session.get(Ticket, first.json()["id"])
        stored.sla_due_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()
    assert client.get(f"/tickets/{first.json()['id']}", headers=headers).json()["is_overdue"] is True
    page = client.get("/tickets?status=open&priority=high&limit=1&offset=0", headers=headers).json()
    assert page["total"] == 1 and len(page["items"]) == 1
    comment = client.post(f"/tickets/{first.json()['id']}/comments", headers=headers, json={"body": "Synthetic follow-up"})
    assert comment.status_code == 201
    assert len(client.get(f"/tickets/{first.json()['id']}/comments", headers=headers).json()) == 1
    assert client.get("/tickets?limit=0", headers=headers).status_code == 422
    assert client.get("/tickets/summary", headers=headers).json() == {"open": 1, "in_progress": 1, "closed": 0, "overdue": 1}


def test_ticket_rejects_unknown_owner(client):
    user_id, headers = register_user(client, "owner@example.com")
    promote_to_agent(client, user_id)
    response = client.post("/tickets", headers=headers, json={"title": "No owner", "description": "Synthetic", "owner_id": 999})
    assert response.status_code == 404
    assert response.json()["title"] == "Not Found"


def test_registration_hashes_password_and_cannot_self_assign_agent(client):
    privilege_attempt = client.post(
        "/users",
        json={"name": "Safe Demo", "email": "safe@example.com", "password": "SyntheticPass!234", "role": "agent"},
    )
    assert privilege_attempt.status_code == 422
    response = client.post(
        "/users",
        json={"name": "Safe Demo", "email": "safe@example.com", "password": "SyntheticPass!234"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "employee"
    assert "password" not in response.json() and "password_hash" not in response.json()
    with client.app.state.testing_session_factory() as session:
        user = session.scalar(select(User).where(User.email == "safe@example.com"))
        assert user.password_hash != "SyntheticPass!234"
        assert user.password_hash.startswith("$argon2id$")
    bad_login = client.post("/auth/token", data={"username": "safe@example.com", "password": "wrong-password"})
    assert bad_login.status_code == 401


def test_ticket_and_user_routes_require_authentication(client):
    user_id, headers = register_user(client, "auth@example.com")
    ticket = client.post("/tickets", headers=headers, json={"title": "Private", "description": "Synthetic", "owner_id": user_id}).json()
    ticket_id = ticket["id"]
    protected_requests = [
        client.get("/tickets"),
        client.post("/tickets", json={"title": "No auth", "description": "Synthetic", "owner_id": user_id}),
        client.get(f"/tickets/{ticket_id}"),
        client.put(f"/tickets/{ticket_id}", json={"title": "No auth", "description": "Synthetic", "owner_id": user_id}),
        client.patch(f"/tickets/{ticket_id}", json={"status": "closed"}),
        client.delete(f"/tickets/{ticket_id}"),
        client.get(f"/tickets/{ticket_id}/comments"),
        client.post(f"/tickets/{ticket_id}/comments", json={"body": "No auth"}),
        client.get(f"/users/{user_id}"),
        client.get("/auth/me"),
        client.get("/tickets/summary"),
    ]
    assert all(response.status_code == 401 for response in protected_requests)
    assert protected_requests[0].headers.get("www-authenticate") == "Bearer"


def test_employee_can_access_own_ticket_but_not_another_users_ticket_comments_or_updates(client):
    employee_id, employee_headers = register_user(client, "employee@example.com", "Employee")
    other_id, other_headers = register_user(client, "other@example.com", "Other Employee")
    own = client.post("/tickets", headers=employee_headers, json={"title": "Own", "description": "Synthetic", "owner_id": employee_id}).json()
    other = client.post("/tickets", headers=other_headers, json={"title": "Other", "description": "Synthetic", "owner_id": other_id}).json()
    assert client.get(f"/tickets/{own['id']}", headers=employee_headers).status_code == 200
    own_list = client.get("/tickets", headers=employee_headers).json()
    assert [item["id"] for item in own_list["items"]] == [own["id"]]
    forged_owner = client.post(
        "/tickets",
        headers=employee_headers,
        json={"title": "Attempted reassignment", "description": "Synthetic", "owner_id": other_id},
    )
    assert forged_owner.status_code == 403
    assert client.get(f"/tickets/{other['id']}", headers=employee_headers).status_code == 403
    assert client.get(f"/tickets/{other['id']}/comments", headers=employee_headers).status_code == 403
    assert client.post(f"/tickets/{other['id']}/comments", headers=employee_headers, json={"body": "Blocked"}).status_code == 403
    assert client.patch(f"/tickets/{other['id']}", headers=employee_headers, json={"status": "closed"}).status_code == 403
    assert client.put(f"/tickets/{other['id']}", headers=employee_headers, json={"title": "Blocked", "description": "Synthetic", "owner_id": employee_id}).status_code == 403
    assert client.delete(f"/tickets/{other['id']}", headers=employee_headers).status_code == 403
    assert client.get(f"/tickets/{other['id']}", headers=other_headers).status_code == 200


def test_agent_can_access_and_update_another_employees_ticket_and_comments(client):
    employee_id, employee_headers = register_user(client, "owner2@example.com", "Ticket Owner")
    agent_id, agent_headers = register_user(client, "agent@example.com", "Training Agent")
    promote_to_agent(client, agent_id)
    ticket = client.post("/tickets", headers=employee_headers, json={"title": "Agent review", "description": "Synthetic", "owner_id": employee_id}).json()
    assert client.get(f"/tickets/{ticket['id']}", headers=agent_headers).status_code == 200
    comment = client.post(f"/tickets/{ticket['id']}/comments", headers=agent_headers, json={"body": "Synthetic agent note"})
    assert comment.status_code == 201
    assert len(client.get(f"/tickets/{ticket['id']}/comments", headers=agent_headers).json()) == 1
    changed = client.patch(f"/tickets/{ticket['id']}", headers=agent_headers, json={"status": "in_progress"})
    assert changed.status_code == 200 and changed.json()["status"] == "in_progress"
    assert client.get("/tickets", headers=agent_headers).json()["total"] == 1


def test_expired_token_is_rejected(client, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-that-is-long-enough-123456")
    user_id, _ = register_user(client, "expired@example.com")
    now = datetime.now(UTC)
    expired = jwt.encode(
        {"sub": str(user_id), "iat": now - timedelta(minutes=5), "exp": now - timedelta(minutes=1), "iss": JWT_ISSUER, "aud": JWT_AUDIENCE},
        "test-only-secret-that-is-long-enough-123456",
        algorithm=JWT_ALGORITHM,
    )
    response = client.get("/tickets", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401


def test_malformed_token_is_rejected(client):
    response = client.get("/tickets", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


def test_ticket_priority_change_restarts_sla_and_summary_is_role_scoped(client):
    from datetime import datetime

    employee_id, employee_headers = register_user(client, "sla-owner@example.com", "SLA Owner")
    second_id, second_headers = register_user(client, "sla-other@example.com", "Other Owner")
    agent_id, agent_headers = register_user(client, "sla-agent@example.com", "SLA Agent")
    promote_to_agent(client, agent_id)

    first = client.post("/tickets", headers=employee_headers, json={"title": "Own open", "description": "Synthetic", "owner_id": employee_id}).json()
    client.post("/tickets", headers=second_headers, json={"title": "Other closed", "description": "Synthetic", "status": "closed", "owner_id": second_id})
    assert client.get("/tickets/summary", headers=employee_headers).json() == {"open": 1, "in_progress": 0, "closed": 0, "overdue": 0}

    previous_due = datetime.fromisoformat(first["sla_due_at"])
    denied = client.patch(f"/tickets/{first['id']}", headers=employee_headers, json={"priority": "urgent"})
    assert denied.status_code == 403
    changed = client.patch(f"/tickets/{first['id']}", headers=agent_headers, json={"priority": "urgent"})
    assert changed.status_code == 200
    new_due = datetime.fromisoformat(changed.json()["sla_due_at"])
    assert new_due != previous_due
    assert new_due.tzinfo is not None
    assert client.get("/tickets/summary", headers=agent_headers).json() == {"open": 1, "in_progress": 0, "closed": 1, "overdue": 0}
