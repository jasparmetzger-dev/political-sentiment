# POLITICAL SENTIMENT

Does a party gain in the polls when it speaks more negatively in the Bundestag, especially in opposition?
The paper covers 1998 to 2026. This project collects the plenary protocols since 1976, splits them into speeches and measures their tone.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.

```sh
uv sync
```

## Pipeline

Run the steps in this order. All of them can be repeated safely.

| Step | Command | Result |
|---|---|---|
| 1. Download | `uv run python -m political_sentiment.ingestion.ingest_raw` | raw protocols in the database |
| 2. Parse | `uv run python -m political_sentiment.ingestion.ingest_speeches` | one row per speech, about 3 minutes |
| 3. Polls | `uv run python -m political_sentiment.ingestion.ingest_polls` | federal polls since 1998, about 2 minutes |
| 4. Score | `uv run python -m political_sentiment.eval.sentiment` | `data/sentiment_sample.csv.gz`, about 20 minutes without GPU |
| 5. Score by quarter | `uv run python -m political_sentiment.eval.sentiment panel` | `data/sentiment_panel.csv.gz`, over an hour without GPU, continues where it stopped |

Everything is stored in `data/`. The database needs about 3 GB and is not part of the repository.

## Notebooks

- `notebooks/01_exploration.ipynb`: number and length of speeches, who governed when, coverage per month (needs step 2)
- `notebooks/02_sentiment.ipynb`: tone per party, over time, in government and opposition (needs step 4)
- `notebooks/03_polls.ipynb`: polls, and tone against the change in the polls (needs steps 3 and 5)

## Tests

```sh
uv run pytest
```

The tests use small temporary databases and need neither the real data nor the internet.

## Documentation

- [docs/hypothesis.md](docs/hypothesis.md): the research question
- [docs/data.md](docs/data.md): where the data comes from, how it is parsed, what is missing
- [docs/sentiment.md](docs/sentiment.md): how tone is measured and what the scores cannot tell
- [docs/labeling.md](docs/labeling.md): rules for the 500 labeled passages and who labeled them
- [docs/infra.md](docs/infra.md): how the parts fit together
- [docs/meilensteinplan.pdf](docs/meilensteinplan.pdf): milestones
