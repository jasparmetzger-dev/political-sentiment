# Infrastructure

Everything runs locally as Python scripts that are started by hand. The data is stored in one SQLite file, `data/political_sentiment.db`.

## Pipeline

Endpoint -> raw protocols in the database -> parser -> speeches in the database -> NLP model scores a sample -> evaluation in notebooks

Poll websites -> polls in the database -> evaluation in notebooks

The commands are in the [README](../README.md).
