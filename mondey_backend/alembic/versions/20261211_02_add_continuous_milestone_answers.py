"""Allow milestone answers outside an observation round, for continuous observation

Revision ID: 20261211_02
Revises: 20261211_01
"""

import sqlalchemy as sa

from alembic import op

revision = "20261211_02"
down_revision = "20261211_01"
branch_labels = None
depends_on = None


def upgrade(engine_name: str) -> None:
    if engine_name == "mondey":
        upgrade_mondey()


def upgrade_mondey() -> None:
    # every answer records its child, as a continuous answer has no round to take it from
    op.add_column("milestoneanswer", sa.Column("child_id", sa.Integer, nullable=True))
    op.execute("""
        UPDATE milestoneanswer
        SET child_id = (
            SELECT s.child_id FROM milestoneanswersession AS s
            WHERE s.id = milestoneanswer.answer_session_id
        )
        """)
    op.alter_column("milestoneanswer", "child_id", nullable=False)
    op.create_foreign_key(
        "milestoneanswer_child_id_fkey",
        "milestoneanswer",
        "child",
        ["child_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # Replace the (answer_session_id, milestone_id) primary key with an id. The ids of
    # the existing answers follow the order of their rounds, so that among answers
    # saved at the same time the one with the higher id is from the later round.
    op.add_column("milestoneanswer", sa.Column("id", sa.Integer, nullable=True))
    op.execute("""
        UPDATE milestoneanswer
        SET id = numbered.id
        FROM (
            SELECT a.answer_session_id, a.milestone_id, ROW_NUMBER() OVER (
                ORDER BY s.created_at, s.id, a.milestone_id
            ) AS id
            FROM milestoneanswer AS a
            JOIN milestoneanswersession AS s ON s.id = a.answer_session_id
        ) AS numbered
        WHERE milestoneanswer.answer_session_id = numbered.answer_session_id
          AND milestoneanswer.milestone_id = numbered.milestone_id
        """)
    op.execute("CREATE SEQUENCE milestoneanswer_id_seq OWNED BY milestoneanswer.id")
    op.execute("""
        SELECT setval(
            'milestoneanswer_id_seq',
            COALESCE((SELECT MAX(id) FROM milestoneanswer), 0) + 1,
            false
        )
        """)
    op.alter_column(
        "milestoneanswer",
        "id",
        nullable=False,
        server_default=sa.text("nextval('milestoneanswer_id_seq')"),
    )
    primary_key = sa.inspect(op.get_bind()).get_pk_constraint("milestoneanswer")
    op.drop_constraint(primary_key["name"], "milestoneanswer", type_="primary")
    op.create_primary_key("milestoneanswer_pkey", "milestoneanswer", ["id"])
    op.alter_column("milestoneanswer", "milestone_id", nullable=False)
    op.alter_column("milestoneanswer", "answer_session_id", nullable=True)
    op.create_unique_constraint(
        "uq_milestoneanswer_answer_session_milestone",
        "milestoneanswer",
        ["answer_session_id", "milestone_id"],
    )
    op.create_index(
        "ix_milestoneanswer_child_milestone",
        "milestoneanswer",
        ["child_id", "milestone_id"],
    )
