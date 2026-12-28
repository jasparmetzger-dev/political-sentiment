import dataclasses
import sqlite3

import pytest

from political_sentiment.db import migrations, models
from political_sentiment.db.migrations import migrate

INSERT_METADATA = "INSERT INTO metadata VALUES (1, 'A', 'SPD', '2017-06-23', 901, 241, ?, ?)"


def scalar(db, sql):
    with db.transaction() as conn:
        return conn.execute(sql).fetchone()[0]


def test_transaction_commits(db):
    with db.transaction() as conn:
        conn.execute(INSERT_METADATA, (1, None))
    assert scalar(db, "SELECT count(*) FROM metadata") == 1


def test_transaction_rolls_back_on_error(db):
    with pytest.raises(ValueError), db.transaction() as conn:
        conn.execute(INSERT_METADATA, (1, None))
        raise ValueError
    assert scalar(db, "SELECT count(*) FROM metadata") == 0


def test_migrate_is_repeatable(empty_db):
    latest = len(migrations.MIGRATIONS)
    assert migrate(empty_db) == latest
    assert migrate(empty_db) == latest
    assert scalar(empty_db, "PRAGMA user_version") == latest


def test_migrate_applies_only_new_migrations(db, monkeypatch):
    extended = [*migrations.MIGRATIONS, ["CREATE TABLE extra (a)"]]
    monkeypatch.setattr(migrations, "MIGRATIONS", extended)
    assert migrate(db) == len(extended)
    assert scalar(db, "SELECT count(*) FROM extra") == 0


def test_failed_migration_rolls_back_completely(db, monkeypatch):
    before = scalar(db, "PRAGMA user_version")
    broken = [*migrations.MIGRATIONS, ["CREATE TABLE extra (a)", "BROKEN"]]
    monkeypatch.setattr(migrations, "MIGRATIONS", broken)
    with pytest.raises(sqlite3.OperationalError):
        migrate(db)
    assert scalar(db, "PRAGMA user_version") == before
    assert scalar(db, "SELECT count(*) FROM sqlite_master WHERE name = 'extra'") == 0


def test_migrate_rejects_newer_database(db):
    with db.transaction() as conn:
        conn.execute("PRAGMA user_version = 999")
    with pytest.raises(RuntimeError):
        migrate(db)


@pytest.mark.parametrize("table, model", [
    ("unfiltered_response", models.UnfilteredResponse),
    ("metadata", models.Metadata),
    ("text", models.Text),
    ("poll", models.Poll),
])
def test_models_match_tables(db, table, model):
    with db.transaction() as conn:
        columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
    assert columns == [f.name for f in dataclasses.fields(model)]


@pytest.mark.parametrize("opposition, score", [(2, None), (1, -1), (1, 101)])
def test_metadata_rejects_invalid_values(db, opposition, score):
    with pytest.raises(sqlite3.IntegrityError), db.transaction() as conn:
        conn.execute(INSERT_METADATA, (opposition, score))


def test_text_requires_metadata_and_is_deleted_with_it(db):
    with pytest.raises(sqlite3.IntegrityError), db.transaction() as conn:
        conn.execute("INSERT INTO text VALUES (1, 'orphan')")

    with db.transaction() as conn:
        conn.execute(INSERT_METADATA, (1, 50))
        conn.execute("INSERT INTO text VALUES (1, 'hi')")
        conn.execute("DELETE FROM metadata")
    assert scalar(db, "SELECT count(*) FROM text") == 0
