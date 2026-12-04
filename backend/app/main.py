import json
from datetime import UTC, datetime

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from jwt.exceptions import InvalidTokenError

from app import config as _config  # Load backend/.env before reading security/provider settings.
from app.ai import PROMPT_VERSION, generate_triage, stream_chat
from app.database import get_session
from app.models import AITriageLog, Comment, Task, Ticket, User
from app.schemas import ChatRequest, CommentCreate, CommentRead, Page, TaskCreate, TaskRead, TaskUpdate, TicketCreate, TicketRead, TicketSummary, TicketUpdate, TriageDecision, TriageDecisionRead, TriageRequest, TriageResult, UserCreate, UserRead
from app.security import create_access_token, hash_password, verify_password, decode_access_token
from app.sla import calculate_sla_due_at

app = FastAPI(title="Seanergy Ticket API", version="1.1.0", description="Training API for ticket workflows, SLA tracking, and optional AI-assisted triage.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://127.0.0.1:59187"],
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


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = decode_access_token(token)
    except InvalidTokenError:
        raise unauthorized
    user = session.get(User, user_id)
    if user is None or not user.password_hash:
        raise unauthorized
    return user


def authorized_ticket(ticket_id: int, user: User, session: Session) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if user.role != "agent" and ticket.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this ticket.")
    return ticket


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


@app.post("/ai/triage", response_model=TriageResult, tags=["AI training"])
def ai_triage(payload: TriageRequest, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """Suggest ticket fields; defaults to local mock mode until configured with a provider key."""
    outcome = generate_triage(payload.title, payload.description)
    log_entry = AITriageLog(
        user_id=current_user.id,
        provider=outcome.provider,
        model=outcome.model,
        mode=outcome.mode,
        prompt_version=PROMPT_VERSION,
        suggested_category=outcome.suggestion.category,
        suggested_priority=outcome.suggestion.priority,
        suggested_reply=outcome.suggestion.suggested_reply,
        input_tokens=outcome.input_tokens,
        output_tokens=outcome.output_tokens,
        latency_ms=outcome.latency_ms,
        fallback_used=outcome.fallback_used,
        fallback_reason=outcome.fallback_reason,
        structured_output_valid=outcome.structured_output_valid,
    )
    session.add(log_entry)
    session.commit()
    session.refresh(log_entry)
    return TriageResult(
        suggestion_id=log_entry.id,
        suggestion=outcome.suggestion,
        provider=outcome.provider,
        mode=outcome.mode,
        model=outcome.model,
        input_tokens=outcome.input_tokens,
        output_tokens=outcome.output_tokens,
        latency_ms=outcome.latency_ms,
        fallback_used=outcome.fallback_used,
        fallback_reason=outcome.fallback_reason,
        structured_output_valid=outcome.structured_output_valid,
        prompt_version=PROMPT_VERSION,
    )


@app.post("/ai/triage/{suggestion_id}/decision", response_model=TriageDecisionRead, tags=["AI training"])
def record_triage_decision(
    suggestion_id: int,
    payload: TriageDecision,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    entry = session.get(AITriageLog, suggestion_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Triage suggestion not found.")
    if entry.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot record a decision for this suggestion.")
    # Only attach a decision to a ticket the caller is already authorized to use.
    authorized_ticket(payload.ticket_id, current_user, session)
    if entry.decision is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A decision was already recorded for this suggestion.")
    is_accepted = (
        payload.category == entry.suggested_category
        and payload.priority == entry.suggested_priority
        and payload.suggested_reply == entry.suggested_reply
    )
    entry.ticket_id = payload.ticket_id
    entry.decision = "accepted" if is_accepted else "overridden"
    entry.final_category = payload.category
    entry.final_priority = payload.priority
    entry.reply_edited = payload.suggested_reply != entry.suggested_reply
    session.commit()
    return TriageDecisionRead(suggestion_id=entry.id, decision=entry.decision)


@app.post("/ai/chat/stream", tags=["AI training"])
async def ai_chat_stream(payload: ChatRequest, current_user: User = Depends(get_current_user)):
    """Stream a short service-desk response as server-sent events."""
    async def event_stream():
        async for text in stream_chat(payload.message):
            yield f"data: {json.dumps({'delta': text}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/auth/token", tags=["authentication"])
def login(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(func.lower(User.email) == form.username.lower()))
    if user is None or not user.password_hash or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@app.get("/auth/me", response_model=UserRead, tags=["authentication"])
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user


@app.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED, tags=["users"])
def create_user(payload: UserCreate, session: Session = Depends(get_session)):
    # Public registration always creates an employee; it cannot self-assign agent privileges.
    user = User(name=payload.name, email=str(payload.email).lower(), password_hash=hash_password(payload.password), role="employee")
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    session.refresh(user)
    return user


@app.get("/users/{user_id}", response_model=UserRead, tags=["users"])
def get_user(user_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    if current_user.role != "agent" and current_user.id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this user.")
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    return user


@app.post("/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: TaskCreate, session: Session = Depends(get_session)):
    task = Task(**payload.model_dump())
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@app.get("/tasks", response_model=list[TaskRead], tags=["tasks"])
def list_tasks(limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0), session: Session = Depends(get_session)):
    return session.scalars(select(Task).order_by(Task.id).limit(limit).offset(offset)).all()


@app.get("/tasks/{task_id}", response_model=TaskRead, tags=["tasks"])
def get_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task


@app.put("/tasks/{task_id}", response_model=TaskRead, tags=["tasks"])
def replace_task(task_id: int, payload: TaskCreate, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    for key, value in payload.model_dump().items():
        setattr(task, key, value)
    session.commit()
    session.refresh(task)
    return task


@app.patch("/tasks/{task_id}", response_model=TaskRead, tags=["tasks"])
def patch_task(task_id: int, payload: TaskUpdate, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, key, value)
    session.commit()
    session.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
def delete_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    session.delete(task)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
