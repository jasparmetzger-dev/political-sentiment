import logging

from .connection import Database

logger = logging.getLogger(__name__)

# Append only: each entry is one schema version, never edit one that has been applied.
MIGRATIONS: list[list[str]] = [
    [
        """
        CREATE TABLE unfiltered_response (
            id              INTEGER PRIMARY KEY, -- DIP document id
            dokumentnummer  TEXT NOT NULL,
            wahlperiode     INTEGER NOT NULL,
            datum           TEXT NOT NULL,       -- YYYY-MM-DD
            aktualisiert    TEXT NOT NULL,       -- ISO 8601, to detect changed documents
            payload         TEXT NOT NULL CHECK (json_valid(payload))
        )
        """,
        """
        CREATE TABLE metadata (
            excerpt_id              INTEGER PRIMARY KEY,
            parlamentsmitglied      TEXT NOT NULL,
            party                   TEXT NOT NULL,
            date                    TEXT NOT NULL, -- YYYY-MM-DD
            bt_id                   INTEGER NOT NULL,
            sitzungs_id             INTEGER NOT NULL,
            is_party_in_opposition  INTEGER NOT NULL CHECK (is_party_in_opposition IN (0, 1)),
            offensiveness_score     INTEGER CHECK (offensiveness_score BETWEEN 0 AND 100) -- NULL = not scored yet
        )
        """,
        """
        CREATE TABLE text (
            excerpt_id  INTEGER PRIMARY KEY REFERENCES metadata (excerpt_id) ON DELETE CASCADE,
            text        TEXT NOT NULL
        )
        """,
        "CREATE INDEX idx_metadata_party_date ON metadata (party, date)",
    ],
    [
        """
        CREATE TABLE poll (
            institute    TEXT NOT NULL,
            date         TEXT NOT NULL, -- YYYY-MM-DD, day of publication
            party        TEXT NOT NULL,
            share        REAL NOT NULL CHECK (share BETWEEN 0 AND 100), -- percent
            respondents  INTEGER,       -- NULL = not published
            source       TEXT NOT NULL,
            PRIMARY KEY (institute, date, party)
        ) WITHOUT ROWID
        """,
    ],
]


def migrate(db: Database | None = None) -> int:
    """
    Applies all pending migrations atomically and returns the schema version
    """
    db = db or Database()
    target = len(MIGRATIONS)

    with db.transaction() as conn:
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        if current > target:
            raise RuntimeError(
                f"Database is at version {current}, but the code only knows {target}"
            )

        for version, statements in enumerate(MIGRATIONS[current:], start=current + 1):
            for statement in statements:
                conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {version}")
            logger.info("Applied migration %s of %s", version, target)

    return target
