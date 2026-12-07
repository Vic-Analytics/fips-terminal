"""The fit-score engine. The "How this works" page describes exactly these steps.

Step 1  Points -> weights.
        weight of a factor = its points / total points allocated.
        The weights add up to 1 (100%). If the visitor allocated 0 points in total,
        every factor gets the same weight, 1 / number of factors.

Step 2  Values -> percentile scores (0 to 100), one per factor, among the scored counties.
        First each value is turned into a "goodness" number where bigger is better:
            higher-is-better  goodness = value
            lower-is-better   goodness = -value                  (inverted)
            closer-is-better  goodness = -|value - preference|   (distance from preference)
        percentile = share of the OTHER scored counties that this county is at least as
        good as, times 100. Ties count as "at least as good". So the best county scores
        100, a county that beats nobody scores 0, and tied counties share one score.
        Formula: (number of other counties with goodness <= this county's) / (n - 1) x 100

Step 3  Fit score = sum over factors of (weight x percentile).
        Because the weights add to 1, the fit score is a weighted average and runs 0-100.
        Each term weight x percentile is the factor's "contribution" (the stacked bar chart).

Step 4  Rank = order by fit score, highest first; equal fit scores are ordered by county name.
"""
import pandas as pd

from lib.factors import FACTORS, KEYS, POINT_BUDGET


def weights_from_points(points):
    """Turn {factor key: points} into ({factor key: weight}, used_equal_weights)."""
    pts = {k: int(points.get(k, 0)) for k in KEYS}
    if any(p < 0 for p in pts.values()):
        raise ValueError("points cannot be negative")
    total = sum(pts.values())
    if total > POINT_BUDGET:
        raise ValueError(f"{total} points allocated, more than the budget of {POINT_BUDGET}")
    if total == 0:
        return {k: 1 / len(KEYS) for k in KEYS}, True
    return {k: pts[k] / total for k in KEYS}, False


def display_percents(weights, decimals=1):
    """Weights as percentages rounded for display so the column adds to exactly 100.

    Rounding each weight on its own can make the column add to 99.9 (three factors at
    1/3 each). Instead every weight is rounded down, and the leftover tenths go to the
    weights that lost the most in rounding ("largest remainder"). The fit score itself
    always uses the exact weights, never these rounded numbers.
    """
    unit = 10 ** decimals
    total = 100 * unit
    raw = {k: w * total for k, w in weights.items()}
    floor = {k: int(v) for k, v in raw.items()}
    leftover = total - sum(floor.values())
    for k in sorted(raw, key=lambda k: raw[k] - floor[k], reverse=True)[:leftover]:
        floor[k] += 1
    return {k: v / unit for k, v in floor.items()}


def goodness(values, direction, preference=None):
    """Turn raw values into a number where bigger is always better (step 2)."""
    if direction == "higher":
        return values
    if direction == "lower":
        return -values
    if direction == "closer":
        return -(values - preference).abs()
    raise ValueError(f"unknown direction {direction!r}")


def percentile(good):
    """Share of the other counties this one is at least as good as, x 100 (step 2).

    rank(method="max") numbers counties from worst (1) to best (n) and gives a tie
    group the highest rank in the group, so rank - 1 = the number of OTHER counties
    that are worse or tied.
    """
    n = len(good)
    return (good.rank(method="max") - 1) / (n - 1) * 100


def score_counties(scored, points, climate_pref):
    """Score and rank the scored counties.

    Returns (table, weights, used_equal_weights). The table has one row per county,
    sorted by rank, with columns:
      rank, GEOID, name, county, state, cbsa_title, population_2024,
      <factor column>   the county's real value
      pct_<key>         its 0-100 percentile on that factor
      contrib_<key>     weight x percentile (its share of the fit score)
      fit               the fit score, 0-100
    """
    weights, used_equal = weights_from_points(points)
    out = scored[["GEOID", "name", "county", "state", "cbsa_title", "population_2024"]].copy()
    for f in FACTORS:
        k = f["key"]
        out[f["column"]] = scored[f["column"]]
        g = goodness(scored[f["column"]], f["direction"], climate_pref)
        out[f"pct_{k}"] = percentile(g)
        out[f"contrib_{k}"] = weights[k] * out[f"pct_{k}"]
    out["fit"] = out[[f"contrib_{k}" for k in KEYS]].sum(axis=1)
    out = out.sort_values(["fit", "name"], ascending=[False, True]).reset_index(drop=True)
    out.insert(0, "rank", range(1, len(out) + 1))
    return out, weights, used_equal


def rank_change_vs_equal(table, scored, climate_pref):
    """Places gained (+) or lost (-) versus the equal-weights ranking, for the ticker arrows."""
    equal, _, _ = score_counties(scored, {}, climate_pref)      # 0 points = equal weights
    eq_rank = equal.set_index("GEOID")["rank"]
    return table["GEOID"].map(eq_rank) - table["rank"]
