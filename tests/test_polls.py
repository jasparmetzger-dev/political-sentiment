import datetime
import json

import pandas as pd
import pytest

from political_sentiment.db.models import Poll
from political_sentiment.eval.polls import average_polls, load_polls
from political_sentiment.ingestion import ingest_polls as polls

DAY = datetime.date(2016, 5, 4)


def make_page(*rows, header=("", "", "CDU/CSU", "SPD", "GRÜNE", "PDS", "Sonstige", "", "Befragte", "Zeitraum")):
    def line(cells):
        return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"
    links = '<a href="forsa/2013.htm">13</a><a href="forsa/ost.htm">Ost</a><a href="emnid/2013.htm">E</a>'
    return f'<html>{links}<table class="wilko">{line(header)}{"".join(line(r) for r in rows)}</table></html>'


ROW = ("04.05.2016", "", "33,5 %", "21 %", "–", "9 %", "8 %", "", "2.501", "25.04.–29.04.")
DAWUM = {
    "Parliaments": {"0": {"Shortcut": "Bundestag"}, "1": {"Shortcut": "Berlin"}},
    "Institutes": {"2": {"Name": "Forsa"}},
    "Parties": {
        "0": {"Shortcut": "Sonstige"}, "2": {"Shortcut": "SPD"}, "4": {"Shortcut": "Grüne"},
        "5": {"Shortcut": "Linke"}, "23": {"Shortcut": "BSW"},
    },
    "Surveys": {
        "9": {"Date": "2024-01-02", "Surveyed_Persons": "2502", "Parliament_ID": "0", "Institute_ID": "2",
              "Results": {"2": 15, "4": 13.5, "5": 4, "23": 3, "0": 5}},
        "8": {"Date": "2024-01-02", "Surveyed_Persons": "0", "Parliament_ID": "0", "Institute_ID": "2",
              "Results": {"2": 16}},
        "7": {"Date": "2024-01-02", "Surveyed_Persons": "900", "Parliament_ID": "1", "Institute_ID": "2",
              "Results": {"2": 40}},
    },
}


def test_parse_wahlrecht():
    assert polls.parse_wahlrecht(make_page(ROW), "Forsa") == [
        Poll("Forsa", DAY, "CDU/CSU", 33.5, 2501, "wahlrecht.de"),
        Poll("Forsa", DAY, "SPD", 21.0, 2501, "wahlrecht.de"),
        Poll("Forsa", DAY, "LINKE", 9.0, 2501, "wahlrecht.de"),
    ]


def test_parse_wahlrecht_skips_elections_notes_and_missing_columns():
    election = ("22.09.2013", "", "41,5 %", "25,7 %", "8,4 %", "8,6 %", "4 %", "", "Bundestagswahl")
    short = ("03.01.2002", "", "38 %", "38 %", "5 %", "7 %", "4 %")
    result = polls.parse_wahlrecht(make_page(election, ("SPD = Sozialdemokraten",), short), "Forsa")
    assert {(p.date.year, p.respondents) for p in result} == {(2002, None)}
    assert len(result) == 4


def test_archive_pages_only_of_the_same_institute():
    url = polls.WAHLRECHT_URL + "forsa.htm"
    assert polls.archive_pages(make_page(), url) == [polls.WAHLRECHT_URL + "forsa/2013.htm"]


def test_parse_dawum_only_federal_polls_and_known_parties():
    result = polls.parse_dawum(DAWUM)
    assert [(p.party, p.share, p.respondents) for p in result] == [
        ("SPD", 15.0, 2502), ("GRUENE", 13.5, 2502), ("LINKE", 4.0, 2502), ("SPD", 16.0, None),
    ]


class FakeResponse:
    encoding = None

    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass

    def json(self):
        return json.loads(self.text)


def test_ingest_polls_joins_both_sources_and_can_run_again(empty_db, monkeypatch):
    late = ("04.05.2018", *ROW[1:])

    def get(url, timeout):
        return FakeResponse(json.dumps(DAWUM) if url == polls.DAWUM_URL else make_page(ROW, late))

    monkeypatch.setattr(polls.requests, "get", get)
    monkeypatch.setattr(polls.time, "sleep", lambda seconds: None)
    count = polls.ingest_polls(empty_db)
    assert polls.ingest_polls(empty_db) == count

    stored = load_polls(empty_db)
    assert set(stored["date"].dt.year) == {2016, 2024}  # wahlrecht.de is only used before DAWUM starts
    newest = stored[(stored["source"] == "dawum.de") & (stored["party"] == "SPD")]
    assert newest["share"].tolist() == [15.0]


def test_failed_download_keeps_the_old_polls(db, monkeypatch):
    polls.save_polls(db, [Poll("Forsa", DAY, "SPD", 21.0, None, "wahlrecht.de")])

    def get(url, timeout):
        raise polls.requests.ConnectionError

    monkeypatch.setattr(polls.requests, "get", get)
    with pytest.raises(polls.requests.ConnectionError):
        polls.ingest_polls(db)
    assert len(load_polls(db)) == 1


def test_average_polls_weights_institutes_equally_and_keeps_gaps():
    data = pd.DataFrame({
        "institute": ["Forsa", "Forsa", "Allensbach", "Forsa", "Unknown"],
        "date": pd.to_datetime(["2020-01-07", "2020-01-21", "2020-01-15", "2020-03-03", "2020-01-01"]),
        "party": "SPD",
        "share": [10, 14, 18, 20, 90],
    })
    result = average_polls(data, "M")["SPD"]
    assert result.index.astype(str).tolist() == ["2020-01", "2020-02", "2020-03"]
    assert result.iloc[0] == 15 and pd.isna(result.iloc[1]) and result.iloc[2] == 20
