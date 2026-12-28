"""
Scores a balanced sample of speeches with pretrained German BERT models
"""
import hashlib
import logging
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from political_sentiment.config import settings
from political_sentiment.db.connection import Database

logger = logging.getLogger(__name__)

SCORES_PATH = settings.DB_PATH.parent / "sentiment_sample.csv.gz"
PANEL_PATH = settings.DB_PATH.parent / "sentiment_panel.csv.gz"
PANEL_START = 1998  # first weekly polls

# Name -> (model, pinned revision)
MODELS = {
    "news": ("mdraw/german-news-sentiment-bert", "6e3e756d9242be48e27f6233a6c1e557726c1bfa"),
    "general": ("oliverguhr/german-sentiment-bert", "b1177ff59e305c966836ba2825d3dc2efc53f125"),
    "offense": (
        "deepset/bert-base-german-cased-hatespeech-GermEval18Coarse",
        "70e4821931a8a685d83bc0e8bd8877157bdb3883",
    ),
}

MIN_SPEECH_LENGTH = 500  # characters, shorter turns are mostly procedure
EXCERPT_LENGTH = 400     # characters, about 60 words

_DIGITS = dict(zip("0123456789", "null eins zwei drei vier fünf sechs sieben acht neun".split()))


def load_metadata(db: Database | None = None) -> pd.DataFrame:
    """
    One row per speech with its length, without the text
    """
    with (db or Database()).transaction() as conn:
        speeches = pd.read_sql(
            "SELECT m.*, length(t.text) AS length FROM metadata m JOIN text t USING (excerpt_id)",
            conn,
            parse_dates=["date"],
        )
    speeches["year"] = speeches["date"].dt.year
    speeches["is_party_in_opposition"] = speeches["is_party_in_opposition"].astype(bool)
    return speeches


def sample_speeches(
    speeches: pd.DataFrame,
    per_cell: int,
    seed: int = 0,
    by: tuple[str, ...] = ("party", "year", "is_party_in_opposition"),
) -> pd.DataFrame:
    """
    Up to per_cell speeches of every cell, so that small parties count too
    """
    long_enough = speeches[speeches["length"] >= MIN_SPEECH_LENGTH]
    shuffled = long_enough.sample(frac=1, random_state=seed)
    cells = shuffled.groupby(list(by), sort=False)
    return shuffled[cells.cumcount() < per_cell].sort_values("excerpt_id")


def load_texts(ids: list[int], db: Database | None = None) -> pd.Series:
    texts: dict[int, str] = {}
    with (db or Database()).transaction() as conn:
        for start in range(0, len(ids), 500):
            batch = [int(i) for i in ids[start:start + 500]]
            marks = ", ".join("?" * len(batch))
            texts.update(conn.execute(
                f"SELECT excerpt_id, text FROM text WHERE excerpt_id IN ({marks})", batch
            ))
    return pd.Series([texts[i] for i in ids], index=ids, name="text")


def excerpt(text: str, key: int, length: int = EXCERPT_LENGTH) -> str:
    """
    Whole sentences from a random place in the speech, always the same place for the same key
    """
    sentences = re.split(r"(?<=[a-zäöüß\"“)][.!?]) (?=[A-ZÄÖÜ„–—])", text)
    ends = np.cumsum([len(s) + 1 for s in sentences])
    last_start = int(np.searchsorted(ends, max(ends[-1] - length, 0)))
    digest = int.from_bytes(hashlib.sha256(str(key).encode()).digest()[:8], "big")
    start = digest % (last_start + 1)
    chosen = ""
    for sentence in sentences[start:]:
        if chosen and len(chosen) + len(sentence) > length:
            break
        chosen = f"{chosen} {sentence}".strip()
    return chosen[:2 * length]


def clean_for_sentiment(text: str) -> str:
    """
    Same preprocessing as in the training of german-sentiment-bert
    """
    text = "".join(f" {_DIGITS[c]}" if c in _DIGITS else c for c in text)
    return " ".join(re.sub(r"[^A-Za-züöäÖÜÄß ]", "", text).split()).lower()


def predict(texts: list[str], name: str, batch_size: int = 32) -> pd.DataFrame:
    """
    Probability of every class, one column per label
    """
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    model_id, revision = MODELS[name]
    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
    model = AutoModelForSequenceClassification.from_pretrained(model_id, revision=revision).eval()
    if name != "offense":
        texts = [clean_for_sentiment(t) for t in texts]

    result = np.zeros((len(texts), model.config.num_labels))
    order = np.argsort([len(t) for t in texts])  # similar lengths together, less padding
    with torch.inference_mode():
        for start in range(0, len(texts), batch_size):
            index = order[start:start + batch_size]
            inputs = tokenizer(
                [texts[i] for i in index], padding=True, truncation=True, max_length=256, return_tensors="pt"
            )
            result[index] = model(**inputs).logits.softmax(-1).numpy()
            if start // batch_size % 50 == 0:
                logger.info("%s: %s of %s", name, start, len(texts))
    labels = [model.config.id2label[i].lower() for i in range(model.config.num_labels)]
    return pd.DataFrame(result, columns=labels)


def score_sample(per_cell: int = 25, comparison: int = 200) -> pd.DataFrame:
    """
    Scores the sample with the news model, and a few speeches with all models to compare them
    """
    sample = sample_speeches(load_metadata(), per_cell).reset_index(drop=True)
    texts = load_texts(sample["excerpt_id"].tolist())
    sample["excerpt"] = [excerpt(text, key) for key, text in texts.items()]

    logger.info("Scoring %s speeches", len(sample))
    sample = sample.join(predict(sample["excerpt"].tolist(), "news"))
    sample["tone"] = sample["positive"] - sample["negative"]

    compared = sample.sample(min(comparison, len(sample)), random_state=0)
    for name in ("general", "offense"):
        scores = predict(compared["excerpt"].tolist(), name).set_index(compared.index)
        sample = sample.join(scores.add_prefix(f"{name}_"))
    return sample


def score_panel(per_cell: int = 25, chunk: int = 1000, path: Path = PANEL_PATH) -> None:
    """
    Scores speeches of every party and quarter to compare them with polls.
    Saves after every chunk and skips what is already there.
    """
    speeches = load_metadata()
    speeches = speeches[speeches["year"] >= PANEL_START].copy()
    speeches["quarter"] = speeches["date"].dt.to_period("Q").astype(str)
    panel = sample_speeches(speeches, per_cell, by=("party", "quarter")).sample(frac=1, random_state=0)

    done = load_scores(path) if path.exists() else pd.DataFrame()
    if len(done):
        panel = panel[~panel["excerpt_id"].isin(done["excerpt_id"])]
    for start in range(0, len(panel), chunk):
        part = panel.iloc[start:start + chunk].reset_index(drop=True)
        texts = load_texts(part["excerpt_id"].tolist())
        part["excerpt"] = [excerpt(text, key) for key, text in texts.items()]
        part = part.join(predict(part["excerpt"].tolist(), "news"))
        part["tone"] = part["positive"] - part["negative"]
        done = pd.concat([done, part], ignore_index=True)
        save_scores(done, path)
        logger.info("Panel: %s of %s new speeches", start + len(part), len(panel))


def save_scores(scores: pd.DataFrame, path: Path = SCORES_PATH) -> None:
    scores.to_csv(path, index=False)


def load_scores(path: Path = SCORES_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["date"])


if __name__ == "__main__":
    settings.configure_logging()
    if "panel" in sys.argv[1:]:
        score_panel()
    else:
        save_scores(score_sample())
