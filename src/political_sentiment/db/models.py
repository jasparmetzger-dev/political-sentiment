import datetime
from dataclasses import dataclass


@dataclass
class UnfilteredResponse:
    id: int
    dokumentnummer: str
    wahlperiode: int
    datum: datetime.date
    aktualisiert: str
    payload: str


@dataclass
class Metadata:
    excerpt_id: int
    parlamentsmitglied: str
    party: str
    date: datetime.date
    bt_id: int
    sitzungs_id: int
    is_party_in_opposition: bool
    offensiveness_score: int | None = None


@dataclass
class Text:
    excerpt_id: int
    text: str


@dataclass
class Poll:
    institute: str
    date: datetime.date
    party: str
    share: float
    respondents: int | None
    source: str
