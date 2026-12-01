from datetime import UTC, datetime, timedelta

import pytest

from app.sla import calculate_sla_due_at, ticket_is_overdue


@pytest.mark.parametrize(
    ("priority", "expected"),
    [
        ("urgent", datetime(2026, 11, 27, 14, 0, tzinfo=UTC)),
        ("high", datetime(2026, 11, 30, 10, 0, tzinfo=UTC)),
        ("normal", datetime(2026, 12, 2, 10, 0, tzinfo=UTC)),
        ("low", datetime(2026, 12, 4, 10, 0, tzinfo=UTC)),
    ],
)
def test_sla_deadline_by_priority_and_weekend_handling(priority, expected):
    friday = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
    assert calculate_sla_due_at(friday, priority) == expected


def test_sla_preserves_utc_time_across_month_boundary():
    friday = datetime(2026, 1, 30, 16, 45, tzinfo=UTC)
    assert calculate_sla_due_at(friday, "high") == datetime(2026, 2, 2, 16, 45, tzinfo=UTC)


def test_urgent_deadline_is_elapsed_time_even_across_weekend():
    friday_night = datetime(2026, 11, 27, 22, 0, tzinfo=UTC)
    assert calculate_sla_due_at(friday_night, "urgent") == datetime(2026, 11, 28, 2, 0, tzinfo=UTC)


def test_overdue_excludes_closed_tickets_and_uses_inclusive_deadline():
    due = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
    assert ticket_is_overdue("open", due, due)
    assert ticket_is_overdue("in_progress", due, due + timedelta(seconds=1))
    assert not ticket_is_overdue("open", due, due - timedelta(seconds=1))
    assert not ticket_is_overdue("closed", due, due + timedelta(days=1))


def test_unknown_priority_is_rejected():
    with pytest.raises(ValueError, match="Unsupported ticket priority"):
        calculate_sla_due_at(datetime.now(UTC), "p0")
