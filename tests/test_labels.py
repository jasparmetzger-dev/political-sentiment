import pandas as pd
import pytest

from political_sentiment.config import settings
from political_sentiment.eval import labels
from political_sentiment.eval.labels import CLASSES, compare_models, load_labels, macro_f1


def test_macro_f1():
    truth = pd.Series(["negative", "negative", "neutral", "positive"])
    predicted = pd.Series(["negative", "neutral", "neutral", "neutral"])
    scores = macro_f1(truth, predicted)
    assert scores["negative"] == pytest.approx(2 / 3)
    assert scores["neutral"] == pytest.approx(1 / 2)
    assert scores["positive"] == 0
    assert scores["macro"] == pytest.approx((2 / 3 + 1 / 2) / 3)


def test_macro_f1_is_one_when_everything_is_right():
    truth = pd.Series(CLASSES)
    assert macro_f1(truth, truth)["macro"] == 1


def test_most_likely_class_is_the_answer(monkeypatch):
    # Columns in another order than CLASSES, as the models return them
    answer = pd.DataFrame({"positive": [0.1, 0.7], "negative": [0.6, 0.1], "neutral": [0.3, 0.2]})
    monkeypatch.setattr(labels, "predict", lambda texts, name: answer)
    passages = pd.DataFrame({"text": ["a", "b"], "label": ["negative", "positive"]})
    result = compare_models(passages, names=("news",))
    assert result.loc["news", "negative"] == 1 and result.loc["news", "positive"] == 1


def test_saved_labels_are_complete():
    saved = load_labels()
    assert len(saved) == 500
    assert saved["excerpt_id"].is_unique
    assert saved["label"].isin(CLASSES).all()
    assert saved["labeled_by"].notna().all()
    assert saved["text"].str.len().gt(0).all()
    assert saved["year"].min() >= settings.STUDY_START
    assert set(saved["party"]) == set(settings.PARTIES)
