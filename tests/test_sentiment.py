import datetime

import pandas as pd

from political_sentiment.eval.plotting import government_spans
from political_sentiment.eval.sentiment import clean_for_sentiment, excerpt, load_scores, sample_speeches, save_scores

TEXT = " ".join(f"Das ist Nummer {i} von vielen." for i in range(100))


def make_speeches(party, count, year=2000, opposition=True, length=1000):
    return pd.DataFrame({
        "party": party, "year": year, "is_party_in_opposition": opposition, "length": length,
    }, index=range(count))


def test_sample_is_limited_per_party_year_and_role():
    speeches = pd.concat([
        make_speeches("SPD", 50),
        make_speeches("SPD", 50, opposition=False),
        make_speeches("FDP", 3),
        make_speeches("AfD", 50, length=100),
    ], ignore_index=True)
    speeches["excerpt_id"] = speeches.index
    sample = sample_speeches(speeches, per_cell=10)
    assert sample.groupby(["party", "is_party_in_opposition"]).size().to_dict() == {
        ("SPD", True): 10, ("SPD", False): 10, ("FDP", True): 3,
    }
    assert sample.equals(sample_speeches(speeches, per_cell=10))


def test_excerpt_has_whole_sentences_and_is_repeatable():
    part = excerpt(TEXT, key=7, length=200)
    assert part in TEXT
    assert part.startswith("Das ist") and part.endswith(".")
    assert 150 < len(part) <= 200
    assert part == excerpt(TEXT, key=7, length=200)
    assert len({excerpt(TEXT, key, length=200) for key in range(20)}) > 10


def test_excerpt_keeps_short_texts_and_limits_long_sentences():
    assert excerpt("Nur ein Satz.", key=1) == "Nur ein Satz."
    assert len(excerpt("wort " * 1000, key=1, length=100)) == 200


def test_clean_for_sentiment():
    assert clean_for_sentiment("Über 20 Mio. – ja!") == "über zwei null mio ja"


def test_scores_can_be_saved_and_loaded(tmp_path):
    scores = pd.DataFrame({"date": pd.to_datetime(["2017-06-23"]), "tone": [-0.5], "general_neutral": [None]})
    save_scores(scores, tmp_path / "scores.csv.gz")
    loaded = load_scores(tmp_path / "scores.csv.gz")
    assert loaded["date"][0] == pd.Timestamp("2017-06-23")
    assert loaded["tone"][0] == -0.5


def test_government_spans_join_consecutive_governments():
    spans = government_spans("SPD", datetime.date(2010, 1, 1))
    assert spans == [
        (pd.Timestamp("1969-10-22"), pd.Timestamp("1982-10-01")),
        (pd.Timestamp("1998-10-27"), pd.Timestamp("2009-10-28")),
    ]
    assert government_spans("AfD", datetime.date(2026, 1, 1)) == []
