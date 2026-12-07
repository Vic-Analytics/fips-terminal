"""F4 MAP: every county shaded by fit score under the visitor's current weights."""
import streamlit as st

from lib import charts, state, ui
from lib.scoring import score_counties

df, scored, excluded, blank_counts = ui.get_data()
points, temp, weights, used_equal = state.current()
table, _, _ = score_counties(scored, points, temp)

with st.container(border=True, key="panel_map"):
    ui.panel_head("FIT SCORE MAP", "HOVER A COUNTY · TOP 10 OUTLINED IN WHITE")
    charts.show(charts.fit_map(table, excluded, charts.get_geojson(), highlight=list(table["GEOID"].head(10))))
    # Counts come from the data, never typed in.
    pr = int(excluded["GEOID"].str.startswith("72").sum())
    st.html(f'<div class="fips-legend"><span><b class="fips-amber">AMBER</b> high fit · <b>DARK</b> low fit, '
            f'for the {len(table):,} ranked counties. The colors stretch from the lowest to the highest fit '
            f'score under your weights ({table["fit"].min():.1f} to {table["fit"].max():.1f}), so differences '
            f'show; the bar on the right gives the numbers.</span>'
            f'<span><b>GRAY</b> not ranked: {len(excluded):,} counties with a blank value '
            f'(hover one to see which)</span>'
            f'<span><b>WHITE OUTLINE</b> the top 10 under your weights</span>'
            f'<span>Puerto Rico ({pr} municipios, all not ranked) is outside this map\'s projection.</span></div>')
