"""Add ticket category and FS06 triage audit records."""

from alembic import op
import sqlalchemy as sa


revision = "0005_fs06_ai_triage"
down_revision = "0004_ticket_sla"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("tickets", sa.Column("category", sa.String(length=40), nullable=False, server_default="other"))
    op.create_index("ix_tickets_category", "tickets", ["category"])
    op.create_table(
        "ai_triage_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=True),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("prompt_version", sa.String(length=40), nullable=False),
        sa.Column("suggested_category", sa.String(length=40), nullable=False),
        sa.Column("suggested_priority", sa.String(length=20), nullable=False),
        sa.Column("suggested_reply", sa.Text(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("fallback_used", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fallback_reason", sa.String(length=80), nullable=True),
        sa.Column("structured_output_valid", sa.Boolean(), nullable=True),
        sa.Column("decision", sa.String(length=20), nullable=True),
        sa.Column("final_category", sa.String(length=40), nullable=True),
        sa.Column("final_priority", sa.String(length=20), nullable=True),
        sa.Column("reply_edited", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ai_triage_logs_user_id", "ai_triage_logs", ["user_id"])
    op.create_index("ix_ai_triage_logs_ticket_id", "ai_triage_logs", ["ticket_id"])


def downgrade():
    op.drop_index("ix_ai_triage_logs_ticket_id", table_name="ai_triage_logs")
    op.drop_index("ix_ai_triage_logs_user_id", table_name="ai_triage_logs")
    op.drop_table("ai_triage_logs")
    op.drop_index("ix_tickets_category", table_name="tickets")
    op.drop_column("tickets", "category")
