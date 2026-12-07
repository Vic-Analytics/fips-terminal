"""Load data/counties.csv and apply the blank-value rule.

Blank-value rule (stated on the methodology page and counted in the status bar):
    A county is scored only if it has a value for every factor in lib/factors.py.
    Counties missing any factor are left out of the ranking and counted here.
Every count shown on the website comes from this file's results, never typed in.
"""
from pathlib import Path

import pandas as pd

from lib.factors import FACTORS

# Path relative to this file, so it works on any computer and on Streamlit Cloud.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_counties():
    """Read the county table with GEOID as text (keeps the leading zero in 05007)."""
    df = pd.read_csv(DATA_DIR / "counties.csv", dtype={"GEOID": str})
    df["name"] = df["county"] + ", " + df["state"]          # e.g. "Benton County, AR"
    return df


def split_by_blanks(df):
    """Apply the blank-value rule.

    Returns (scored, excluded, blank_counts):
      scored        counties with every factor present (these get ranked)
      excluded      counties missing at least one factor, with a 'missing' column
                    naming the factors they lack
      blank_counts  {factor key: number of counties blank on that factor}
    """
    cols = [f["column"] for f in FACTORS]
    blank = df[cols].isna()
    complete = ~blank.any(axis=1)

    scored = df[complete].reset_index(drop=True)
    excluded = df[~complete].copy()
    excluded["missing"] = blank[~complete].apply(
        lambda row: ", ".join(f["label"] for f in FACTORS if row[f["column"]]), axis=1)
    blank_counts = {f["key"]: int(blank[f["column"]].sum()) for f in FACTORS}
    return scored, excluded.reset_index(drop=True), blank_counts
