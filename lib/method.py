"""Numbers for the "How this works" page (F5), all computed from the data and the engine.

Nothing on the methodology page is typed in: the counts of scored and excluded counties,
the blanks per factor and the worked example all come from the functions below, so the
page always agrees with the ranking. scripts/test_how_it_works.py checks them.
"""
import pandas as pd

from lib.factors import FACTORS
from lib.scoring import goodness


def coverage(df, scored, excluded, blank_counts):
    """How many counties are scored, how many are left out, and why."""
    by_reason = excluded["missing"].value_counts()
    pop_all = df["population_2024"].sum()
    return {
        "total": len(df),
        "scored": len(scored),
        "excluded": len(excluded),
        "blank_counts": blank_counts,
        # Counties left out only because the rent value is blank.
        "only_rent": int(by_reason.get("RENT", 0)),
        # Counties left out with RENT among their blanks (every one, as it turns out).
        "rent_among": int(excluded["missing"].str.contains("RENT").sum()),
        "pr": int((excluded["state"] == "PR").sum()),
        "ct": int((excluded["state"] == "CT").sum()),
        "pop_share": scored["population_2024"].sum() / pop_all * 100,
        "reasons": by_reason,
    }


def worked_example(table, scored, geoid, weights, temp):
    """Every step of one county's fit score, done by hand from the raw values.

    For each factor: the county's value, how many of the other scored counties it beats
    or ties, the percentile that gives, the weight, and weight x percentile. Each
    percentile is checked against the engine's percentile in `table`.
    Returns (rows as a DataFrame, the sum of the contributions, the engine's fit score)."""
    n = len(scored)
    pos = scored.index[scored["GEOID"] == geoid][0]
    engine = table.set_index("GEOID").loc[geoid]
    rows = []
    for f in FACTORS:
        good = goodness(scored[f["column"]], f["direction"], temp)
        beats_or_ties = int((good <= good.iloc[pos]).sum()) - 1      # minus the county itself
        pct = beats_or_ties / (n - 1) * 100
        assert abs(pct - engine[f"pct_{f['key']}"]) < 1e-9, f"percentile mismatch on {f['key']}"
        rows.append({"key": f["key"], "label": f["label"], "value": scored.loc[pos, f["column"]],
                     "beats_or_ties": beats_or_ties, "pct": pct, "weight": weights[f["key"]],
                     "contrib": weights[f["key"]] * pct})
    rows = pd.DataFrame(rows)
    return rows, rows["contrib"].sum(), float(engine["fit"])
