"""Record observation completion dates and backfill completed beta rounds

Revision ID: 20261130_01
Revises: 20261016_01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261130_01"
down_revision: str | Sequence[str] | None = "20261016_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade(engine_name: str) -> None:
    globals()[f"upgrade_{engine_name}"]()


def upgrade_mondey() -> None:
    op.add_column(
        "milestoneanswersession",
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    completed_at = (
        "created_at + INTERVAL '336 hours'"
        if op.get_context().dialect.name == "postgresql"
        else "datetime(created_at, '+14 days')"
    )
    op.execute(
        f"UPDATE milestoneanswersession SET completed_at = {completed_at} "
        "WHERE completed AND completed_at IS NULL"
    )


def upgrade_users() -> None:
    pass
