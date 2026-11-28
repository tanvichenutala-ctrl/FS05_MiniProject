"""Add password hashes and roles to users for FS04 authentication."""

from alembic import op
import sqlalchemy as sa


revision = "0003_authentication"
down_revision = "0002_ticket_api"
branch_labels = None
depends_on = None


def upgrade():
    # Existing FS02 users have no credentials. Leave their hash NULL so they
    # cannot authenticate until explicitly provisioned with a password.
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=20), server_default="employee", nullable=False),
    )


def downgrade():
    op.drop_column("users", "role")
    op.drop_column("users", "password_hash")
