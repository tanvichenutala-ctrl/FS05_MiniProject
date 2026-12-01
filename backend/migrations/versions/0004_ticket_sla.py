"""Add and backfill UTC SLA deadlines for tickets."""

from datetime import UTC, datetime, timedelta

from alembic import op
import sqlalchemy as sa


revision = "0004_ticket_sla"
down_revision = "0003_authentication"
branch_labels = None
depends_on = None


def _as_utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _deadline(started_at, priority):
    start = _as_utc(started_at)
    if priority == "urgent":
        return start + timedelta(hours=4)
    remaining = {"high": 1, "normal": 3, "low": 5}.get(priority, 3)
    due_at = start
    while remaining:
        due_at += timedelta(days=1)
        if due_at.weekday() < 5:
            remaining -= 1
    return due_at


def upgrade():
    op.add_column("tickets", sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=True))
    bind = op.get_bind()
    tickets = bind.execute(sa.text("SELECT id, priority, created_at FROM tickets")).all()
    for ticket_id, priority, created_at in tickets:
        start = created_at or datetime.now(UTC)
        due_at = _deadline(start, priority)
        # SQLite stores UTC values without an offset; the ORM reattaches UTC on read.
        bind.execute(
            sa.text("UPDATE tickets SET sla_due_at = :due_at WHERE id = :ticket_id"),
            {"due_at": due_at.replace(tzinfo=None), "ticket_id": ticket_id},
        )
    op.create_index("ix_tickets_sla_due_at", "tickets", ["sla_due_at"])


def downgrade():
    op.drop_index("ix_tickets_sla_due_at", table_name="tickets")
    op.drop_column("tickets", "sla_due_at")
