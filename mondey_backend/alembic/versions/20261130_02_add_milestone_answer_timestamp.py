"""Record milestone answer timestamps and estimate dates for older scores

Revision ID: 20261130_02
Revises: 20261130_01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261130_02"
down_revision: str | Sequence[str] | None = "20261130_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade(engine_name: str) -> None:
    globals()[f"upgrade_{engine_name}"]()


def upgrade_mondey() -> None:
    op.add_column(
        "milestoneanswer",
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(
        """
        UPDATE milestoneanswer AS answer
        SET answered_at = CASE
            WHEN answer_session.completed_at <= CURRENT_TIMESTAMP
                THEN answer_session.completed_at
            ELSE answer_session.created_at
        END
        FROM milestoneanswersession AS answer_session
        WHERE answer.answer_session_id = answer_session.id
          AND answer.answer >= 0
          AND answer.answered_at IS NULL
        """
    )
    op.create_index(
        "ix_milestoneanswersession_child_user",
        "milestoneanswersession",
        ["child_id", "user_id"],
    )


def upgrade_users() -> None:
    pass
