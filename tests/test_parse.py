import datetime

import pytest

from political_sentiment.config import settings
from political_sentiment.ingestion.government import governing_parties, is_in_opposition
from political_sentiment.ingestion.parse import (
    PartyDirectory,
    clean_content,
    name_key,
    normalize_name,
    normalize_party,
    normalize_text,
    parse_document,
    printed_parties,
    session_text,
    split_turns,
)

CHAIR = "Präsident Dr. Norbert Lammert:\nDie Sitzung ist eröffnet.\n"
END = "\n(Schluss: 14.38 Uhr)\n"


def make_doc(body, **overrides):
    return {
        "id": "901",
        "dokumentnummer": "18/241",
        "wahlperiode": 18,
        "datum": "2017-06-23",
        "text": f"Plenarprotokoll 18/241\nInhalt:\nVolker Kauder (CDU/CSU)\n{CHAIR}{body}{END}",
        **overrides,
    }


def turns(body):
    return [(t.name, t.party, t.content) for t in split_turns(normalize_text(CHAIR + body + END))]


@pytest.fixture
def directory():
    directory = PartyDirectory()
    directory.add(18, "wolfgang schäuble", "CDU/CSU", 10)
    return directory


# --- Spellings ------------------------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("CDU/CSU", "CDU/CSU"), ("CDU/ CSU", "CDU/CSU"), ("CDU CSU", "CDU/CSU"), ("CSU/CSU", "CDU/CSU"),
    ("SPD", "SPD"), ("SDP", "SPD"),
    ("F.D.P.", "FDP"), ("FPD", "FDP"),
    ("AfD", "AfD"),
    ("GRÜNE", "GRUENE"), ("GRÜNE/Bündnis 90", "GRUENE"), ("BÜNDNIS 90/DIE GRÜ-\nNEN", "GRUENE"),
    ("PDS", "LINKE"), ("PDS/Linke Liste", "LINKE"), ("Gruppe der PDS", "LINKE"), ("Die Linke", "LINKE"),
    ("fraktionslos", None), ("BSW", None), ("Bayern", None),
])
def test_normalize_party(raw, expected):
    assert normalize_party(raw) == expected
    assert expected is None or expected in settings.PARTIES


@pytest.mark.parametrize("raw, expected", [
    ("Frau Renger", "Renger"),
    ("Schmitt -Vockenhausen", "Schmitt-Vockenhausen"),
    ("Mü ller (Berlin)", "Müller (Berlin)"),
    ("Olaf in der Beek", "Olaf in der Beek"),
    ("Ursula von der Leyen", "Ursula von der Leyen"),
    ("Zweite Zusatzfrage.Günther Nolting", "Günther Nolting"),
    ("Prof.Dr. Lammert", "Prof.Dr. Lammert"),
])
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize("name", [
    "Wolfgang Schäuble", "Dr. Wolfgang Schäuble", "Prof. Dr. h. c. Wolfgang Schäuble", "Wolfgang Schäuble (Offenburg)",
])
def test_name_key_ignores_titles_and_constituency(name):
    assert name_key(name) == "wolfgang schäuble"


# --- Session boundaries ---------------------------------------------------------------------

def test_session_text_drops_contents_and_annex():
    text = f"Inhalt:\nA (SPD) 12 A\nBeginn: 9.00 Uhr\n{CHAIR}Rede{END}Anlage 1\nB (SPD): Text"
    assert session_text(text) == f"{CHAIR}Rede\n"


def test_session_text_without_closing_time_ends_at_annex():
    text = f"{CHAIR}Rede\nAnlagen zum Stenografischen Bericht\nAnlage 1\nListe"
    assert session_text(text).strip().endswith("Rede")


def test_break_does_not_end_the_session():
    text = f"{CHAIR}(Ende der Befragung: 13.40 Uhr)\nRede{END}"
    assert "Rede" in session_text(text)


def test_session_start_is_not_confused_with_a_date_in_a_speech():
    text = f"Inhalt:\nA (SPD)\n{CHAIR}Ab Beginn 9 Uhr, seit Beginn 2015.\n{CHAIR}Rede{END}"
    assert session_text(text) == f"{CHAIR}Ab Beginn 9 Uhr, seit Beginn 2015.\n{CHAIR}Rede\n"


def test_session_text_without_chair_is_empty():
    assert session_text("Nur ein Inhaltsverzeichnis") == ""


# --- Turns ----------------------------------------------------------------------------------

@pytest.mark.parametrize("header, name, party", [
    ("Volker Kauder (CDU/CSU):\n", "Volker Kauder", "CDU/CSU"),
    ("Volker\xa0Beck (Köln) (BÜNDNIS\xa090/DIE GRÜNEN):\n", "Volker Beck (Köln)", "GRUENE"),
    ("Dr. Wolfgang Ullmann (BÜNDNIS 90/DIE GRÜ-\nNEN): ", "Dr. Wolfgang Ullmann", "GRUENE"),
    ("Frau Dr. Hamm-Brücher (FDP) : ", "Dr. Hamm-Brücher", "FDP"),
    ("Müller (SPD), Berichterstatter: ", "Müller", "SPD"),
    ("Brandt (SPD) (von der SPD mit Beifall begrüßt) : ", "Brandt", "SPD"),
    ("Schmidt: (Nürnberg) (SPD): ", "Schmidt (Nürnberg)", "SPD"),
    ("Dr. h. c. (Univ Kyiv) Hans Michelbach (CDU/CSU):\n", "Dr. h. c. Hans Michelbach", "CDU/CSU"),
])
def test_member_headers(header, name, party):
    assert turns(f"{header}Das ist gut.") == [(name, party, "Das ist gut.")]


def test_header_glued_to_previous_sentence_starts_new_turn():
    assert turns("Olaf Scholz (SPD):\nBitte schön.Wolfgang Gehrcke (DIE LINKE): \nHerzlichen Dank.") == [
        ("Olaf Scholz", "SPD", "Bitte schön."),
        ("Wolfgang Gehrcke", "LINKE", "Herzlichen Dank."),
    ]


@pytest.mark.parametrize("header", [
    "Vizepräsidentin Claudia Roth:\n",
    "Marco Bülow (fraktionslos):\n",
    "Sahra Wagenknecht (BSW):\n",
    "Dr. Edmund Stoiber, Ministerpräsident (Bayern):\n",
])
def test_unwanted_speakers_are_not_added_to_the_previous_speech(header):
    result = list(split_turns(CHAIR + f"Olaf Scholz (SPD):\nErster Satz.\n{header}Etwas anderes." + END))
    assert result[0].content == "Erster Satz."
    assert all(t.party is None and t.office for t in result[1:])


def test_speaker_continues_after_the_chair_in_a_new_turn():
    body = "Olaf Scholz (SPD):\nEins.\nVizepräsidentin Claudia Roth:\nIhre Zeit!\nOlaf Scholz (SPD):\nZwei."
    assert turns(body) == [("Olaf Scholz", "SPD", "Eins."), ("Olaf Scholz", "SPD", "Zwei.")]


@pytest.mark.parametrize("office", [
    "Bundesminister der Finanzen",
    "Bundesminister für Arbeit und\nSozialordnung",
    "Parl. Staatssekretär beim\nBundesminister der Verteidigung",
])
def test_office_headers(office):
    [turn] = split_turns(f"{CHAIR}Dr. Wolfgang Schäuble, {office}: Danke.{END}")
    assert (turn.name, turn.party, turn.content) == ("Dr. Wolfgang Schäuble", None, "Danke.")
    assert turn.office == office.replace("\n", " ")


@pytest.mark.parametrize("interjection", [
    "(Beifall bei der SPD)",
    "(Beifall bei der SPD sowie bei Abgeordneten\nder CDU/CSU – Elke Ferner [SPD]: Sie haben\nkeine Ahnung!)",
    "(Dr. Ritz [CDU/CSU] : Sehr wahr!)",
    "(Zurufe –\nHans Eichel, Bundesminister: Das ist\nunglaublich!)",
    "(Beifall",
])
def test_interjections_are_removed(interjection):
    assert turns(f"Olaf Scholz (SPD):\nErstens.\n{interjection}\nZweitens.") == [
        ("Olaf Scholz", "SPD", "Erstens. Zweitens.")
    ]


def test_normal_brackets_in_a_sentence_are_kept():
    text = "Das Gesetz (Drucksache 8/72) ist gut."
    assert turns(f"Olaf Scholz (SPD):\n{text}")[0][2] == text


@pytest.mark.parametrize("raw, expected", [
    ("Geschäfts-\nordnung", "Geschäftsordnung"),
    ("Tages\n-\nordnung", "Tagesordnung"),
    ("Straßen-\nund Luftverkehr", "Straßen- und Luftverkehr"),
    ("PDS-\nFraktion", "PDS-Fraktion"),
    ("zwei  \n\n Zeilen \n", "zwei Zeilen"),
])
def test_clean_content_joins_lines(raw, expected):
    assert clean_content(raw) == expected


def test_page_furniture_is_removed():
    body = (
        "Volker Kauder (CDU/CSU):\nErstens.\n9399\n"
        "Deutscher Bundestag — 8. Wahlperiode — 100. Sitzung. Bonn, den 22. Juni 1978 \n"
        "Volker KauderZweitens."
    )
    assert turns(body)[0][2] == "Erstens. Zweitens."


# --- Government -----------------------------------------------------------------------------

@pytest.mark.parametrize("date, parties", [
    ("1976-01-14", {"SPD", "FDP"}),
    ("1982-09-30", {"SPD"}),
    ("1982-10-01", {"CDU/CSU", "FDP"}),
    ("1998-10-26", {"CDU/CSU", "FDP"}),
    ("1998-10-27", {"SPD", "GRUENE"}),
    ("2017-10-24", {"CDU/CSU", "SPD"}),
    ("2024-11-06", {"SPD", "GRUENE", "FDP"}),
    ("2024-11-07", {"SPD", "GRUENE"}),
    ("2026-01-01", {"CDU/CSU", "SPD"}),
])
def test_governing_parties(date, parties):
    date = datetime.date.fromisoformat(date)
    assert governing_parties(date) == parties
    assert {p for p in settings.PARTIES if not is_in_opposition(p, date)} == parties


def test_unknown_government_raises():
    with pytest.raises(ValueError):
        governing_parties(datetime.date(1960, 1, 1))


# --- Party of office holders ----------------------------------------------------------------

DATE = datetime.date(2017, 6, 23)


def test_directory_resolves_by_name_without_title(directory):
    assert directory.resolve("Dr. Wolfgang Schäuble", "Bundesminister", 18, DATE) == "CDU/CSU"


def test_directory_falls_back_to_other_terms(directory):
    assert directory.resolve("Wolfgang Schäuble", "Bundesminister", 12, DATE) == "CDU/CSU"


def test_directory_ignores_namesakes_outside_the_government(directory):
    directory.add(18, "wolfgang schäuble", "LINKE", 100)
    assert directory.resolve("Wolfgang Schäuble", "Bundesminister", 18, DATE) == "CDU/CSU"


def test_directory_rejects_ambiguous_and_unknown_names(directory):
    directory.add(18, "wolfgang schäuble", "SPD", 10)
    assert directory.resolve("Wolfgang Schäuble", "Bundesminister", 18, DATE) is None
    assert directory.resolve("Niemand", "Bundesminister", 18, DATE) is None


def test_office_holder_list_is_used_only_while_the_party_governs():
    directory = PartyDirectory()
    assert directory.resolve("Schmidt", "Bundeskanzler", 8, datetime.date(1977, 1, 1)) == "SPD"
    assert directory.resolve("Schmidt", "Bundeskanzler", 10, datetime.date(1984, 1, 1)) is None


def test_printed_parties_counts_headers_and_interjections():
    text = "Dr. Kohl (CDU/CSU): Ja\n(Kohl [CDU/CSU]: Nein! – Müller [Berlin] [SPD]: Doch!)"
    assert printed_parties(text) == {("kohl", "CDU/CSU"): 2, ("müller", "SPD"): 1}


# --- Documents ------------------------------------------------------------------------------

def test_parse_document(directory):
    doc = make_doc(
        "Katja Keul (BÜNDNIS 90/DIE GRÜNEN):\nEine Frage.\n"
        "Dr. Wolfgang Schäuble, Bundesminister der Finanzen:\nEine Antwort."
    )
    question, answer = parse_document(doc, directory)

    assert (question.id, question.speaker.party, question.content) == (9010001, "GRUENE", "Eine Frage.")
    assert question.date == DATE
    assert (question.metadata.BT_id, question.metadata.sitzungs_id) == (901, 241)
    assert question.metadata.is_party_in_opposition
    assert question.offensiveness_score is None

    assert (answer.id, answer.speaker.name, answer.speaker.party) == (9010002, "Dr. Wolfgang Schäuble", "CDU/CSU")
    assert not answer.metadata.is_party_in_opposition


@pytest.mark.parametrize("header", [
    "Niemand Bekannt, Bundesminister der Finanzen",
    "Dr. Wolfgang Schäuble, Staatssekretär im Bundesministerium",
    "Dr. Wolfgang Schäuble, Staatsminister (Bayern)",
])
def test_office_holders_without_a_party_are_skipped(directory, header):
    assert parse_document(make_doc(f"{header}:\nEine Antwort."), directory) == []


@pytest.mark.parametrize("text", [None, "", "[B\n\nB]"])
def test_document_without_text_has_no_speeches(directory, text):
    assert parse_document(make_doc("", text=text), directory) == []


def test_document_with_text_of_another_session_is_skipped(directory, caplog):
    body = "Olaf Scholz (SPD):\nEine Rede."
    assert parse_document(make_doc(body, dokumentnummer="18/240"), directory) == []
    assert "another session" in caplog.text


def test_cut_off_session_number_is_accepted(directory):
    doc = make_doc("Olaf Scholz (SPD):\nEine Rede.")
    doc["text"] = doc["text"].replace("18/241", "18/2 41")
    assert len(parse_document(doc, directory)) == 1
