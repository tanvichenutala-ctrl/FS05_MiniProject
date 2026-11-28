"""Add task due date and persistent ticket tables."""
from alembic import op
import sqlalchemy as sa

revision = "0002_ticket_api"
down_revision = "0001_tasks"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("tasks", sa.Column("due_date", sa.Date(), nullable=True))
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(length=120), nullable=False), sa.Column("email", sa.String(length=254), nullable=False, unique=True))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("tickets", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(length=180), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("status", sa.String(length=20), nullable=False, server_default="open"), sa.Column("priority", sa.String(length=20), nullable=False, server_default="normal"), sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False), sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False))
    for name in ["title", "status", "priority", "owner_id"]:
        op.create_index(f"ix_tickets_{name}", "tickets", [name])
    op.create_table("comments", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False), sa.Column("body", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_comments_ticket_id", "comments", ["ticket_id"])

def downgrade():
    op.drop_index("ix_comments_ticket_id", table_name="comments")
    op.drop_table("comments")
    for name in ["owner_id", "priority", "status", "title"]:
        op.drop_index(f"ix_tickets_{name}", table_name="tickets")
    op.drop_table("tickets")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
    op.drop_column("tasks", "due_date")
