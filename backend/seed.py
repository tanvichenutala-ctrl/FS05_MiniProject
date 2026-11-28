"""Insert synthetic FS04 demo accounts and tickets using hashed passwords."""

import os

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Ticket, User
from app.security import hash_password


EMPLOYEE_EMAIL = "trainee@example.test"
AGENT_EMAIL = "agent@example.test"


def main():
    employee_password = os.getenv("TRAINING_EMPLOYEE_PASSWORD", "")
    agent_password = os.getenv("TRAINING_AGENT_PASSWORD", "")
    if len(employee_password) < 12 or len(agent_password) < 12:
        raise SystemExit(
            "Set TRAINING_EMPLOYEE_PASSWORD and TRAINING_AGENT_PASSWORD to temporary synthetic passwords (12+ characters) before seeding."
        )

    with SessionLocal() as session:
        employee = session.scalar(select(User).where(User.email == EMPLOYEE_EMAIL))
        if employee is None:
            employee = User(name="Training Learner", email=EMPLOYEE_EMAIL)
            session.add(employee)
            session.flush()
        employee.role = "employee"
        employee.password_hash = hash_password(employee_password)

        agent = session.scalar(select(User).where(User.email == AGENT_EMAIL))
        if agent is None:
            agent = User(name="Training Agent", email=AGENT_EMAIL)
            session.add(agent)
            session.flush()
        agent.role = "agent"
        agent.password_hash = hash_password(agent_password)

        existing = session.scalar(select(Ticket.id).where(Ticket.title == "Laptop repair request"))
        if existing is None:
            session.add_all([
                Ticket(title="Laptop repair request", description="Synthetic example ticket.", status="open", priority="high", owner_id=employee.id),
                Ticket(title="VPN access request", description="Synthetic example ticket.", status="in_progress", priority="normal", owner_id=employee.id),
                Ticket(title="Keyboard replacement", description="Synthetic example ticket.", status="closed", priority="low", owner_id=employee.id),
            ])
        session.commit()
    print(f"Seed complete. Synthetic accounts: {EMPLOYEE_EMAIL} (employee), {AGENT_EMAIL} (agent).")


if __name__ == "__main__":
    main()
