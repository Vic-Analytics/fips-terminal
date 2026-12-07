"""The charts (F3 CHARTS and F4 MAP, part 4 of the required five).

One dark Plotly template ("fips") is defined here and used by every chart, so they all
share the terminal look: IBM Plex Mono, dark panels, dim grid lines, amber titles.

Colors
- County A is amber and county B is cyan, the same as on F2 COMPARE.
- In the stacked bar each factor keeps one fixed color everywhere (color follows the
  factor, never its position). The seven colors were checked with a color-blindness
  simulator: every pair of neighbors in the stack stays apart for red-green and
  blue-yellow color blindness, and each one stands out from the dark panel.
- The map runs from dark brown (low fit) to amber (high fit). Counties that are not
  ranked are flat gray.
"""
import json
import math
from html import escape

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from lib.data import DATA_DIR
from lib.factors import FACTORS, fmt_value
from lib.scoring import display_percents

# ---- palette (the same hex values as assets/terminal.css) ----------------------------------
BG, PANEL, BORDER = "#0A0A0A", "#121212", "#2A2A2A"
AMBER, CYAN, DIM, TEXT, GRAY = "#FFB000", "#3DB9FF", "#8A8A8A", "#E8E8E8", "#4A4A4A"
FONT = "IBM Plex Mono, Menlo, Consolas, monospace"

# One color per factor, in the order of FACTORS (and of the stack, left to right).
FACTOR_COLORS = {"rent": "#338CED", "jobmkt": "#E76624", "jobgrowth": "#00A888",
                 "momentum": "#D28E05", "disaster": "#E24D8B", "finance": "#0AAC23",
                 "climate": "#9887EF"}

# Map shading: dark brown -> amber. Low-fit counties stay visible against the background.
MAP_SCALE = [[0.0, "#2E2108"], [0.35, "#5C4005"], [0.7, "#A67300"], [1.0, AMBER]]


# ---- the one template ------------------------------------------------------------------------
def _axis():
    return dict(gridcolor=BORDER, linecolor=BORDER, zerolinecolor=BORDER, tickcolor=BORDER,
                tickfont=dict(color=DIM, size=14), title=dict(font=dict(color=DIM, size=14), standoff=18),
                ticklabelstandoff=6,
                automargin=True)


pio.templates["fips"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=14, color=TEXT),
    title=dict(font=dict(family=FONT, size=16, color=AMBER), x=0, xanchor="left"),
    paper_bgcolor=PANEL, plot_bgcolor=PANEL,
    colorway=[AMBER, CYAN] + list(FACTOR_COLORS.values()),
    xaxis=_axis(), yaxis=_axis(),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=14, color=TEXT)),
    hoverlabel=dict(bgcolor=BG, bordercolor=AMBER, font=dict(family=FONT, size=14, color=TEXT)),
    margin=dict(l=10, r=20, t=70, b=10),
))
TEMPLATE = "fips"
PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False}


def show(fig):
    """Draw a figure with our template (theme=None stops Streamlit restyling it)."""
    st.plotly_chart(fig, theme=None, config=PLOT_CONFIG, width="stretch")


def legend_html(items):
    """A legend row in HTML: [(color, label), ...]. Unlike a Plotly legend it wraps onto more
    lines on a narrow screen instead of covering the chart."""
    spans = "".join(f'<span class="fips-swatch"><i style="background:{c}"></i>{escape(t)}</span>'
                    for c, t in items)
    return f'<div class="fips-chart-legend">{spans}</div>'


def factor_legend():
    return legend_html([(FACTOR_COLORS[f["key"]], f["label"]) for f in FACTORS])


# ---- chart 1: what drives each top county's fit score ----------------------------------------
def contribution_bar(table, weights, n=10):
    """Horizontal stacked bar for the top `n` counties.

    Each bar is one county's fit score split into the points each factor adds:
    weight × percentile. The bar's total length is the fit score (0-100)."""
    top = table.head(n).iloc[::-1]                      # rank 1 at the top
    labels = [f"#{r} {nm}" for r, nm in zip(top["rank"], top["name"])]
    pct_w = display_percents(weights)
    fig = go.Figure()
    for f in FACTORS:
        k = f["key"]
        fig.add_bar(
            y=labels, x=top[f"contrib_{k}"], name=f["label"], orientation="h",
            marker=dict(color=FACTOR_COLORS[k], line=dict(color=PANEL, width=2)),  # 2px gap between pieces
            customdata=list(zip(top[f"pct_{k}"], top["name"])),
            hovertemplate=(f"<b>%{{customdata[1]}}</b><br>{f['label']}: percentile %{{customdata[0]:.0f}}"
                           f" × weight {pct_w[k]:.1f}% = <b>%{{x:.1f}} pts</b><extra></extra>"))
    # One direct label per bar: the total fit score at the end of the bar.
    fig.add_scatter(y=labels, x=top["fit"], mode="text", text=[f"{v:.1f}" for v in top["fit"]],
                    textposition="middle right", textfont=dict(color=TEXT, size=14),
                    showlegend=False, hoverinfo="skip")
    fig.update_layout(
        template=TEMPLATE, barmode="stack", height=150 + 34 * len(top),
        title=dict(text=f"WHAT MAKES UP THE FIT SCORE · TOP {len(top)} COUNTIES"),
        xaxis=dict(title=dict(text="FIT SCORE POINTS, 0-100 (WEIGHT × PCTL)"), range=[0, 105],
                   dtick=10),
        yaxis=dict(title=dict(text="COUNTY (RANK)")),
        showlegend=False,   # the legend is an HTML row (legend_html), which wraps on small screens
        bargap=0.25)
    return fig


# ---- chart 2: two counties, percentile by factor ---------------------------------------------
def comparison_bars(a, b, temp):
    """Grouped horizontal bars: each factor's 0-100 percentile for county A (amber) and B (cyan).

    `a` and `b` are the cards from lib.compare.county_card. A county that is not ranked
    has no percentiles, so it is left out of the chart (the page says so)."""
    factor_names = [f"{f['label']} {'▲' if f['direction'] == 'higher' else '▼' if f['direction'] == 'lower' else '◆'}"
                    for f in FACTORS]
    fig = go.Figure()
    for card, color, side in ((a, AMBER, "A"), (b, CYAN, "B")):
        if not card["ranked"]:
            continue
        pcts = [card["pct"][f["key"]] for f in FACTORS]
        vals = [card["values"][f["key"]] for f in FACTORS]
        shown = [fmt_value(f["key"], v) for f, v in zip(FACTORS, vals)]
        fig.add_bar(y=factor_names, x=pcts, orientation="h", name=f"{side}: {card['name']}",
                    marker=dict(color=color, line=dict(color=PANEL, width=2)),
                    customdata=shown,
                    hovertemplate=(f"<b>{card['name']}</b><br>%{{y}}: value %{{customdata}}"
                                   "<br>percentile <b>%{x:.0f}</b> of 100<extra></extra>"))
    fig.update_layout(
        template=TEMPLATE, barmode="group", height=560, bargap=0.3, bargroupgap=0.08,
        title=dict(text="PERCENTILE BY FACTOR · 100 = BEST OF THE SCORED COUNTIES"),
        xaxis=dict(title=dict(text="PERCENTILE, 0-100 (HIGHER = BETTER)"),
                   range=[0, 100], dtick=10),
        yaxis=dict(title=dict(text="FACTOR"), autorange="reversed"),  # first factor, and county A, on top
        showlegend=False)   # legend drawn by legend_html
    return fig


# ---- chart 3: the map -------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_geojson(file_stamp):
    """County shapes from data/counties.geojson (each shape's id is its 5-digit GEOID).
    `file_stamp` is the file's last-change time, so a new file is not served from cache."""
    with open(DATA_DIR / "counties.geojson", encoding="utf-8") as fh:
        return json.load(fh)


def get_geojson():
    return load_geojson((DATA_DIR / "counties.geojson").stat().st_mtime_ns)


def fit_map(table, excluded, geojson, highlight=None):
    """Choropleth of fit score. Unranked counties are gray. `highlight` is a list of GEOIDs
    to outline (the top 10)."""
    n = len(table)
    # The color scale runs from the lowest to the highest fit score on the map (rounded out to
    # the nearest 5), so the differences between counties show. The colorbar shows the real numbers.
    lo = 5 * math.floor(table["fit"].min() / 5)
    hi = 5 * math.ceil(table["fit"].max() / 5)
    fig = go.Figure()
    # Layer 1: counties left out for blank values, flat gray.
    fig.add_choropleth(
        geojson=geojson, featureidkey="id", locations=excluded["GEOID"], z=[0] * len(excluded),
        colorscale=[[0, GRAY], [1, GRAY]], showscale=False, marker_line=dict(color=BG, width=0.3),
        customdata=excluded[["name", "missing"]].to_numpy(), name="NOT RANKED",
        hovertemplate="<b>%{customdata[0]}</b><br>NOT RANKED: missing %{customdata[1]}<extra></extra>")
    # Layer 2: ranked counties, shaded by fit score.
    fig.add_choropleth(
        geojson=geojson, featureidkey="id", locations=table["GEOID"], z=table["fit"],
        zmin=lo, zmax=hi, colorscale=MAP_SCALE, marker_line=dict(color=BG, width=0.3),
        customdata=pd.DataFrame({"n": table["name"], "r": table["rank"]}).to_numpy(), name="FIT SCORE",
        colorbar=dict(title=dict(text="FIT<br>SCORE", font=dict(color=DIM, size=14)), thickness=14,
                      len=0.75, tickfont=dict(color=DIM, size=14), outlinewidth=0),
        hovertemplate=f"<b>%{{customdata[0]}}</b><br>FIT SCORE <b>%{{z:.1f}}</b><br>RANK %{{customdata[1]}} OF {n:,}"
                      "<extra></extra>")
    # Layer 3: the top counties outlined in white so they can be found on a big map.
    if highlight:
        top = table[table["GEOID"].isin(highlight)]
        fig.add_choropleth(
            geojson=geojson, featureidkey="id", locations=top["GEOID"], z=top["fit"], zmin=lo, zmax=hi,
            colorscale=MAP_SCALE, showscale=False, marker_line=dict(color=TEXT, width=1.5),
            customdata=top[["name", "rank"]].to_numpy(), name="TOP 10",
            hovertemplate=f"<b>%{{customdata[0]}}</b><br>FIT SCORE <b>%{{z:.1f}}</b><br>RANK %{{customdata[1]}} OF {n:,}"
                          "<extra></extra>")
    fig.update_geos(scope="usa", projection_type="albers usa", bgcolor=PANEL, showlakes=False,
                    showland=False, showsubunits=True, subunitcolor=BORDER, showcoastlines=False,
                    showframe=False)
    fig.update_layout(template=TEMPLATE, height=620, margin=dict(l=0, r=0, t=60, b=0),
                      title=dict(text=f"FIT SCORE (0-100) BY COUNTY · DARK = {lo} · AMBER = {hi}"),
                      dragmode=False)
    return fig
