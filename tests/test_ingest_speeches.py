import pytest

from political_sentiment.ingestion.ingest_raw import save_responses
from political_sentiment.ingestion.ingest_speeches import ingest_speeches


def make_doc(id, session, *speeches):
    body = "\n".join(f"{header}:\n{content}" for header, content in speeches)
    return {
        "id": str(id),
        "dokumentnummer": f"18/{session}",
        "wahlperiode": 18,
        "datum": "2017-06-23",
        "aktualisiert": "2017-06-23T00:00:00+02:00",
        "text": f"Präsident Dr. Norbert Lammert:\nGuten Tag.\n{body}\n(Schluss: 14.38 Uhr)",
    }


KEUL = "Katja Keul (BÜNDNIS 90/DIE GRÜNEN)"
MEMBER = "Dr. Wolfgang Schäuble (CDU/CSU)"
MINISTER = "Dr. Wolfgang Schäuble, Bundesminister der Finanzen"


def rows(db):
    with db.transaction() as conn:
        return conn.execute(
            "SELECT excerpt_id, parlamentsmitglied, party, is_party_in_opposition, offensiveness_score, text"
            " FROM metadata JOIN text USING (excerpt_id) ORDER BY excerpt_id"
        ).fetchall()


@pytest.mark.parametrize("workers", [1, 2])
def test_speeches_are_stored(empty_db, workers):
    ingest_speeches(empty_db, workers)  # creates the tables, nothing to parse yet
    # The party of the minister is only printed in the later document
    save_responses(empty_db, [
        make_doc(1, 240, (KEUL, "Frage."), (MINISTER, "Antwort.")),
        make_doc(2, 241, (MEMBER, "Rede.")),
    ])
    assert ingest_speeches(empty_db, workers) == 3
    assert rows(empty_db) == [
        (10001, "Katja Keul", "GRUENE", 1, None, "Frage."),
        (10002, "Dr. Wolfgang Schäuble", "CDU/CSU", 0, None, "Antwort."),
        (20001, "Dr. Wolfgang Schäuble", "CDU/CSU", 0, None, "Rede."),
    ]
    with empty_db.transaction() as conn:
        assert conn.execute(
            "SELECT date, bt_id, sitzungs_id FROM metadata WHERE excerpt_id = 20001"
        ).fetchone() == ("2017-06-23", 2, 241)


def test_running_again_changes_nothing(db):
    save_responses(db, [make_doc(1, 240, (KEUL, "Frage."))])
    ingest_speeches(db, workers=1)
    before = rows(db)
    assert ingest_speeches(db, workers=1) == 1
    assert rows(db) == before


def test_scores_survive_only_for_unchanged_speeches(db):
    save_responses(db, [make_doc(1, 240, (KEUL, "Eins."), (KEUL, "Zwei."))])
    ingest_speeches(db, workers=1)
    with db.transaction() as conn:
        conn.execute("UPDATE metadata SET offensiveness_score = 40")

    # A corrected document: new speech in front, second one changed
    save_responses(db, [make_doc(1, 240, (KEUL, "Neu."), (KEUL, "Eins."), (KEUL, "Zwei!"))])
    ingest_speeches(db, workers=1)
    assert [(row[5], row[4]) for row in rows(db)] == [("Neu.", None), ("Eins.", 40), ("Zwei!", None)]


def test_speeches_removed_from_a_document_are_deleted(db):
    save_responses(db, [make_doc(1, 240, (KEUL, "Eins."), (KEUL, "Zwei.")), make_doc(2, 241, (KEUL, "Drei."))])
    ingest_speeches(db, workers=1)
    save_responses(db, [make_doc(1, 240, (KEUL, "Eins."))])
    ingest_speeches(db, workers=1)
    assert [row[5] for row in rows(db)] == ["Eins.", "Drei."]
