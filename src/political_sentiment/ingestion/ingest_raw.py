import json
import logging

from political_sentiment.config import settings
from political_sentiment.db.connection import Database
from political_sentiment.db.migrations import migrate
from political_sentiment.ingestion.query import fetch_all

logger = logging.getLogger(__name__)


def save_responses(db: Database, docs: list[dict]) -> None:
    """
    Stores raw API documents, replacing older copies with the same id
    """
    rows = [
        (
            int(doc["id"]),
            doc["dokumentnummer"],
            doc["wahlperiode"],
            doc["datum"],
            doc["aktualisiert"],
            json.dumps(doc, ensure_ascii=False),
        )
        for doc in docs
    ]
    with db.transaction() as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO unfiltered_response"
            " (id, dokumentnummer, wahlperiode, datum, aktualisiert, payload)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            rows,
        )


def ingest_raw(db: Database | None = None) -> None:
    """
    Fetches every document and commits page by page, safe to run again
    """
    db = db or Database()
    migrate(db)
    for docs in fetch_all():
        save_responses(db, docs)


if __name__ == "__main__":
    settings.configure_logging()
    ingest_raw()
