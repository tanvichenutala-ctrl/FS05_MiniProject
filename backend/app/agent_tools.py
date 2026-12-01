"""Authenticated ticket tools shared by the mock agent and MCP API."""

import json
import re

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import mask_pii
from app.models import AgentToolCallLog, Comment, Ticket, User
from app.schemas import AgentCommentPreview, AgentTicketDetail, AgentTicketSummary


def _visible_ticket_query(user: User):
    statement = select(Ticket).order_by(Ticket.id)
    if user.role != "agent":
        statement = statement.where(Ticket.owner_id == user.id)
    return statement


def search_tickets(query: str, user: User, session: Session, limit: int = 10) -> list[AgentTicketSummary]:
    """Search only tickets the authenticated user is permitted to see."""
    normalized = " ".join(query.split()).casefold()
    if not normalized:
        return []
    terms = [term for term in re.findall(r"[a-z0-9_-]+", normalized) if term not in {"what", "whats", "is", "the", "of", "my", "me", "show", "find", "search", "status", "ticket", "tickets", "please", "tell"}]
    if not terms:
        terms = [normalized]
    tickets = session.scalars(_visible_ticket_query(user).limit(200)).all()
    matched = []
    for ticket in tickets:
        haystack = f"{ticket.title} {ticket.description} {ticket.status} {ticket.category} {ticket.priority}".casefold()
        if all(term in haystack for term in terms):
            matched.append(AgentTicketSummary(
                id=ticket.id,
                title=ticket.title,
                status=ticket.status,
                category=ticket.category,
                priority=ticket.priority,
                owner_id=ticket.owner_id,
            ))
            if len(matched) >= max(1, min(limit, 20)):
                break
    return matched


def get_ticket(ticket_id: int, user: User, session: Session) -> AgentTicketDetail:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if user.role != "agent" and ticket.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this ticket.")
    comments = session.scalars(
        select(Comment).where(Comment.ticket_id == ticket.id).order_by(Comment.id).limit(10)
    ).all()
    return AgentTicketDetail(
        id=ticket.id,
        title=ticket.title,
        status=ticket.status,
        category=ticket.category,
        priority=ticket.priority,
        owner_id=ticket.owner_id,
        description=mask_pii(ticket.description),
        comments=[AgentCommentPreview(id=item.id, body=mask_pii(item.body), created_at=item.created_at) for item in comments],
    )


def record_tool_call(
    session: Session,
    user_id: int,
    tool_name: str,
    arguments: dict,
    result_summary: str,
    *,
    outcome: str = "success",
    approval_required: bool = False,
) -> AgentToolCallLog:
    # Minimize and mask text before persistence; never store full ticket bodies here.
    safe_json = mask_pii(json.dumps(arguments, ensure_ascii=False, sort_keys=True))
    entry = AgentToolCallLog(
        user_id=user_id,
        tool_name=tool_name,
        arguments_json=safe_json,
        result_summary=mask_pii(result_summary)[:240],
        outcome=outcome,
        approval_required=approval_required,
    )
    session.add(entry)
    session.flush()
    return entry
