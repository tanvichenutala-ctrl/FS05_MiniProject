from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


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
