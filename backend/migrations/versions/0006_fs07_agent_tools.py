"""Add FS07 pending agent actions and tool-call audit logs."""

from alembic import op
import sqlalchemy as sa


revision = "0006_fs07_agent_tools"
down_revision = "0005_fs06_ai_triage"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "agent_pending_actions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_agent_pending_actions_user_id", "agent_pending_actions", ["user_id"])
    op.create_index("ix_agent_pending_actions_ticket_id", "agent_pending_actions", ["ticket_id"])
    op.create_index("ix_agent_pending_actions_status", "agent_pending_actions", ["status"])
    op.create_table(
        "agent_tool_call_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tool_name", sa.String(length=40), nullable=False),
        sa.Column("arguments_json", sa.Text(), nullable=False),
        sa.Column("result_summary", sa.String(length=240), nullable=False),
        sa.Column("outcome", sa.String(length=30), nullable=False, server_default="success"),
        sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_agent_tool_call_logs_user_id", "agent_tool_call_logs", ["user_id"])
    op.create_index("ix_agent_tool_call_logs_tool_name", "agent_tool_call_logs", ["tool_name"])


def downgrade():
    op.drop_index("ix_agent_tool_call_logs_tool_name", table_name="agent_tool_call_logs")
    op.drop_index("ix_agent_tool_call_logs_user_id", table_name="agent_tool_call_logs")
    op.drop_table("agent_tool_call_logs")
    op.drop_index("ix_agent_pending_actions_status", table_name="agent_pending_actions")
    op.drop_index("ix_agent_pending_actions_ticket_id", table_name="agent_pending_actions")
    op.drop_index("ix_agent_pending_actions_user_id", table_name="agent_pending_actions")
    op.drop_table("agent_pending_actions")
