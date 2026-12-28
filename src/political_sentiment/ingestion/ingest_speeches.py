import json
import logging
import os
from collections import Counter
from collections.abc import Iterator
from contextlib import nullcontext
from multiprocessing import Pool

from political_sentiment.config import settings
from political_sentiment.db.connection import Database
from political_sentiment.db.migrations import migrate
from political_sentiment.ingestion.models import Speech
from political_sentiment.ingestion.parse import (
    SPEECHES_PER_DOCUMENT,
    PartyDirectory,
    normalize_text,
    parse_document,
    printed_parties,
)

logger = logging.getLogger(__name__)

BATCH_SIZE = 100

_directory = PartyDirectory()


def _set_directory(directory: PartyDirectory) -> None:
    global _directory
    _directory = directory


def _count_parties(payload: str) -> tuple[int, Counter]:
    doc = json.loads(payload)
    return doc["wahlperiode"], printed_parties(normalize_text(doc.get("text") or ""))


def _parse(payload: str) -> tuple[int, list[Speech]]:
    doc = json.loads(payload)
    return int(doc["id"]), parse_document(doc, _directory)


def _batches(db: Database) -> Iterator[list[str]]:
    with db.transaction() as conn:
        ids = [row[0] for row in conn.execute("SELECT id FROM unfiltered_response ORDER BY id")]
    for start in range(0, len(ids), BATCH_SIZE):
        batch = ids[start:start + BATCH_SIZE]
        marks = ", ".join("?" * len(batch))
        with db.transaction() as conn:
            rows = conn.execute(
                f"SELECT payload FROM unfiltered_response WHERE id IN ({marks}) ORDER BY id", batch
            ).fetchall()
        yield [row[0] for row in rows]


def save_speeches(db: Database, parsed: list[tuple[int, list[Speech]]]) -> None:
    """
    Replaces all speeches of the given documents, scores of unchanged speeches are kept
    """
    with db.transaction() as conn:
        for bt_id, speeches in parsed:
            scores = {
                (name, text): score
                for name, text, score in conn.execute(
                    "SELECT parlamentsmitglied, text, offensiveness_score"
                    " FROM metadata JOIN text USING (excerpt_id)"
                    " WHERE excerpt_id BETWEEN ? AND ? AND offensiveness_score IS NOT NULL",
                    _id_range(bt_id),
                )
            }
            conn.execute("DELETE FROM metadata WHERE excerpt_id BETWEEN ? AND ?", _id_range(bt_id))
            conn.executemany(
                "INSERT INTO metadata (excerpt_id, parlamentsmitglied, party, date, bt_id,"
                " sitzungs_id, is_party_in_opposition, offensiveness_score)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        s.id,
                        s.speaker.name,
                        s.speaker.party,
                        s.date.isoformat(),
                        s.metadata.BT_id,
                        s.metadata.sitzungs_id,
                        s.metadata.is_party_in_opposition,
                        scores.get((s.speaker.name, s.content), s.offensiveness_score),
                    )
                    for s in speeches
                ],
            )
            conn.executemany(
                "INSERT INTO text (excerpt_id, text) VALUES (?, ?)",
                [(s.id, s.content) for s in speeches],
            )


def _id_range(bt_id: int) -> tuple[int, int]:
    return bt_id * SPEECHES_PER_DOCUMENT, (bt_id + 1) * SPEECHES_PER_DOCUMENT - 1


def ingest_speeches(db: Database | None = None, workers: int | None = None) -> int:
    """
    Parses every raw document into speeches and returns their number, safe to run again
    """
    db = db or Database()
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    migrate(db)

    directory = PartyDirectory()
    with Pool(workers) if workers > 1 else nullcontext() as pool:
        run = pool.map if pool else map
        for batch in _batches(db):
            for wahlperiode, counts in run(_count_parties, batch):
                for (key, party), count in counts.items():
                    directory.add(wahlperiode, key, party, count)
    logger.info("Collected the parties of all printed names")

    documents = total = 0
    _set_directory(directory)
    with Pool(workers, _set_directory, (directory,)) if workers > 1 else nullcontext() as pool:
        run = pool.map if pool else map
        for batch in _batches(db):
            parsed = list(run(_parse, batch))
            save_speeches(db, parsed)
            documents += len(parsed)
            total += sum(len(speeches) for _, speeches in parsed)
            logger.info("Parsed %s documents, %s speeches", documents, total)
    return total


if __name__ == "__main__":
    settings.configure_logging()
    ingest_speeches()
