import pandas as pd

from political_sentiment.db.connection import Database

# The institutes with polls for the whole time since 1998, so that the mix does not change
CORE_INSTITUTES = [
    "Forsa", "Verian (Emnid)", "Infratest dimap", "Forschungsgruppe Wahlen", "Allensbach",
]


def load_polls(db: Database | None = None) -> pd.DataFrame:
    with (db or Database()).transaction() as conn:
        return pd.read_sql("SELECT * FROM poll ORDER BY date", conn, parse_dates=["date"])


def average_polls(polls: pd.DataFrame, freq: str, institutes: list[str] | None = None) -> pd.DataFrame:
    """
    Share per period (rows) and party (columns). Every institute counts the same, however often it asks.
    freq is "W", "M" or "Q".
    """
    chosen = polls[polls["institute"].isin(institutes or CORE_INSTITUTES)]
    period = chosen["date"].dt.to_period(freq).rename("period")
    per_institute = chosen.groupby([period, "party", "institute"])["share"].mean()
    table = per_institute.groupby(["period", "party"]).mean().unstack("party")
    return table.reindex(pd.period_range(table.index.min(), table.index.max(), freq=table.index.freq))
