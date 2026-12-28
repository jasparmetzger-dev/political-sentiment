"""
Federal election polls: wahlrecht.de until 2016, the DAWUM database (ODC-ODbL) from 2017
"""
import datetime
import logging
import re
import time
from urllib.parse import urljoin

import requests
from lxml import html

from political_sentiment.config import settings
from political_sentiment.db.connection import Database
from political_sentiment.db.migrations import migrate
from political_sentiment.db.models import Poll
from political_sentiment.ingestion.parse import normalize_party

logger = logging.getLogger(__name__)

DAWUM_URL = "https://api.dawum.de/"
WAHLRECHT_URL = "https://www.wahlrecht.de/umfragen/"
DAWUM_START = datetime.date(2017, 1, 18)  # first federal poll in DAWUM

# Page on wahlrecht.de -> name of the institute in DAWUM
WAHLRECHT_INSTITUTES = {
    "forsa": "Forsa",
    "emnid": "Verian (Emnid)",
    "dimap": "Infratest dimap",
    "politbarometer": "Forschungsgruppe Wahlen",
    "allensbach": "Allensbach",
}
_ARCHIVE = re.compile(r"/(?:politbarometer-)?(\d{4})\.htm$")
_DATE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})$")
_SHARE = re.compile(r"^(\d{1,2}(?:,\d)?) ?%$")


def parse_dawum(data: dict) -> list[Poll]:
    parliament = next(k for k, p in data["Parliaments"].items() if p["Shortcut"] == "Bundestag")
    parties = {k: normalize_party(p["Shortcut"]) for k, p in data["Parties"].items()}
    polls = []
    # Newest first, so the latest version stays if an institute has two polls on one day
    for survey in data["Surveys"].values():
        if survey["Parliament_ID"] != parliament:
            continue
        for key, share in survey["Results"].items():
            if parties[key] is not None:
                polls.append(Poll(
                    institute=data["Institutes"][survey["Institute_ID"]]["Name"],
                    date=datetime.date.fromisoformat(survey["Date"]),
                    party=parties[key],
                    share=float(share),
                    respondents=int(survey["Surveyed_Persons"]) or None,
                    source="dawum.de",
                ))
    return polls


def parse_wahlrecht(page: str, institute: str) -> list[Poll]:
    """
    Reads the table of one institute, without election results
    """
    [table] = html.fromstring(page).xpath('//table[contains(concat(" ", @class, " "), " wilko ")]')
    rows = [[" ".join(cell.text_content().split()) for cell in row.xpath("./td|./th")] for row in table.xpath(".//tr")]
    header = next(row for row in rows if "SPD" in row)
    parties = {i: party for i, name in enumerate(header) if (party := normalize_party(name))}
    size_column = header.index("Befragte") if "Befragte" in header else None

    polls = []
    for row in rows:
        date = _DATE.match(row[0]) if row else None
        if date is None or any("wahl" in cell.lower() for cell in row):
            continue
        day, month, year = (int(n) for n in date.groups())
        size = re.sub(r"\D", "", row[size_column]) if size_column and size_column < len(row) else ""
        for i, party in parties.items():
            share = _SHARE.match(row[i]) if i < len(row) else None
            if share:
                polls.append(Poll(
                    institute, datetime.date(year, month, day), party,
                    float(share[1].replace(",", ".")), int(size) if size else None, "wahlrecht.de",
                ))
    return polls


def archive_pages(page: str, url: str) -> list[str]:
    links = {urljoin(url, href) for href in html.fromstring(page).xpath("//a/@href")}
    stem = url.removesuffix(".htm") + "/"
    return sorted(link for link in links if link.startswith(stem) and _ARCHIVE.search(link))


def fetch_wahlrecht(pause: float = 1.0) -> list[Poll]:
    def get(url: str) -> str:
        time.sleep(pause)
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        response.encoding = "utf-8"
        return response.text

    polls = []
    for name, institute in WAHLRECHT_INSTITUTES.items():
        url = f"{WAHLRECHT_URL}{name}.htm"
        current = get(url)
        for page in [current, *(get(link) for link in archive_pages(current, url))]:
            polls += parse_wahlrecht(page, institute)
        logger.info("Fetched the polls of %s", institute)
    return [poll for poll in polls if poll.date < DAWUM_START]


def save_polls(db: Database, polls: list[Poll]) -> int:
    """
    Replaces all polls, the first one counts if there are several for the same day
    """
    with db.transaction() as conn:
        conn.execute("DELETE FROM poll")
        conn.executemany(
            "INSERT OR IGNORE INTO poll (institute, date, party, share, respondents, source)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            [(p.institute, p.date.isoformat(), p.party, p.share, p.respondents, p.source) for p in polls],
        )
        return conn.execute("SELECT count(*) FROM poll").fetchone()[0]


def ingest_polls(db: Database | None = None) -> int:
    db = db or Database()
    migrate(db)
    response = requests.get(DAWUM_URL, timeout=60)
    response.raise_for_status()
    count = save_polls(db, parse_dawum(response.json()) + fetch_wahlrecht())
    logger.info("Stored %s poll results", count)
    return count


if __name__ == "__main__":
    settings.configure_logging()
    ingest_polls()
