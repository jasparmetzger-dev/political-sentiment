import logging
import datetime
from dataclasses import dataclass

from political_sentiment.config import settings

logger = logging.getLogger(__name__)

@dataclass
class Speaker:
    name: str
    party: str

@dataclass
class Metadata:
    is_party_in_opposition: bool
    sitzungs_id: int
    BT_id: int

@dataclass
class Speech:
    speaker: Speaker
    id: int
    content: str
    metadata: Metadata
    date: datetime.date
    offensiveness_score: int | None = None # None = not scored yet

def validate_speech(s: Speech) -> bool:
    if not validate_speaker(s.speaker):
        return False
    if not validate_metadata(s.metadata):
        return False

    if s.id <= 0:
        logger.warning("Invalid speech: %s has invalid id %s", s, s.id)
        return False

    if s.content.strip() == "":
        logger.warning("Invalid speech: %s has empty content", s)
        return False
    if s.date.year < settings.START_YEAR:
        logger.warning("Invalid speech: %s has date %s, while START_YEAR is %s",
                       s, s.date, settings.START_YEAR)
        return False
    return True

def validate_speaker(s: Speaker) -> bool:
    if s.name.strip() == "":
        logger.warning("Invalid speaker: Empty name for speaker %s", s)
        return False

    if s.party not in settings.PARTIES:
        logger.warning("Invalid speaker: %s has invalid party %s", s, s.party)
        return False
    return True

def validate_metadata(m: Metadata) -> bool:
    if (not m.BT_id) or (not m.sitzungs_id):
        logger.warning("Invalid metadata: Invalid external ids in %s", m)
        return False
    return True
