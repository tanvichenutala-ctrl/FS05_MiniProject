# Feature Spec: Priority-Based SLA Tracking

**Status:** Approved for this training implementation  
**Owner:** Learner  
**Scope:** FS05 Day 13 Mini-Project 1

## Problem

Ticket owners and agents need a clear deadline for each ticket, a reliable indication when active work is overdue, and queue-level counts to help prioritize work.

## Goals

1. Assign each ticket an SLA deadline based on priority.
2. Show the deadline and overdue state in the API and React UI.
3. Show accurate status and overdue counts for the authenticated user's visible tickets.
4. Test SLA boundaries, weekend handling, API authorization, and the end-to-end workflow.

## Explicit SLA policy

| Priority | SLA |
|---|---:|
| Urgent | 4 elapsed hours |
| High | 1 business day |
| Normal | 3 business days |
| Low | 5 business days |

- All instants are stored and returned in UTC.
- For High, Normal, and Low, one business day means advancing one calendar day while preserving the UTC time of day; Saturday and Sunday do not count. No public-holiday calendar is included.
- Urgent is four elapsed hours, including if that interval crosses a weekend.
- A new ticket's SLA starts at creation time.
- When an agent changes priority, the SLA restarts at the priority-change time using the new priority. Employee role rules remain enforced by the existing API.
- Changing status does not change the deadline.
- A ticket is overdue when `sla_due_at <= now_utc` and its status is `open` or `in_progress`. Closed tickets are never counted as overdue. Reopening a ticket makes it overdue again if its deadline has passed.

## User-visible behavior

- Ticket creation and detail responses include `sla_due_at` and `is_overdue`.
- Ticket cards and detail show the UTC deadline in a readable local display, with visible text and styling for overdue tickets.
- The dashboard shows counts for Open, In progress, Closed, and Overdue.
- `GET /tickets/summary` returns counts for all tickets visible to the current user, independent of current list filters.
- Employees receive counts only for their own tickets. Agents receive counts for all tickets.
- Existing filters, ticket creation, detail, comments, status updates, and API error states continue to work.
- The frontend provides a login form for the existing token endpoint and holds the token in memory for the current page session. Reloading requires signing in again.

## API shape

`GET /tickets/summary`:

```json
{
  "open": 3,
  "in_progress": 2,
  "closed": 4,
  "overdue": 1
}
```

Ticket JSON adds:

```json
{
  "sla_due_at": "2026-11-30T10:00:00Z",
  "is_overdue": false
}
```

The fields are additive. The existing ticket routes and status/priority values remain unchanged.

## Acceptance criteria

- [ ] SLA utility returns the correct deadline for every priority.
- [ ] Weekends are skipped for business-day priorities, including Friday-to-Monday and month/year boundaries.
- [ ] Urgent uses elapsed hours and is timezone-aware in UTC.
- [ ] New tickets receive a persisted SLA deadline; agent priority changes restart the deadline.
- [ ] `is_overdue` is true only for expired open/in-progress tickets; closed tickets are excluded.
- [ ] Summary counts are accurate and scoped by employee/agent authorization.
- [ ] Ticket list/detail continue to work with authentication and expose SLA fields.
- [ ] React login, summary cards, due-date text, overdue indicator, filters, create, detail, comment, and status update work against the API.
- [ ] Backend unit/API tests, frontend tests, and one Playwright full-stack flow pass.
- [ ] AI-generated changes are reviewed; AI usage and verification are recorded.
- [ ] A PR description and 3-minute demo path are prepared.

## Out of scope

- Holiday calendars, custom business hours, SLA pause/resume, escalation workflows, notifications, token refresh/revocation, and production identity management.
- Securing the separate FS02 `/tasks` exercise routes.
