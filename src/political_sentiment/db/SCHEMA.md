# The SQLite database has the following schema

Defined in `migrations.py`, dates are stored as `YYYY-MM-DD`.

1. table unfiltered_response (raw API documents)
    - id
    - dokumentnummer
    - wahlperiode
    - datum
    - aktualisiert
    - payload (full JSON document)

2. table metadata:
    - excerpt_id
    - parlamentsmitglied
    - party
    - date
    - bt_id
    - sitzungs_id
    - is_party_in_opposition
    - offensiveness_score (0-100, NULL = not scored yet)

3. table text
    - excerpt_id (references metadata)
    - text
