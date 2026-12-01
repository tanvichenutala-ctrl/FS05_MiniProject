import asyncio
import json
import time

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from opentelemetry import trace
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import PROMPT_VERSION, generate_triage, stream_chat
from app.database import get_async_session
from app.dependencies import get_current_user
from app.models import AITriageLog, Ticket, User
from app.observability import record_ai_usage
from app.schemas import (
    ChatRequest,
    SimilarTicketsRead,
    TriageDecision,
    TriageDecisionRead,
    TriageRequest,
    TriageResult,
)
from app.vector_store import search_similar_tickets

router = APIRouter(prefix="/ai", tags=["AI training"])
tracer = trace.get_tracer("seanergy.ticket.ai")


@router.post("/triage", response_model=TriageResult)
async def ai_triage(
    payload: TriageRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Suggest ticket fields; defaults to local mock mode until configured with a provider key."""
    with tracer.start_as_current_span("ai.triage") as span:
        outcome = await asyncio.to_thread(generate_triage, payload.title, payload.description)
        record_ai_usage(outcome.provider, outcome.model, outcome.input_tokens, outcome.output_tokens)
        span.set_attribute("ai.provider", outcome.provider)
        span.set_attribute("ai.mode", outcome.mode)
        if outcome.model:
            span.set_attribute("ai.model", outcome.model)
        if outcome.input_tokens is not None:
            span.set_attribute("ai.input_tokens", outcome.input_tokens)
        if outcome.output_tokens is not None:
            span.set_attribute("ai.output_tokens", outcome.output_tokens)
        span.set_attribute("ai.latency_ms", outcome.latency_ms)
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
    await session.commit()
    await session.refresh(log_entry)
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


@router.post("/triage/{suggestion_id}/decision", response_model=TriageDecisionRead)
async def record_triage_decision(
    suggestion_id: int,
    payload: TriageDecision,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    entry = await session.get(AITriageLog, suggestion_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Triage suggestion not found.")
    if entry.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot record a decision for this suggestion.")
    ticket = await session.get(Ticket, payload.ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if current_user.role != "agent" and ticket.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this ticket.")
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
    await session.commit()
    return TriageDecisionRead(suggestion_id=entry.id, decision=entry.decision)


@router.post("/chat/stream")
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


@router.post("/similar-tickets/{ticket_id}", response_model=SimilarTicketsRead)
async def similar_resolved_tickets(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Return up to three synthetic resolved knowledge examples relevant to an authorized ticket."""
    ticket = await session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if current_user.role != "agent" and ticket.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this ticket.")

    started = time.perf_counter()
    query = f"{ticket.title}\n{ticket.description}"
    try:
        result = await asyncio.to_thread(search_similar_tickets, query, 3)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return SimilarTicketsRead(
        ticket_id=ticket_id,
        embedding_provider=result["provider"],
        latency_ms=max(0, round((time.perf_counter() - started) * 1000)),
        items=result["items"],
    )


