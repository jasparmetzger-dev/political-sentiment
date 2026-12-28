"""
Passages with labels to test the sentiment models. The rules are in docs/labeling.md.

python -m political_sentiment.eval.labels    compare the models with the labels
"""
from pathlib import Path

import pandas as pd

from political_sentiment.config import settings
from political_sentiment.eval.sentiment import excerpt, load_metadata, load_texts, predict, sample_speeches

LABELS_PATH = settings.ROOT_DIR.parents[1] / "labels" / "passages.csv"
CLASSES = ["negative", "neutral", "positive"]
SEED = 500  # not the seed of the scored samples


def draw_passages(count: int = 500) -> pd.DataFrame:
    """
    Random passages since 1998, balanced over parties and years, in random order
    """
    speeches = load_metadata()
    speeches = speeches[speeches["year"] >= settings.STUDY_START]
    pool = sample_speeches(speeches, per_cell=10, seed=SEED, by=("party", "year"))
    passages = pool.sample(count, random_state=SEED).reset_index(drop=True)
    texts = load_texts(passages["excerpt_id"].tolist())
    passages["text"] = [excerpt(text, key) for key, text in texts.items()]
    return passages[["excerpt_id", "party", "year", "is_party_in_opposition", "text"]]


def load_labels(path: Path = LABELS_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def macro_f1(truth: pd.Series, predicted: pd.Series, classes: list[str] = CLASSES) -> pd.Series:
    """
    F1 of every class and their mean
    """
    scores = {}
    for name in classes:
        hits = ((truth == name) & (predicted == name)).sum()
        total = (truth == name).sum() + (predicted == name).sum()
        scores[name] = 2 * hits / total if total else 0.0
    return pd.Series(scores | {"macro": sum(scores.values()) / len(classes)})


def compare_models(labels: pd.DataFrame, names: tuple[str, ...] = ("news", "general")) -> pd.DataFrame:
    """
    F1 of every model, the most likely class counts as its answer
    """
    scores = {name: macro_f1(labels["label"], predict(labels["text"].tolist(), name)[CLASSES].idxmax(axis=1)) for name in names}
    return pd.DataFrame(scores).T


if __name__ == "__main__":
    print(compare_models(load_labels()).round(2).to_string())
