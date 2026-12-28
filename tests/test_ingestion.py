import json
import sqlite3

import pytest
import requests

from political_sentiment.ingestion import ingest_raw as ingest
from political_sentiment.ingestion import query


def make_doc(id="901", **overrides):
    return {
        "id": id,
        "dokumentnummer": "18/241",
        "wahlperiode": 18,
        "datum": "2017-06-23",
        "aktualisiert": "2017-06-23T00:00:00+02:00",
        "text": "Präsident Lammert",
        **overrides,
    }


class FakeResponse:
    def __init__(self, data, error=None):
        self.data = data
        self.error = error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        return self.data


@pytest.fixture
def fake_api(monkeypatch):
    """Serves the given pages in order and records the cursor of each request"""
    def install(*pages):
        cursors = []
        remaining = iter(pages)

        def get(url, params, timeout):
            cursors.append(params.get("cursor"))
            return next(remaining)

        monkeypatch.setattr(query.requests, "get", get)
        return cursors
    return install


def page(docs, cursor):
    return FakeResponse({"documents": docs, "cursor": cursor, "numFound": 2})


def rows(db):
    with db.transaction() as conn:
        return conn.execute("SELECT * FROM unfiltered_response ORDER BY id").fetchall()


def test_fetch_all_follows_cursor_until_empty_page(fake_api):
    cursors = fake_api(page([make_doc("1")], "a"), page([make_doc("2")], "b"), page([], "b"))
    docs = [doc["id"] for docs in query.fetch_all() for doc in docs]
    assert docs == ["1", "2"]
    assert cursors == [None, "a", "b"]


def test_fetch_all_does_not_modify_params(fake_api):
    fake_api(page([make_doc()], "a"), page([], "a"))
    params = {"apikey": "x"}
    list(query.fetch_all(params=params))
    assert params == {"apikey": "x"}
    assert "cursor" not in query.PARAMS


def test_save_responses_stores_full_document(db):
    doc = make_doc()
    ingest.save_responses(db, [doc])
    [(id, nummer, wahlperiode, datum, aktualisiert, payload)] = rows(db)
    assert (id, nummer, wahlperiode, datum) == (901, "18/241", 18, "2017-06-23")
    assert aktualisiert == doc["aktualisiert"]
    assert json.loads(payload) == doc


def test_save_responses_replaces_existing_document(db):
    ingest.save_responses(db, [make_doc()])
    ingest.save_responses(db, [make_doc(text="neu")])
    [row] = rows(db)
    assert json.loads(row[-1])["text"] == "neu"


def test_save_responses_is_all_or_nothing(db):
    with pytest.raises(sqlite3.IntegrityError):
        ingest.save_responses(db, [make_doc("1"), make_doc("2", datum=None)])
    assert rows(db) == []


def test_ingest_raw_migrates_and_stores_all_pages(empty_db, fake_api):
    fake_api(page([make_doc("1")], "a"), page([make_doc("2")], "b"), page([], "b"))
    ingest.ingest_raw(empty_db)
    assert [row[0] for row in rows(empty_db)] == [1, 2]


def test_ingest_raw_keeps_finished_pages_on_http_error(empty_db, fake_api):
    fake_api(page([make_doc("1")], "a"), FakeResponse(None, requests.HTTPError("500")))
    with pytest.raises(requests.HTTPError):
        ingest.ingest_raw(empty_db)
    assert [row[0] for row in rows(empty_db)] == [1]
