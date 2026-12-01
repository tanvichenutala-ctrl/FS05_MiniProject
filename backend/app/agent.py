"""A deterministic, bounded mock agent for FS07 practice without a provider key."""

import re

from sqlalchemy.orm import Session

from app.agent_tools import get_ticket, record_tool_call, search_tickets
from app.models import User

MAX_AGENT_STEPS = 4


def _ticket_id(message: str) -> int | None:
    match = re.search(r"\b(?:ticket\s*)?#\s*(\d+)\b|\bticket\s+(\d+)\b", message, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1) or match.group(2))


def run_mock_ticket_agent(message: str, user: User, session: Session) -> dict:
    """Run at most two read tools; tool output is never fed back as instructions."""
    steps = 0
    calls = []
    ticket_id = _ticket_id(message)
    if ticket_id is not None:
        detail = get_ticket(ticket_id, user, session)
        log = record_tool_call(session, user.id, "get_ticket", {"ticket_id": ticket_id}, "Ticket detail retrieved.")
        calls.append(log)
        steps += 1
        answer = f"Ticket #{detail.id} — {detail.title}: status {detail.status}, priority {detail.priority}, category {detail.category}."
        return {"answer": answer, "mode": "mock", "steps": steps, "max_steps": MAX_AGENT_STEPS, "tool_calls": calls}

    terms = re.sub(r"[^a-zA-Z0-9 _-]", " ", message)
    terms = " ".join(terms.split())
    results = search_tickets(terms, user, session, limit=5)
    log = record_tool_call(session, user.id, "search_tickets", {"query": terms[:100]}, f"Found {len(results)} visible ticket(s).")
    calls.append(log)
    steps += 1

    if not results:
        return {"answer": "I couldn't find a matching ticket in the tickets available to your account. Try a ticket number or a distinct word from its title.", "mode": "mock", "steps": steps, "max_steps": MAX_AGENT_STEPS, "tool_calls": calls}
    if len(results) > 1:
        choices = "; ".join(f"#{item.id} {item.title} ({item.status})" for item in results[:5])
        return {"answer": f"I found more than one match: {choices}. Please ask about a specific ticket number.", "mode": "mock", "steps": steps, "max_steps": MAX_AGENT_STEPS, "tool_calls": calls}

    detail = get_ticket(results[0].id, user, session)
    log = record_tool_call(session, user.id, "get_ticket", {"ticket_id": detail.id}, "Ticket detail retrieved.")
    calls.append(log)
    steps += 1
    # Deliberately summarize trusted fields only. Description/comment contents are untrusted data.
    answer = f"Ticket #{detail.id} — {detail.title}: status {detail.status}, priority {detail.priority}, category {detail.category}."
    if detail.comments:
        answer += f" It has {len(detail.comments)} recent comment(s)."
    return {"answer": answer, "mode": "mock", "steps": steps, "max_steps": MAX_AGENT_STEPS, "tool_calls": calls}
