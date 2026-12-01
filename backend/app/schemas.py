from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str | None = None
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None
    due_date: date | None = None

    @model_validator(mode="after")
    def title_cannot_be_null(self):
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("title cannot be null")
        return self


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str | None
    due_date: date | None
    created_at: datetime


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128, repr=False)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    # Legacy FS02 seed data includes a reserved .test domain; validate only on input.
    email: str
    role: Literal["employee", "agent"]


class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(min_length=1)
    status: Literal["open", "in_progress", "closed"] = "open"
    category: Literal["access", "account", "hardware", "network", "software", "other"] = "other"
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    owner_id: int = Field(gt=0)


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = Field(default=None, min_length=1)
    status: Literal["open", "in_progress", "closed"] | None = None
    category: Literal["access", "account", "hardware", "network", "software", "other"] | None = None
    priority: Literal["low", "normal", "high", "urgent"] | None = None

    @model_validator(mode="after")
    def supplied_values_cannot_be_null(self):
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class CommentCreate(BaseModel):
    body: str = Field(min_length=1)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    body: str
    created_at: datetime


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    status: str
    category: str
    priority: str
    owner_id: int
    created_at: datetime
    sla_due_at: datetime
    is_overdue: bool


class TicketSummary(BaseModel):
    open: int
    in_progress: int
    closed: int
    overdue: int


class Page(BaseModel):
    items: list[TicketRead]
    total: int
    limit: int
    offset: int


TicketCategory = Literal["access", "account", "hardware", "network", "software", "other"]


class TriageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(min_length=1, max_length=4000)


class TriageSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: TicketCategory
    priority: Literal["low", "normal", "high", "urgent"]
    suggested_reply: str = Field(min_length=1, max_length=800)


class TriageResult(BaseModel):
    suggestion_id: int
    suggestion: TriageSuggestion
    provider: str
    mode: Literal["live", "mock", "fallback"]
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int
    fallback_used: bool
    fallback_reason: str | None
    structured_output_valid: bool | None
    prompt_version: str


class TriageDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket_id: int = Field(gt=0)
    category: TicketCategory
    priority: Literal["low", "normal", "high", "urgent"]
    suggested_reply: str = Field(max_length=800)


class TriageDecisionRead(BaseModel):
    suggestion_id: int
    decision: Literal["accepted", "overridden"]
    logged: bool = True


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=4000)


class SimilarTicketSuggestion(BaseModel):
    id: str
    title: str
    resolution: str
    score: float = Field(ge=0, le=1)


class SimilarTicketsRead(BaseModel):
    ticket_id: int
    embedding_provider: Literal["mock", "gemini"]
    latency_ms: int = Field(ge=0)
    items: list[SimilarTicketSuggestion] = Field(max_length=3)

class AgentTurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=1000)


class AgentToolCallRead(BaseModel):
    id: int
    tool_name: str
    arguments: dict[str, Any]
    result_summary: str
    outcome: str
    approval_required: bool
    created_at: datetime


class AgentTicketSummary(BaseModel):
    id: int
    title: str
    status: str
    category: str
    priority: str
    owner_id: int


class AgentCommentPreview(BaseModel):
    id: int
    body: str
    created_at: datetime


class AgentTicketDetail(AgentTicketSummary):
    description: str
    comments: list[AgentCommentPreview]


class AgentPendingActionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket_id: int = Field(gt=0)
    body: str = Field(min_length=1, max_length=800)

    @field_validator("body")
    @classmethod
    def comment_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Comment must contain non-whitespace text.")
        return value


class AgentPendingActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    body: str
    status: Literal["pending", "approved", "rejected"]
    created_at: datetime
    decided_at: datetime | None


class AgentActionDecisionRead(BaseModel):
    action_id: int
    status: Literal["approved", "rejected"]
    comment_id: int | None = None


class AgentTurnRead(BaseModel):
    answer: str
    mode: Literal["mock"]
    steps: int
    max_steps: int
    tool_calls: list[AgentToolCallRead]



