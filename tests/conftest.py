import pytest

from political_sentiment.db.connection import Database
from political_sentiment.db.migrations import migrate


@pytest.fixture
def empty_db(tmp_path):
    return Database(tmp_path / "data" / "test.db")


@pytest.fixture
def db(empty_db):
    migrate(empty_db)
    return empty_db
