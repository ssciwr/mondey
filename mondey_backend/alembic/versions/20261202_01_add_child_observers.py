"""Share observations and link independently observed children

Revision ID: 20261202_01
Revises: 20261130_02
"""

import sqlalchemy as sa

from alembic import op

revision = "20261202_01"
down_revision = "20261130_02"
branch_labels = None
depends_on = None


def upgrade(engine_name: str) -> None:
    if engine_name == "mondey":
        upgrade_mondey()


def upgrade_mondey() -> None:
    op.create_table(
        "child_observers",
        sa.Column(
            "child_id",
            sa.Integer,
            sa.ForeignKey("child.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("user_id", sa.Integer, primary_key=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_child_observers_user_id", "child_observers", ["user_id"])
    op.create_table(
        "child_observer_invitations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "child_id",
            sa.Integer,
            sa.ForeignKey("child.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sender_user_id", sa.Integer, nullable=False),
        sa.Column("recipient_email", sa.String, nullable=False),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_child_observer_invitations_child_id",
        "child_observer_invitations",
        ["child_id"],
    )
    op.create_index(
        "ix_child_observer_invitations_recipient_email",
        "child_observer_invitations",
        ["recipient_email"],
    )
    pending = sa.text("status = 'pending'")
    op.create_index(
        "uq_child_observer_invitations_pending",
        "child_observer_invitations",
        ["child_id", "recipient_email"],
        unique=True,
        postgresql_where=pending,
        sqlite_where=pending,
    )
    op.create_table(
        "independent_child_links",
        sa.Column(
            "child_id_a",
            sa.Integer,
            sa.ForeignKey("child.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "child_id_b",
            sa.Integer,
            sa.ForeignKey("child.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.CheckConstraint(
            "child_id_a < child_id_b", name="ck_independent_child_links_order"
        ),
    )
    op.create_index(
        "ix_independent_child_links_child_id_b",
        "independent_child_links",
        ["child_id_b"],
    )
    op.create_table(
        "child_deletion_requests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "child_id",
            sa.Integer,
            sa.ForeignKey("child.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "child_deletion_approvals",
        sa.Column(
            "request_id",
            sa.Integer,
            sa.ForeignKey("child_deletion_requests.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("user_id", sa.Integer, primary_key=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False),
    )

    with op.batch_alter_table("milestoneanswersession") as batch:
        batch.alter_column("user_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("milestoneanswer", sa.Column("user_id", sa.Integer, nullable=True))
    op.execute("""
        UPDATE milestoneanswer
        SET user_id = (
            SELECT s.user_id FROM milestoneanswersession AS s
            WHERE s.id = milestoneanswer.answer_session_id
        )
        WHERE answer >= 0
        """)
    # Keep duplicate historical rows and their ratings for carry-forward.
    op.execute("""
        UPDATE milestoneanswersession
        SET expired = TRUE
        WHERE id IN (
            SELECT id FROM (
                SELECT id, ROW_NUMBER() OVER (
                    PARTITION BY child_id ORDER BY created_at DESC, id DESC
                ) AS position
                FROM milestoneanswersession
                WHERE NOT completed AND NOT expired
            ) AS open_rounds WHERE position > 1
        )
        """)
    open_round = sa.text("NOT completed AND NOT expired")
    op.create_index(
        "uq_milestoneanswersession_open_child",
        "milestoneanswersession",
        ["child_id"],
        unique=True,
        postgresql_where=open_round,
        sqlite_where=open_round,
    )
