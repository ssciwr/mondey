import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION = (
    Path(__file__).parents[1]
    / "alembic/versions/20261211_02_add_continuous_milestone_answers.py"
)


@pytest.fixture
def migration_connection():
    database_url = os.getenv("MONDEY_TEST_POSTGRES_URL")
    if database_url is None:
        pytest.skip("Set MONDEY_TEST_POSTGRES_URL to exercise PostgreSQL migrations")
    engine = sa.create_engine(database_url)
    assert engine.dialect.name == "postgresql"
    with engine.connect() as connection, connection.begin():
        # Isolate test tables from any existing application data. Rollback
        # removes the schema and all test data when this fixture exits.
        schema = f"continuous_answers_test_{uuid4().hex}"
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        connection.exec_driver_sql(f'SET LOCAL search_path TO "{schema}"')
        yield connection
        connection.rollback()
    engine.dispose()


def load_migration(connection, monkeypatch):
    spec = importlib.util.spec_from_file_location("continuous_migration", MIGRATION)
    assert spec is not None and spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    monkeypatch.setattr(
        migration, "op", Operations(MigrationContext.configure(connection))
    )
    return migration


def test_answers_get_ids_in_round_order_and_their_child(
    migration_connection, monkeypatch
):
    connection = migration_connection
    # the tables as they were before the migration
    connection.exec_driver_sql("CREATE TABLE child (id SERIAL PRIMARY KEY)")
    connection.exec_driver_sql("""
        CREATE TABLE milestoneanswersession (
            id SERIAL PRIMARY KEY,
            child_id INTEGER NOT NULL REFERENCES child (id),
            created_at TIMESTAMP WITH TIME ZONE NOT NULL
        )
        """)
    connection.exec_driver_sql("""
        CREATE TABLE milestoneanswer (
            answer_session_id INTEGER NOT NULL
                REFERENCES milestoneanswersession (id) ON DELETE CASCADE,
            milestone_id INTEGER NOT NULL,
            milestone_group_id INTEGER,
            answer INTEGER NOT NULL,
            PRIMARY KEY (answer_session_id, milestone_id)
        )
        """)
    connection.exec_driver_sql("INSERT INTO child (id) VALUES (1), (2)")
    # round 10 was created after round 20
    connection.exec_driver_sql("""
        INSERT INTO milestoneanswersession (id, child_id, created_at) VALUES
            (10, 1, '2026-02-01T00:00:00Z'),
            (20, 2, '2026-01-01T00:00:00Z')
        """)
    connection.exec_driver_sql("""
        INSERT INTO milestoneanswer
            (answer_session_id, milestone_id, milestone_group_id, answer)
        VALUES (10, 2, 1, 3), (10, 1, 1, 2), (20, 1, 1, 0)
        """)

    load_migration(connection, monkeypatch).upgrade("mondey")

    rows = connection.exec_driver_sql("""
        SELECT id, answer_session_id, child_id, milestone_id, answer
        FROM milestoneanswer ORDER BY id
        """).all()
    assert [tuple(row) for row in rows] == [
        (1, 20, 2, 1, 0),
        (2, 10, 1, 1, 2),
        (3, 10, 1, 2, 3),
    ]
    # an answer outside a round gets the next id
    connection.exec_driver_sql("""
        INSERT INTO milestoneanswer (child_id, milestone_id, milestone_group_id, answer)
        VALUES (1, 1, 1, 1), (1, 1, 1, 2)
        """)
    ids = connection.exec_driver_sql(
        "SELECT id FROM milestoneanswer WHERE answer_session_id IS NULL ORDER BY id"
    ).scalars()
    assert list(ids) == [4, 5]
    # still one answer per milestone in a round
    with pytest.raises(sa.exc.IntegrityError), connection.begin_nested():
        connection.exec_driver_sql("""
            INSERT INTO milestoneanswer
                (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
            VALUES (10, 1, 1, 1, 1)
            """)
    # every answer has a child and a milestone
    for column in ["child_id", "milestone_id"]:
        with pytest.raises(sa.exc.IntegrityError), connection.begin_nested():
            connection.exec_driver_sql(
                f"UPDATE milestoneanswer SET {column} = NULL WHERE id = 1"
            )
    # and its child exists
    with pytest.raises(sa.exc.IntegrityError), connection.begin_nested():
        connection.exec_driver_sql(
            "UPDATE milestoneanswer SET child_id = 3 WHERE id = 1"
        )
