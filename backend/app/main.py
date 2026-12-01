import json
import logging
import os
import time
from datetime import UTC, datetime

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from jwt.exceptions import InvalidTokenError
from sqlalchemy import text

from app.observability import api_request_errors, api_request_latency, api_requests_total, configure_tracing, metrics_response
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app import config as _config  # Load backend/.env before reading security/provider settings.
from app.agent import run_mock_ticket_agent
from app.agent_tools import get_ticket as agent_get_ticket, record_tool_call, search_tickets as agent_search_tickets
from app.database import SessionLocal, get_session
from app.dependencies import get_current_user
from app.routers import ai as ai_router, auth as auth_router, tasks as tasks_router
from app.models import AITriageLog, AgentPendingAction, AgentToolCallLog, Comment, Task, Ticket, User
from app.schemas import AgentActionDecisionRead, AgentPendingActionCreate, AgentPendingActionRead, AgentTicketDetail, AgentTicketSummary, AgentToolCallRead, AgentTurnRead, AgentTurnRequest, ChatRequest, CommentCreate, CommentRead, Page, TaskCreate, TaskRead, TaskUpdate, TicketCreate, TicketRead, TicketSummary, TicketUpdate, TriageDecision, TriageDecisionRead, TriageRequest, TriageResult, UserCreate, UserRead
from app.security import create_access_token, hash_password, verify_password, decode_access_token
from app.sla import calculate_sla_due_at

configure_tracing()
app = FastAPI(title="Seanergy Ticket API", version="1.1.0", description="Training API for ticket workflows, SLA tracking, and optional AI-assisted triage.")
REQUEST_LOGGER = logging.getLogger("seanergy.http")
REQUEST_LOGGER.setLevel(logging.INFO)
REQUEST_LOGGER.addHandler(logging.StreamHandler())
REQUEST_LOGGER.propagate = False
FastAPIInstrumentor.instrument_app(app, excluded_urls="health,metrics")
app.include_router(tasks_router.router)
app.include_router(auth_router.router)
app.include_router(ai_router.router)

cors_origins = {"http://localhost:5173", "http://127.0.0.1:5173", "http://127.0.0.1:59187"}
cors_origins.update(origin.strip() for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if origin.strip())

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

def problem(status_code: int, title: str, detail: str, instance: str | None = None):
    body = {"type": "about:blank", "title": title, "status": status_code, "detail": detail}
    if instance:
        body["instance"] = instance
    return JSONResponse(status_code=status_code, media_type="application/problem+json", content=body)


@app.exception_handler(HTTPException)
async def http_problem_handler(request: Request, exc: HTTPException):
    title = "Not Found" if exc.status_code == 404 else "Request Failed"
    detail = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
    body = {"type": "about:blank", "title": title, "status": exc.status_code, "detail": detail, "instance": request.url.path}
    return JSONResponse(status_code=exc.status_code, media_type="application/problem+json", content=body, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_problem_handler(request: Request, exc: RequestValidationError):
    return problem(422, "Validation Error", "Request validation failed. Check the submitted fields.", request.url.path)


@app.exception_handler(IntegrityError)
async def integrity_problem_handler(request: Request, exc: IntegrityError):
    return problem(409, "Conflict", "The request conflicts with existing data.", request.url.path)


def authorized_ticket(ticket_id: int, user: User, session: Session) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if user.role != "agent" and ticket.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this ticket.")
    return ticket


@app.get("/health", tags=["health"])
def health(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable", "database": "unavailable"})
    return {"status": "ok", "database": "ok"}


@app.middleware("http")
async def collect_request_metrics(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    started = time.perf_counter()
    method = request.method
    route_label = request.url.path
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", route_label)
        elapsed = time.perf_counter() - started
        api_requests_total.labels(method=method, route=route, status=str(status_code)).inc()
        api_request_latency.labels(method=method, route=route).observe(elapsed)
        if status_code >= 400:
            api_request_errors.labels(method=method, route=route, status=str(status_code)).inc()
        REQUEST_LOGGER.info(json.dumps({
            "event": "http_request",
            "method": method,
            "route": route,
            "status": status_code,
            "duration_ms": round(elapsed * 1000, 2),
        }, separators=(",", ":")))


@app.get("/metrics", include_in_schema=False)
def metrics():
    return metrics_response()


def _agent_log_response(entry: AgentToolCallLog) -> AgentToolCallRead:
    try:
        arguments = json.loads(entry.arguments_json)
    except (TypeError, json.JSONDecodeError):
        arguments = {}
    return AgentToolCallRead(
        id=entry.id,
        tool_name=entry.tool_name,
        arguments=arguments,
        result_summary=entry.result_summary,
        outcome=entry.outcome,
        approval_required=entry.approval_required,
        created_at=entry.created_at,
    )


@app.post("/agent/ask", response_model=AgentTurnRead, tags=["FS07 agent"])
def ask_ticket_agent(
    payload: AgentTurnRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Run the bounded, deterministic mock agent; no provider key or external call is used."""
    result = run_mock_ticket_agent(payload.message, current_user, session)
    session.commit()
    for entry in result["tool_calls"]:
        session.refresh(entry)
    result["tool_calls"] = [_agent_log_response(entry) for entry in result["tool_calls"]]
    return result


@app.get("/agent/tools/search_tickets", response_model=list[AgentTicketSummary], tags=["FS07 agent"])
def agent_search_tool(
    query: str = Query(min_length=1, max_length=100),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    results = agent_search_tickets(query, current_user, session)
    record_tool_call(session, current_user.id, "search_tickets", {"query": query[:100]}, f"Found {len(results)} visible ticket(s).")
    session.commit()
    return results


@app.get("/agent/tools/tickets/{ticket_id}", response_model=AgentTicketDetail, tags=["FS07 agent"])
def agent_ticket_detail_tool(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    detail = agent_get_ticket(ticket_id, current_user, session)
    record_tool_call(session, current_user.id, "get_ticket", {"ticket_id": ticket_id}, "Ticket detail retrieved.")
    session.commit()
    return detail


@app.get("/agent/tool-logs", response_model=list[AgentToolCallRead], tags=["FS07 agent"])
def list_agent_tool_logs(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    entries = session.scalars(
        select(AgentToolCallLog).where(AgentToolCallLog.user_id == current_user.id)
        .order_by(AgentToolCallLog.id.desc()).limit(100)
    ).all()
    return [_agent_log_response(entry) for entry in reversed(entries)]


@app.post("/agent/actions", response_model=AgentPendingActionRead, status_code=status.HTTP_201_CREATED, tags=["FS07 agent"])
def propose_agent_comment(
    payload: AgentPendingActionCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    authorized_ticket(payload.ticket_id, current_user, session)
    action = AgentPendingAction(user_id=current_user.id, ticket_id=payload.ticket_id, body=payload.body, status="pending")
    session.add(action)
    session.flush()
    record_tool_call(
        session,
        current_user.id,
        "add_comment",
        {"ticket_id": payload.ticket_id, "body_length": len(payload.body)},
        f"Comment proposal {action.id} is awaiting human approval; no comment was posted.",
        outcome="pending_approval",
        approval_required=True,
    )
    session.commit()
    session.refresh(action)
    return action


@app.get("/agent/actions/pending", response_model=list[AgentPendingActionRead], tags=["FS07 agent"])
def list_pending_agent_actions(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.scalars(
        select(AgentPendingAction)
        .where(AgentPendingAction.user_id == current_user.id, AgentPendingAction.status == "pending")
        .order_by(AgentPendingAction.id)
    ).all()


@app.post("/agent/actions/{action_id}/approve", response_model=AgentActionDecisionRead, tags=["FS07 agent"])
def approve_agent_action(
    action_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    action = session.get(AgentPendingAction, action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Pending action not found.")
    if action.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot approve this action.")
    if action.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This action is no longer pending.")
    authorized_ticket(action.ticket_id, current_user, session)
    comment = Comment(ticket_id=action.ticket_id, body=action.body)
    session.add(comment)
    action.status = "approved"
    action.decided_at = datetime.now(UTC)
    session.flush()
    record_tool_call(session, current_user.id, "approve_comment", {"action_id": action.id, "ticket_id": action.ticket_id}, "Human-approved comment was posted.")
    session.commit()
    return AgentActionDecisionRead(action_id=action.id, status="approved", comment_id=comment.id)


@app.post("/agent/actions/{action_id}/reject", response_model=AgentActionDecisionRead, tags=["FS07 agent"])
def reject_agent_action(
    action_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    action = session.get(AgentPendingAction, action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Pending action not found.")
    if action.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot reject this action.")
    if action.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This action is no longer pending.")
    authorized_ticket(action.ticket_id, current_user, session)
    action.status = "rejected"
    action.decided_at = datetime.now(UTC)
    record_tool_call(session, current_user.id, "reject_comment", {"action_id": action.id, "ticket_id": action.ticket_id}, "Human rejected the comment proposal.")
    session.commit()
    return AgentActionDecisionRead(action_id=action.id, status="rejected")


@app.post("/tickets", response_model=TicketRead, status_code=status.HTTP_201_CREATED, tags=["tickets"])
def create_ticket(payload: TicketCreate, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    if current_user.role != "agent" and payload.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees can create tickets only for themselves.")
    if session.get(User, payload.owner_id) is None:
        raise HTTPException(status_code=404, detail="Owner not found.")
    now = datetime.now(UTC)
    ticket = Ticket(
        **payload.model_dump(),
        created_at=now,
        sla_due_at=calculate_sla_due_at(now, payload.priority),
    )
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    return ticket


@app.get("/tickets", response_model=Page, tags=["tickets"])
def list_tickets(status_filter: str | None = Query(default=None, alias="status", pattern="^(open|in_progress|closed)$"), priority: str | None = Query(default=None, pattern="^(low|normal|high|urgent)$"), limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0), current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    statement = select(Ticket)
    count_statement = select(func.count()).select_from(Ticket)
    if current_user.role != "agent":
        statement = statement.where(Ticket.owner_id == current_user.id)
        count_statement = count_statement.where(Ticket.owner_id == current_user.id)
    if status_filter:
        statement = statement.where(Ticket.status == status_filter)
        count_statement = count_statement.where(Ticket.status == status_filter)
    if priority:
        statement = statement.where(Ticket.priority == priority)
        count_statement = count_statement.where(Ticket.priority == priority)
    total = session.scalar(count_statement) or 0
    items = session.scalars(statement.order_by(Ticket.id).limit(limit).offset(offset)).all()
    return Page(items=items, total=total, limit=limit, offset=offset)


@app.get("/tickets/summary", response_model=TicketSummary, tags=["tickets"])
def ticket_summary(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    visible = select(Ticket.id)
    if current_user.role != "agent":
        visible = visible.where(Ticket.owner_id == current_user.id)
    visible_ids = visible.subquery()
    now = datetime.now(UTC)
    visible_ticket_ids = Ticket.id.in_(select(visible_ids.c.id))
    open_count = session.scalar(select(func.count()).select_from(Ticket).where(visible_ticket_ids, Ticket.status == "open")) or 0
    in_progress_count = session.scalar(select(func.count()).select_from(Ticket).where(visible_ticket_ids, Ticket.status == "in_progress")) or 0
    closed_count = session.scalar(select(func.count()).select_from(Ticket).where(visible_ticket_ids, Ticket.status == "closed")) or 0
    overdue_count = session.scalar(
        select(func.count()).select_from(Ticket).where(
            visible_ticket_ids,
            Ticket.status.in_(["open", "in_progress"]),
            Ticket.sla_due_at <= now,
        )
    ) or 0
    return TicketSummary(open=open_count, in_progress=in_progress_count, closed=closed_count, overdue=overdue_count)


@app.get("/tickets/{ticket_id}", response_model=TicketRead, tags=["tickets"])
def get_ticket(ticket_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return authorized_ticket(ticket_id, current_user, session)


@app.put("/tickets/{ticket_id}", response_model=TicketRead, tags=["tickets"])
def replace_ticket(ticket_id: int, payload: TicketCreate, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ticket = authorized_ticket(ticket_id, current_user, session)
    if current_user.role != "agent" and payload.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees cannot change ticket ownership.")
    if session.get(User, payload.owner_id) is None:
        raise HTTPException(status_code=404, detail="Owner not found.")
    priority_changed = payload.priority != ticket.priority
    if priority_changed and current_user.role != "agent":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only agents can change ticket priority.")
    for key, value in payload.model_dump().items():
        setattr(ticket, key, value)
    if priority_changed:
        ticket.sla_due_at = calculate_sla_due_at(datetime.now(UTC), payload.priority)
    session.commit()
    session.refresh(ticket)
    return ticket


@app.patch("/tickets/{ticket_id}", response_model=TicketRead, tags=["tickets"])
def patch_ticket(ticket_id: int, payload: TicketUpdate, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ticket = authorized_ticket(ticket_id, current_user, session)
    changes = payload.model_dump(exclude_unset=True)
    priority_changed = "priority" in changes and changes["priority"] != ticket.priority
    if priority_changed and current_user.role != "agent":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only agents can change ticket priority.")
    for key, value in changes.items():
        setattr(ticket, key, value)
    if priority_changed:
        ticket.sla_due_at = calculate_sla_due_at(datetime.now(UTC), changes["priority"])
    session.commit()
    session.refresh(ticket)
    return ticket


@app.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tickets"])
def delete_ticket(ticket_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ticket = authorized_ticket(ticket_id, current_user, session)
    session.delete(ticket)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/tickets/{ticket_id}/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED, tags=["comments"])
def add_comment(ticket_id: int, payload: CommentCreate, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    authorized_ticket(ticket_id, current_user, session)
    comment = Comment(ticket_id=ticket_id, body=payload.body)
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return comment


@app.get("/tickets/{ticket_id}/comments", response_model=list[CommentRead], tags=["comments"])
def list_comments(ticket_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    authorized_ticket(ticket_id, current_user, session)
    return session.scalars(select(Comment).where(Comment.ticket_id == ticket_id).order_by(Comment.id)).all()

