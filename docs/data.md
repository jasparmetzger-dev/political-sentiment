# Data

The source is the [DIP API](https://search.dip.bundestag.de/api/v1) of the Bundestag. State of December 2026:
3,165 protocols, of which 3,131 contain usable speeches, 438,584 in total.

## Tables

SQLite, defined in `db/migrations.py`. Dates are stored as `YYYY-MM-DD`.

**unfiltered_response**: the documents as the API returns them

| Column | Meaning |
|---|---|
| `id` | document id in DIP |
| `dokumentnummer` | term and session, e.g. `18/241` |
| `wahlperiode`, `datum` | term and date of the session |
| `aktualisiert` | last change in DIP |
| `payload` | the full JSON document |

**metadata**: one row per speech

| Column | Meaning |
|---|---|
| `excerpt_id` | `bt_id * 10000 + position in the protocol` |
| `parlamentsmitglied` | name as printed, with title and constituency |
| `party` | `CDU/CSU`, `SPD`, `FDP`, `GRUENE`, `LINKE` or `AfD` |
| `date` | date of the session |
| `bt_id` | document id in DIP |
| `sitzungs_id` | number of the session, starts again every term |
| `is_party_in_opposition` | 1 if the party was not in the federal government on that day |
| `offensiveness_score` | 0 to 100, still empty |

**text**: `excerpt_id` and the text of the speech

**poll**: one row per institute, day and party

| Column | Meaning |
|---|---|
| `institute` | name as in DAWUM |
| `date` | day of publication |
| `party` | as in `metadata` |
| `share` | percent |
| `respondents` | number of people asked, if published |
| `source` | `wahlrecht.de` or `dawum.de` |

## Polls

- From 18 January 2017: all federal polls from [DAWUM](https://dawum.de), license ODC-ODbL, the source has to be named.
- 1998 to 2016: Forsa, Emnid, Infratest dimap, Forschungsgruppe Wahlen and Allensbach from
  [wahlrecht.de](https://www.wahlrecht.de/umfragen/). The site states no open license, so do not republish these numbers without asking.
- Forsa publishes every week for the whole time, Emnid until 2023. 98 % of all weeks have at least one poll.
- For three institutes both sources were compared after 2017: 99.7 % of the numbers are the same.
- There are no polls before 1998 yet. The Politbarometer of GESIS goes back to 1977, but needs a registration.

## What counts as a speech

One uninterrupted turn of a speaker. When the chair or a question interrupts, the speaker's next words are a new row.
Many rows are therefore short: about 10 % have fewer than 100 characters.

Left out are

- the chair, interjections, the table of contents and the annex
- BSW, members without a group and representatives of the federal states
- civil servants (`Staatssekretär` without `Parl.`) and ministers without a party

## Parties

- The protocols do not separate CDU and CSU.
- `LINKE` includes the PDS, `GRUENE` includes Bündnis 90.
- Ministers are printed with their office instead of their party. The party is looked up by name in the other protocols,
  limited to the parties in government. About 40 cases are entered by hand in `ingestion/government.py`.
- The dates of the coalitions are entered by hand in the same file. The FDP counts as opposition from
  17 to 30 September 1982 and from 7 November 2024.

## Known gaps

- The API returns the text of another session for 18/20 and 21/81. Both are skipped.
- 19 documents have no usable text, 13 more contain no speech of a party. Those that were checked are very short sessions.
- About 0.25 % of the speeches still contain parts of interjections, 19 mention vote results, some with the list of names.
- Protocols until the 1990s were scanned. Names can contain errors (`Stückten` for `Stücklen`), and until the
  11th term mostly the last name is printed. Grouping by person needs more cleaning.

## Parsing again

`ingest_speeches` replaces the speeches of every document. An `offensiveness_score` is kept if name and text are unchanged.
