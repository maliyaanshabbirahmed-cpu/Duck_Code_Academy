"""Add administrator lockout fields.

Revision ID: 0002_admin_login_protection
Revises: 0001_initial_schema
"""

import sqlalchemy as sa

from alembic import op

revision = "0002_admin_login_protection"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_users",
        sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "admin_users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_check_constraint(
        "ck_admin_failed_login_nonnegative", "admin_users", "failed_login_attempts >= 0"
    )


def downgrade() -> None:
    op.drop_constraint("ck_admin_failed_login_nonnegative", "admin_users", type_="check")
    op.drop_column("admin_users", "locked_until")
    op.drop_column("admin_users", "failed_login_attempts")
