import datetime
import logging
import re
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass

from political_sentiment.ingestion.government import (
    OFFICE_HOLDERS,
    governing_parties,
    is_in_opposition,
)
from political_sentiment.ingestion.models import (
    Metadata,
    Speaker,
    Speech,
    validate_speech,
)

logger = logging.getLogger(__name__)

# Speech ids are bt_id * SPEECHES_PER_DOCUMENT + position, so parsing again gives the same ids
SPEECHES_PER_DOCUMENT = 10_000

STATES = (
    "Baden-Württemberg|Bayern|Berlin|Brandenburg|Bremen|Hamburg|Hessen|Mecklenburg-Vorpommern|"
    "Niedersachsen|Nordrhein-Westfalen|Rheinland-Pfalz|Saarland|Sachsen-Anhalt|Sachsen|"
    "Schleswig-Holstein|Thüringen"
)

# --- Session boundaries -------------------------------------------------------------------

_BEGIN = re.compile(r"Beginn ?: ?\d{1,2}(?:[.:] ?\d{2})? ?Uhr")
_END = re.compile(r"\(\s*Schlu(?:ß|ss|B)\b[^()]{0,40}?\d{1,2}[.:]\s?\d{2}\s*Uhr[^()]{0,20}\)")
# Preliminary protocols have no closing time
_ANNEX = re.compile(r"^\s*(?:Anlagen zum Stenogra(?:ph|f)ischen Bericht|Anlage 1)\s*$", re.M)
_TITLE = re.compile(r"Plenarprotokoll\s*(\d+)\s*/\s*(\d+)")

# --- Speaker headers ----------------------------------------------------------------------

_UPPER = "A-ZÀ-ÖØ-ÞŞĐČĆİŻŚŠŽŁ"
_WORD = rf"(?:[{_UPPER}][\w.'’`-]*|von|vom|van|der|den|dem|de|dos|in|zu|zur|zum|und|di|da|del|la|el|al|h\.|c\.|mult\.|e\.)"
_NAME = rf"{_WORD}(?:[ ]{{1,3}}(?:-[ ]?)?{_WORD}){{0,7}}"

_CHAIR = re.compile(
    rf"(?:Alters|Vize|Bundestagsvize)?[Pp]räsident(?:in)?[ ]{{1,3}}(?P<name>{_NAME})[ ]?:"
)
_PARTY = r"CDU/\s?CSU|SPD|F\.?D\.?P\.?|GRÜNE|PDS|AfD|DIE LINKE|Die Linke|BÜNDNIS 90/\s?DIE GRÜNEN"
# "(von der SPD mit Beifall begrüßt)"
_REMARK = r"(?:\s{0,3}\((?:vo[nm]|mit|Gebärden)(?:[^()]|\([^()]*\)){0,200}\))?"
_MEMBER = re.compile(
    rf"^[ \t]*(?P<name>{_NAME})\s{{0,3}}"
    r"(?P<place>(?:\([^()\n:]{2,40}\)\s{0,3})?)"
    r"\((?P<party>[^()\[\]:]{2,45})\)"
    rf"{_REMARK}"
    r"(?:,\s?[^:.\n]{3,60}(?:\n[^:.\n]{3,60})?)?[ \t]*:",  # e.g. ", Berichterstatter"
    re.M,
)
# OCR noise in the name, or a header glued to the sentence before it
_LOOSE_MEMBER = re.compile(
    rf"(?:^[^\w\n]{{0,3}}|(?<=[.?!)\d])[ ]?)(?P<name>[{_UPPER}][^\n()\[\]:]{{1,50}}?)[:\"' ]{{0,3}}"
    rf"(?P<place>(?:\([^()\n:]{{2,40}}\)\s{{0,3}})?)[\"' ]?\((?P<party>{_PARTY})\){_REMARK}[ ,]*:",
    re.M,
)
_ANY_MEMBER = re.compile(rf"\((?:{_PARTY})\)\s*:")
_OFFICE = re.compile(
    rf"^[ \t]*(?P<name>{_NAME})(?:[ ]?\([^()\n:]{{2,40}}\))?[ ]?,\s{{0,3}}"
    r"(?P<office>(?:Parl(?:\.|amentarische[rn]?)|Bundes|Staats|Minister|Senator|Justiz|Finanz|Innen|"
    r"Wehrbeauftragte|Beauftragte|Erster? |Regierende|Bürgermeister|Präsident)[^:!?;„“\[\]]{0,220}?)[ \t]*:",
    re.M,
)
# Plain "Staatssekretär" is a civil servant, not a politician of a party
_FEDERAL_OFFICE = re.compile(r"Bundesminister|Bundeskanzler|Parl|Staatsminister")
_STATE = re.compile(rf"\b(?:{STATES})\b|Senat|Landes|Freistaat")
_NOT_AN_OFFICE = re.compile(
    r"\b(?:hat|hatte|haben|ist|sind|war|wird|sagt|sagte|ich|Sie|wir|nicht|schreibt|erklärt|erklärte)\b"
)
_NOT_A_NAME = re.compile(
    r"^(?:Herrn?|Frage|Fragen|Abg|Abgeordnete[rn]?|Kollegen?|Kollegin|Antrag|Zuruf|Beifall|Anlage|Antwort|Zusatzfrage)\b"
)
_OTHER_AFFILIATION = re.compile(rf"(?:frak.{{0,6}}los|BSW|{STATES})", re.I)

# --- Text that nobody said at the lectern -------------------------------------------------

_INTERJECTION_WORDS = (
    r"Beifall|Zuruf|Lachen|Heiterkeit|Widerspruch|Unruhe|Zustimmung|Zwischenruf|Gegenruf|Glocke|"
    r"Unterbrechung|Sehr richtig|Hört|Anhaltend|Lebhaft|Lebhafte[rs]?|Abg\."
)
# A bracket that fills whole lines. Followed by a colon it is the end of a wrapped header.
_BLOCK = re.compile(r"^[ \t]*\((?:[^()]|\([^()]*\)){1,3000}\)[ \t.]*$", re.M)
_INLINE = re.compile(rf"\((?:{_INTERJECTION_WORDS})(?:[^()]|\([^()]*\)){{0,1500}}\)")
_QUOTED_MEMBER = re.compile(rf"\([^()\[\]]{{0,300}}\[(?:{_PARTY})\](?:[^()]|\([^()]*\)){{0,1500}}\)")
_UNCLOSED = re.compile(rf"^[ \t]*\((?:{_INTERJECTION_WORDS})[^()\n]*$", re.M)
_FURNITURE = re.compile(
    r"^[ \t]*(?:\d{3,5}(?:[ \t]*\*?\)?)?|\([ABCD]\)|"
    r"(?:\d{3,5}\s*)?Deutscher Bundestag\s*[—–-]\s*\d+\.\s*Wahlperiode[^\n]*)[ \t]*$",
    re.M,
)


@dataclass
class Turn:
    """Everything one person says until somebody else gets the word"""
    name: str
    party: str | None     # None = not printed, resolved from the office
    office: str | None
    content: str


def normalize_text(text: str) -> str:
    return (
        text.replace("\xa0", " ")
        .replace("\xad", "")
        .replace("\x96", "–")
        .replace("\r", "")
        .replace("\t", " ")
        .replace(" (Univ Kyiv)", "")
    )


def normalize_party(raw: str) -> str | None:
    """
    Maps the many spellings (OCR errors, old names) to settings.PARTIES, None if it is no known party
    """
    party = re.sub(r"[^A-ZÄÖÜ]", "", raw.upper().replace("GRUPPE DER", ""))
    if party in ("CDUCSU", "CSUCSU", "CDUCDU", "CSUCDU", "CDU", "CSU", "CDUCSUCSU", "CDUCSV"):
        return "CDU/CSU"
    if party in ("SPD", "SDP", "SPO"):
        return "SPD"
    if party in ("FDP", "FPD"):
        return "FDP"
    if party == "AFD":
        return "AfD"
    if party.startswith(("GRÜNE", "DIEGRÜNE", "BÜNDNIS")) or party.endswith("DIEGRÜNEN"):
        return "GRUENE"
    if party.startswith("PDS") or party in ("LINKE", "DIELINKE", "LINKEN", "DIELINKEN", "LINKELISTE"):
        return "LINKE"
    return None


# "Zweite Zusatzfrage.Günther Nolting"
_GLUED_SENTENCE = re.compile(rf"^.*(?:[a-zäöüß]{{2}}|GRÜNEN)(?<!Prof)[.?!](?=[{_UPPER}])")
_SPLIT_NAME = re.compile(
    r"(?<=[a-zäöüß]) (?!(?:von|vom|van|der|den|dem|de|dos|zu|zur|zum|und|di|da|del|la|el|al|in der)\b)(?=[a-zäöüß])"
)


def normalize_name(raw: str) -> str:
    name = re.sub(r"\s+", " ", raw)
    name = _GLUED_SENTENCE.sub("", name).strip(" .,'\"")
    name = re.sub(r" ?- ?", "-", name)  # "Schmitt -Vockenhausen"
    name = _SPLIT_NAME.sub("", name)    # "Mü ller"
    return re.sub(r"^Frau ", "", name)


def name_key(name: str) -> str:
    """
    The name without titles and constituency, to match one person across spellings
    """
    name = re.sub(r"\([^)]*\)", "", normalize_name(name))
    name = re.sub(r"\b(?:Dr|Prof|Ing|Dipl|h|c|e|mult|jur|rer|pol|phil|med|habil)\.|-Ing\b\.?", " ", name)
    name = re.sub(r"\b(?:Dr|Prof|Professor|Frau)\b", " ", name)
    return " ".join(name.replace(".", ". ").split()).strip(" -").lower()


def session_text(text: str) -> str:
    """
    The spoken part, without table of contents and annex
    """
    begin = _BEGIN.search(text)
    chair = _CHAIR.search(text, begin.end() if begin else 0)
    if chair is None:
        return ""
    end = _END.search(text, chair.start()) or _ANNEX.search(text, chair.start())
    return text[chair.start():end.start() if end else len(text)]


def _remove_interjections(text: str) -> str:
    text = _FURNITURE.sub("", text)
    text = _BLOCK.sub("", text)
    text = _INLINE.sub(" ", text)
    text = _QUOTED_MEMBER.sub(" ", text)
    return _UNCLOSED.sub("", text)


def clean_content(text: str, speaker: str = "") -> str:
    if speaker:
        # Running page header, often glued to the text: "Volker KauderDas ist"
        text = re.sub(rf"^[ ]*{re.escape(speaker)}(?=\s*$|[{_UPPER}a-zäöü„–])", "", text, flags=re.M)
    text = re.sub(r"[ ]+$", "", text, flags=re.M)
    text = re.sub(r"(?<=\w)\n-\n(?=[a-zäöüß])", "", text)
    text = re.sub(r"(?<=\w)-\n(?=(?:und|oder|bzw|sowie|wie|bis|als|noch)\b)", "- ", text)
    text = re.sub(r"(?<=[a-zäöüß])-\n(?=[a-zäöüß])", "", text)
    text = re.sub(rf"(?<=\w)-\n(?=[{_UPPER}])", "-", text)
    return re.sub(r"\s+", " ", text).strip()


Header = tuple[int, int, str | None, str | None, str | None]


def _without_overlaps(*groups: list[Header]) -> list[Header]:
    """
    Merges headers sorted by position, on overlap the earlier group and then the earlier start wins
    """
    headers: list[Header] = []
    for group in groups:
        for header in sorted(group, key=lambda h: h[:2]):
            i = bisect_left(headers, header[0], key=lambda h: h[0])
            after_previous = i == 0 or headers[i - 1][1] <= header[0]
            before_next = i == len(headers) or header[1] <= headers[i][0]
            if after_previous and before_next:
                headers.insert(i, header)
    return headers


def _headers(text: str) -> list[Header]:
    """
    (start, end, name, party, office) of every header, name is None if the turn is not wanted
    """
    found = []
    for m in _CHAIR.finditer(text):
        found.append((m.start(), m.end(), None, None, None))
    for m in _MEMBER.finditer(text):
        party = normalize_party(m["party"])
        if party is None and not _OTHER_AFFILIATION.search(m["party"]):
            continue
        if party is None or _NOT_A_NAME.match(m["name"]):
            found.append((m.start(), m.end(), None, None, None))
        else:
            name = normalize_name(f"{m['name']} {m['place']}")
            found.append((m.start(), m.end(), name, party, None))
    for m in _OFFICE.finditer(text):
        if _NOT_AN_OFFICE.search(m["office"]) or _NOT_A_NAME.match(m["name"]):
            continue
        office = re.sub(r"\s+", " ", m["office"]).strip()
        found.append((m.start(), m.end(), normalize_name(m["name"]), None, office))
    headers = _without_overlaps(found)

    loose = []
    for m in _LOOSE_MEMBER.finditer(text):
        glued = _GLUED_SENTENCE.match(m["name"])
        start = m.start("name") + (glued.end() if glued else 0)
        raw_name = text[start:m.end("name")]
        if _NOT_A_NAME.match(raw_name) or len(raw_name.split()) > 8:
            continue
        name = normalize_name(f"{raw_name} {m['place']}")
        loose.append((start, m.end(), name, normalize_party(m["party"]), None))
    headers = _without_overlaps(headers, loose)

    # Whoever this is, it is not the previous speaker anymore
    unknown = [(m.start(), m.end(), None, None, None) for m in _ANY_MEMBER.finditer(text)]
    return _without_overlaps(headers, unknown)


def split_turns(text: str) -> Iterator[Turn]:
    """
    Splits a normalized protocol into turns, leaving out the chair and speakers without a party
    """
    text = _remove_interjections(session_text(text))
    headers = _headers(text)
    ends = [h[0] for h in headers[1:]] + [len(text)]
    for (_, start, name, party, office), end in zip(headers, ends):
        if name is None:
            continue
        content = clean_content(text[start:end], re.sub(r" \(.*", "", name))
        if content:
            yield Turn(name, party, office, content)


class PartyDirectory:
    """
    Party of every member as printed next to the name, used for ministers and state secretaries
    """
    def __init__(self) -> None:
        self._by_term: dict[tuple[int, str], Counter[str]] = defaultdict(Counter)
        self._by_name: dict[str, Counter[str]] = defaultdict(Counter)

    def add(self, wahlperiode: int, key: str, party: str, count: int = 1) -> None:
        self._by_term[wahlperiode, key][party] += count
        self._by_name[key][party] += count

    def resolve(self, name: str, office: str, wahlperiode: int, date: datetime.date) -> str | None:
        """
        The party of a member of the federal government, None if it is unknown or ambiguous
        """
        key = name_key(name)
        for holder, title, party in OFFICE_HOLDERS:
            if key == holder and office.startswith(title) and party in governing_parties(date):
                return party
        for counts in (self._by_term.get((wahlperiode, key)), self._by_name.get(key)):
            in_government = {p: n for p, n in (counts or {}).items() if p in governing_parties(date)}
            if in_government:
                party, count = max(in_government.items(), key=lambda item: item[1])
                # The rest is OCR noise or a namesake
                return party if count >= 0.9 * sum(in_government.values()) else None
        return None


_PRINTED_PARTY = re.compile(rf"[(\[](?P<party>{_PARTY})[)\]]\s?:")
_NAME_AT_END = re.compile(rf"(?<!\w)(?P<name>{_NAME})\s{{0,2}}(?:[(\[][^()\[\]\n:]{{2,40}}[)\]]\s{{0,2}})?$")


def printed_parties(text: str) -> Counter[tuple[str, str]]:
    """
    Counts every (name key, party) in headers and interjections of a normalized protocol
    """
    found: Counter[tuple[str, str]] = Counter()
    for m in _PRINTED_PARTY.finditer(text):
        name = _NAME_AT_END.search(text[max(0, m.start() - 100):m.start()])
        if name:
            found[name_key(name["name"]), normalize_party(m["party"])] += 1
    return found


def has_wrong_text(doc: dict) -> bool:
    """
    The API serves some documents with the text of another session
    """
    title = _TITLE.search(doc["text"][:3000])
    if title is None:
        return False
    wahlperiode, session = (int(n) for n in doc["dokumentnummer"].split("/"))
    # OCR can cut the number off: 8/1 for 8/123
    return int(title[1]) != wahlperiode or not str(session).startswith(str(int(title[2])))


def parse_document(doc: dict, directory: PartyDirectory) -> list[Speech]:
    """
    Extracts all valid speeches of one raw API document
    """
    if not doc.get("text"):
        logger.info("Document %s (%s) has no text", doc["id"], doc["dokumentnummer"])
        return []
    if has_wrong_text(doc):
        logger.warning("Document %s (%s) contains another session", doc["id"], doc["dokumentnummer"])
        return []

    bt_id = int(doc["id"])
    date = datetime.date.fromisoformat(doc["datum"])
    session = int(doc["dokumentnummer"].split("/")[1])
    unresolved: Counter[str] = Counter()
    speeches: list[Speech] = []

    for turn in split_turns(normalize_text(doc["text"])):
        party = turn.party
        if party is None:
            if not _FEDERAL_OFFICE.match(turn.office) or _STATE.search(turn.office):
                continue
            party = directory.resolve(turn.name, turn.office, doc["wahlperiode"], date)
            if party is None:
                unresolved[f"{turn.name}, {turn.office}"] += 1
                continue
        speech = Speech(
            speaker=Speaker(turn.name, party),
            id=bt_id * SPEECHES_PER_DOCUMENT + len(speeches) + 1,
            content=turn.content,
            metadata=Metadata(is_in_opposition(party, date), session, bt_id),
            date=date,
        )
        if validate_speech(speech):
            speeches.append(speech)

    if len(speeches) >= SPEECHES_PER_DOCUMENT:
        raise ValueError(f"Document {bt_id} has too many speeches for unique ids")
    for speaker, count in unresolved.items():
        logger.debug("No party for %s in document %s (%s speeches)", speaker, bt_id, count)
    return speeches
