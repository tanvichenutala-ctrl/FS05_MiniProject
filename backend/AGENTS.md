# Backend guidance

- Use FastAPI dependencies for authentication and SQLAlchemy ORM expressions for database access.
- Enforce employee ownership and agent access server-side on every ticket, comment, summary, and SLA route.
- Never accept a user role from public registration; never return password hashes or signing secrets.
- Keep timestamps in UTC. SQLite may return naive datetimes; normalize them explicitly before comparisons or serialization.
- Add Alembic migrations for schema changes and test both a fresh database and an existing FS02 database copy.
- Put SLA date calculations in a small pure function so weekday and boundary behavior can be unit tested.
- Keep error responses generic and preserve the existing Problem Details format.
- Run `python -m pytest -q` from this folder after backend changes.
