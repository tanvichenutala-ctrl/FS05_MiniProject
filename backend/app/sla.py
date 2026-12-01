"""Pure UTC SLA calculations used by ticket creation and updates."""

from datetime import UTC, datetime, timedelta

from sqlalchemy.types import DateTime, TypeDecorator


SLA_BUSINESS_DAYS = {"high": 1, "normal": 3, "low": 5}


def as_utc(value: datetime) -> datetime:
    """Interpret legacy naive database timestamps as UTC and normalize aware values."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def calculate_sla_due_at(started_at: datetime, priority: str) -> datetime:
    """Return a UTC SLA deadline; business-day priorities skip Saturday/Sunday."""
    start = as_utc(started_at)
    if priority == "urgent":
        return start + timedelta(hours=4)

    remaining_business_days = SLA_BUSINESS_DAYS.get(priority)
    if remaining_business_days is None:
        raise ValueError(f"Unsupported ticket priority: {priority}")

    due_at = start
    while remaining_business_days:
        due_at += timedelta(days=1)
        if due_at.weekday() < 5:
            remaining_business_days -= 1
    return due_at


def ticket_is_overdue(status: str, sla_due_at: datetime, now: datetime | None = None) -> bool:
    if status not in {"open", "in_progress"}:
        return False
    return as_utc(sla_due_at) <= as_utc(now or datetime.now(UTC))


class UTCDateTime(TypeDecorator):
    """Store UTC instants and restore UTC tzinfo when SQLite returns naive values."""

    impl = DateTime
    cache_ok = True

    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(DateTime(timezone=True))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        normalized = as_utc(value)
        return normalized.replace(tzinfo=None) if dialect.name == "sqlite" else normalized

    def process_result_value(self, value, dialect):
        return None if value is None else as_utc(value)
