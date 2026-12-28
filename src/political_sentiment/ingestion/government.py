"""
Who governed when, and the party of office holders the protocols only show with their title
"""
import datetime
from bisect import bisect_right

# (first day in office, governing parties), ascending
GOVERNMENTS: list[tuple[datetime.date, frozenset[str]]] = [
    (datetime.date(1969, 10, 22), frozenset({"SPD", "FDP"})),
    (datetime.date(1982, 9, 17), frozenset({"SPD"})),  # FDP ministers resigned
    (datetime.date(1982, 10, 1), frozenset({"CDU/CSU", "FDP"})),
    (datetime.date(1998, 10, 27), frozenset({"SPD", "GRUENE"})),
    (datetime.date(2005, 11, 22), frozenset({"CDU/CSU", "SPD"})),
    (datetime.date(2009, 10, 28), frozenset({"CDU/CSU", "FDP"})),
    (datetime.date(2013, 12, 17), frozenset({"CDU/CSU", "SPD"})),
    (datetime.date(2021, 12, 8), frozenset({"SPD", "GRUENE", "FDP"})),
    (datetime.date(2024, 11, 7), frozenset({"SPD", "GRUENE"})),  # FDP ministers dismissed
    (datetime.date(2025, 5, 6), frozenset({"CDU/CSU", "SPD"})),
]

_STARTS = [start for start, _ in GOVERNMENTS]


def governing_parties(date: datetime.date) -> frozenset[str]:
    index = bisect_right(_STARTS, date) - 1
    if index < 0:
        raise ValueError(f"No government known for {date}")
    return GOVERNMENTS[index][1]


def is_in_opposition(party: str, date: datetime.date) -> bool:
    return party not in governing_parties(date)


# (name key, start of the title, party) of those who were no member of parliament or have namesakes.
# Ministers without a party (Werner Müller, Christina Weiss, Wolfram Weimer) are left out on purpose.
OFFICE_HOLDERS: list[tuple[str, str, str]] = [
    ("alexander schweitzer", "Bundesminister", "SPD"),
    ("anne spiegel", "Bundesminister", "GRUENE"),
    ("arendt", "Bundesminister", "SPD"),
    ("bertram wieczorek", "Parl", "CDU/CSU"),
    ("bodo hombach", "Bundesminister", "SPD"),
    ("boris pistorius", "Bundesminister", "SPD"),
    ("christine bergmann", "Bundesminister", "SPD"),
    ("eichel", "Bundesminister", "SPD"),
    ("fischer", "Bundesminister", "GRUENE"),
    ("franziska giffey", "Bundesminister", "SPD"),
    ("grüner", "Parl", "FDP"),
    ("gscheidle", "Bundesminister", "SPD"),
    ("heiko maas", "Bundesminister", "SPD"),
    ("johanna wanka", "Bundesminister", "CDU/CSU"),
    ("jörg kukies", "Bundesminister", "SPD"),
    ("jürgen echternach", "Parl", "CDU/CSU"),
    ("karin prien", "Bundesminister", "CDU/CSU"),
    ("karl-heinz funke", "Bundesminister", "SPD"),
    ("karsten wildberger", "Bundesminister", "CDU/CSU"),
    ("kinkel", "Bundesminister", "FDP"),
    ("klara geywitz", "Bundesminister", "SPD"),
    ("lehr", "Bundesminister", "CDU/CSU"),
    ("logemann", "Parl", "FDP"),
    ("lutz stavenhagen", "Staatsminister", "CDU/CSU"),
    ("manfred stolpe", "Bundesminister", "SPD"),
    ("manuela schwesig", "Bundesminister", "SPD"),
    ("michael naumann", "Staatsminister", "SPD"),
    ("nick", "Parl", "GRUENE"),
    ("julian nida-rümelin", "Staatsminister", "SPD"),
    ("ortleb", "Bundesminister", "FDP"),
    ("oskar lafontaine", "Bundesminister", "SPD"),
    ("philipp rösler", "Bundesminister", "FDP"),
    ("ravens", "Bundesminister", "SPD"),
    ("reem alabali radovan", "Bundesminister", "SPD"),
    ("reinhard klimmt", "Bundesminister", "SPD"),
    ("rohde", "Bundesminister", "SPD"),
    ("schmidt", "Bundeskanzler", "SPD"),
    ("schmidt", "Parl", "SPD"),
    ("stefanie hubig", "Bundesminister", "SPD"),
    ("töpfer", "Bundesminister", "CDU/CSU"),
    ("wolfgang clement", "Bundesminister", "SPD"),
    ("wolfgang schmidt", "Bundesminister", "SPD"),
]
