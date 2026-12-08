"""The ranking table (F1 RANK, part 2 of the required five).

One row per scored county: rank, move versus equal weights, county and state, fit score,
then for each factor its real value (with units) and its 0-100 percentile (inline bar).
Colors: value text is green when the county does better than the median scored county
on that factor, red when it does worse (for inverted factors "better" means lower).
DOWNLOAD CSV saves the full ranking (every scored county, not just the rows on screen).
"""
from html import escape

import pandas as pd
import streamlit as st

from lib.factors import FACTORS
from lib.inputs import DIRECTION_TAG
from lib.scoring import goodness, rank_change_vs_equal
from lib.ui import panel_head

GREEN, RED = "color: #00D26A", "color: #FF4D4D"
SIZES = {"TOP 10": 10, "TOP 25": 25, "TOP 50": 50, "ALL": None}


def filter_rows(df, query):
    """Counties whose name or state matches the search (case ignored).
    A 2-letter query that is a state code (AR, TX) matches that state exactly."""
    q = query.strip().lower()
    if not q:
        return df
    if len(q) == 2 and q.upper() in set(df["state"]):
        return df[df["state"] == q.upper()]
    hay = df["name"].str.lower() + " " + df["state_name"].fillna("").str.lower()
    return df[hay.str.contains(q, regex=False)]


def median_colors(rows, scored, table, temp):
    """Green/red text for each value and the fit score, compared with the median scored county."""
    style = pd.DataFrame("", index=rows.index, columns=rows.columns)
    for f in FACTORS:
        g_all = goodness(scored[f["column"]], f["direction"], temp)
        g = goodness(rows[f["column"]], f["direction"], temp)
        med = g_all.median()
        style.loc[g > med, f["column"]] = GREEN
        style.loc[g < med, f["column"]] = RED
    fit_med = table["fit"].median()
    style.loc[rows["fit"] > fit_med, "fit"] = GREEN
    style.loc[rows["fit"] < fit_med, "fit"] = RED
    style.loc[rows["move"] > 0, "move"] = GREEN
    style.loc[rows["move"] < 0, "move"] = RED
    return style


def _w(label, minimum=90):
    """Column width in pixels that fits the whole heading (about 9px per character + padding)."""
    return max(minimum, 9 * len(label) + 36)


def column_config(n):
    cfg = {
        "rank": st.column_config.NumberColumn("RANK", format="%d", pinned=True, width=60,
                                              help="1 = best fit for your weights."),
        "move": st.column_config.NumberColumn(
            "MOVE", format="%+d", width=70,
            help="Places gained (+, green) or lost (−, red) versus the ranking with equal weights."),
        "name": st.column_config.TextColumn("COUNTY, STATE", pinned=True, width="medium"),
        "fit": st.column_config.NumberColumn(
            "FIT SCORE (0-100)", format="%.1f", width=_w("FIT SCORE (0-100)"),
            help="Weighted average of the percentile scores with your weights. Green = above the "
                 "median scored county, red = below."),
    }
    for f in FACTORS:
        arrow, words = DIRECTION_TAG[f["direction"]]
        inverted = (" INVERTED: a lower value scores higher." if f["direction"] == "lower" else "")
        head = f"{f['label']} {arrow} ({f['short_unit']})"
        cfg[f["column"]] = st.column_config.NumberColumn(
            head, format=f["tfmt"], width=_w(head),
            help=f"{f['tooltip']}{inverted} Green = better than the median scored county, red = worse.")
        cfg[f"pct_{f['key']}"] = st.column_config.ProgressColumn(
            f"{f['label']} PCTL", format="%.0f", min_value=0, max_value=100,
            width=_w(f"{f['label']} PCTL"), color="#FFB000",
            help=f"{f['label']} percentile, 0-100: the share of the other {n - 1:,} scored counties "
                 f"this county is at least as good as. 100 = best.")
    return cfg


def ranking_csv(table, temp):
    """The full ranking under the visitor's current weights, as CSV bytes.

    One row per scored county, in rank order: rank, county, state, FIPS code (text, so the
    leading zero of 05007 stays), fit score, then each factor's value and percentile. Every
    column name carries its unit. Fit scores and percentiles are rounded to 3 decimals."""
    out = pd.DataFrame({
        "RANK": table["rank"],
        "COUNTY": table["county"],
        "STATE": table["state"],
        "FIPS": table["GEOID"].astype(str).str.zfill(5),
        "FIT SCORE (0-100)": table["fit"].round(3),
    })
    for f in FACTORS:
        best = (f"closest to {temp} deg F" if f["direction"] == "closer" else "best")
        out[f"{f['label']} ({f['unit']})"] = table[f["column"]]
        out[f"{f['label']} PERCENTILE (0-100, 100 = {best})"] = table[f"pct_{f['key']}"].round(3)
    # utf-8-sig adds a marker that tells Excel the file is UTF-8 (county names such as Doña Ana).
    return out.to_csv(index=False).encode("utf-8-sig")


def legend(n):
    st.html(f"""<div class="fips-legend">
      <span><b class="fips-green">GREEN</b> better than the median scored county on that column</span>
      <span><b class="fips-red">RED</b> worse than the median (white = exactly at the median)</span>
      <span><b class="fips-amber">AMBER BAR</b> percentile 0-100 among {n:,} scored counties, 100 = best</span>
      <span><b>▲</b> higher is better · <b>▼</b> lower is better (inverted) · <b>◆</b> closer to your
            preferred temperature is better</span>
      <span><b>MOVE</b> places gained (+) or lost (−) versus the equal-weights ranking</span>
      <span><b>(?)</b> hover a column heading for its definition, unit and source</span>
    </div>""")


def ranking_panel(scored, excluded, points, temp, table):
    """Search box, size selector, the table, and the legend."""
    n = len(scored)
    with st.container(border=True, key="panel_ranking"):
        panel_head("COUNTY RANKING", f"{n:,} SCORED COUNTIES · CLICK A HEADING TO SORT")
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        query = c1.text_input("SEARCH COUNTY OR STATE", key="search",
                              placeholder="Benton · Arkansas · TX · Dallas County")
        size = c2.segmented_control("SHOW", list(SIZES), default="TOP 10", key="rank_size")
        size = size or "TOP 10"           # clicking the selected option again clears it

        full = table.copy()
        full["move"] = rank_change_vs_equal(table, scored, temp)
        full = full.merge(scored[["GEOID", "state_name"]], on="GEOID", how="left")
        hits = filter_rows(full, query)
        limit = SIZES[size]
        rows = hits if limit is None else hits.head(limit)

        what = f"{len(hits):,} MATCH '{query.strip()}'" if query.strip() else f"OF {n:,}"
        st.html(f'<div class="fips-panel-note">SHOWING {len(rows):,} {escape(what)} · RANKS ARE '
                f'AMONG ALL {n:,} SCORED COUNTIES</div>')

        cols = ["rank", "move", "name", "fit"]
        for f in FACTORS:
            cols += [f["column"], f"pct_{f['key']}"]
        view = rows[cols].copy()
        rent = next(f["column"] for f in FACTORS if f["key"] == "rent")
        view[rent] = view[rent].round().astype("Int64")       # whole dollars for "$%,d/mo"
        if len(view):
            styled = view.style.apply(lambda _: median_colors(view, scored, table, temp), axis=None)
            st.dataframe(styled, hide_index=True, column_config=column_config(n),
                         height=min(len(view), 15) * 35 + 40, key="rank_table")
        else:
            st.html('<div class="fips-alert is-amber">NO SCORED COUNTY MATCHES THAT SEARCH.</div>')
        st.download_button("DOWNLOAD CSV", data=ranking_csv(table, temp),
                           file_name="fips_terminal_ranking.csv", mime="text/csv",
                           key="dl_csv", on_click="ignore",
                           help=f"All {n:,} scored counties under your current weights: rank, "
                                "county, state, FIPS, fit score, and every factor's value and "
                                "percentile. Ignores the search box and the TOP 10/25/50 choice.")

        # A county the visitor looks for may be excluded for blank values: say so, and why.
        if query.strip():
            ex = excluded.copy()
            ex["state_name"] = ex["state_name"].fillna("")
            ex_hits = filter_rows(ex, query)
            if len(ex_hits):
                items = "; ".join(f"{r['name']} (missing {r['missing']})" for _, r in ex_hits.head(5).iterrows())
                more = f" and {len(ex_hits) - 5:,} more" if len(ex_hits) > 5 else ""
                st.html(f'<div class="fips-alert is-amber">NOT RANKED, BLANK VALUES: {escape(items)}{more}. '
                        f'A county is scored only when all {len(FACTORS)} factors have a value.</div>')
        legend(n)
