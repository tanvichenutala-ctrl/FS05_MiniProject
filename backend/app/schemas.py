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
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    owner_id: int = Field(gt=0)


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = Field(default=None, min_length=1)
    status: Literal["open", "in_progress", "closed"] | None = None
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
