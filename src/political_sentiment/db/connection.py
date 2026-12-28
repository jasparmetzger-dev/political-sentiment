import sqlite3
from pathlib import Path
from typing import Iterator
from contextlib import contextmanager

from political_sentiment.config import settings


class Database():
    def __init__(
        self,
        path: Path | str = settings.DB_PATH
    ):
        self._path = str(path)

    def _connect(self) -> sqlite3.Connection:
        Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(
            database=self._path,
            timeout=10,
            isolation_level=None # handled by the transaction layer
        )
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally: conn.close()
