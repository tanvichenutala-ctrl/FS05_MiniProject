"""Create tasks for the initial CRUD exercise."""
from alembic import op
import sqlalchemy as sa

revision = "0001_tasks"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("tasks", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(length=160), nullable=False), sa.Column("description", sa.Text(), nullable=True), sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_tasks_title", "tasks", ["title"])

def downgrade():
    op.drop_index("ix_tasks_title", table_name="tasks")
    op.drop_table("tasks")
