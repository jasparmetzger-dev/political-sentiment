"""
Shared look of all figures
"""
import datetime

import matplotlib.pyplot as plt
import pandas as pd

from political_sentiment.ingestion.government import GOVERNMENTS

# The colors these parties use themselves. Not all are safe for color blindness, so label every line.
PARTY_COLORS = {
    "CDU/CSU": "#2b2b2b",
    "SPD": "#d6262e",
    "GRUENE": "#2e8b3d",
    "FDP": "#d99a00",
    "LINKE": "#b03a8c",
    "AfD": "#2a8fd6",
}
PARTY_NAMES = {"GRUENE": "Grüne", "LINKE": "Linke/PDS"}
GOVERNMENT, OPPOSITION = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def party_name(party: str) -> str:
    return PARTY_NAMES.get(party, party)


def use_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 110,
        "figure.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": MUTED,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "axes.titlelocation": "left",
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelcolor": MUTED,
        "grid.color": GRID,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "ytick.left": False,
        "lines.linewidth": 2,
        "legend.frameon": False,
    })


def government_spans(party: str, end: datetime.date) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """
    The periods in which the party governed, to shade them in a plot
    """
    starts = [start for start, _ in GOVERNMENTS] + [end]
    spans: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for (start, parties), stop in zip(GOVERNMENTS, starts[1:]):
        if party not in parties or start >= end:
            continue
        if spans and spans[-1][1] == pd.Timestamp(start):
            spans[-1] = (spans[-1][0], pd.Timestamp(stop))
        else:
            spans.append((pd.Timestamp(start), pd.Timestamp(stop)))
    return spans
