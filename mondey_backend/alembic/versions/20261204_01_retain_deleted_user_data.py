"""Mark deleted children and accounts instead of removing their data

Revision ID: 20261204_01
Revises: 20261130_02
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261204_01"
down_revision: str | Sequence[str] | None = "20261130_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade(engine_name: str) -> None:
    globals()[f"upgrade_{engine_name}"]()


def _add_deleted_at_column(table_name: str) -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(table_name):
        # A new installation creates its tables during application startup.
        return
    columns = {column["name"] for column in inspector.get_columns(table_name)}
    if "deleted_at" in columns:
        return
    op.add_column(
        table_name,
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )


def upgrade_mondey() -> None:
    _add_deleted_at_column("child")


def upgrade_users() -> None:
    _add_deleted_at_column("user")
