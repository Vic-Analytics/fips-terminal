"""F3 CHARTS: what drives the top counties' fit scores, and two counties factor by factor."""
from html import escape

import streamlit as st

from lib import charts, state, ui
from lib.compare import county_card, pickers
from lib.scoring import score_counties

df, scored, excluded, blank_counts = ui.get_data()
points, temp, weights, used_equal = state.current()
table, _, _ = score_counties(scored, points, temp)

# ---- chart 1: stacked contribution bar ---------------------------------------------------------
SIZES = {"TOP 10": 10, "TOP 15": 15, "TOP 25": 25}
with st.container(border=True, key="panel_chart_stack"):
    ui.panel_head("WHAT DRIVES THE TOP COUNTIES", "HOVER A PIECE FOR ITS PERCENTILE × WEIGHT")
    size = st.segmented_control("HOW MANY COUNTIES", list(SIZES), default="TOP 10", key="chart_size") or "TOP 10"
    charts.show(charts.contribution_bar(table, weights, SIZES[size]))
    st.html(charts.factor_legend())
    st.html('<div class="fips-legend"><span>Each bar is one county\'s fit score, split into the points each '
            'factor adds: <b>weight × percentile</b>. The pieces add up to the fit score at the end of the bar. '
            'A long piece means the county is strong on a factor you gave a lot of points to.</span>'
            '<span>The exact numbers are in the table on <b>F1 RANK</b>.</span></div>')

# ---- chart 2: two counties' percentiles --------------------------------------------------------
with st.container(border=True, key="panel_chart_pair"):
    ui.panel_head("TWO COUNTIES, FACTOR BY FACTOR", "THE SAME TWO COUNTIES AS F2 COMPARE")
    picked = pickers(df, excluded)
    if picked:
        a, b = (county_card(g, df, table, excluded) for g in picked)
        unranked = [c["name"] for c in (a, b) if not c["ranked"]]
        if len(unranked) == 2:
            st.html('<div class="fips-alert is-amber">NEITHER COUNTY IS RANKED, so neither has percentiles to '
                    'chart. Pick at least one ranked county.</div>')
        else:
            if unranked:
                st.html(f'<div class="fips-alert is-amber">{escape(unranked[0])} IS NOT RANKED (a blank value), so it '
                        'has no percentiles and only the other county is drawn.</div>')
            charts.show(charts.comparison_bars(a, b, temp))
            st.html(charts.legend_html([(color, f"{side}: {c['name']}") for c, color, side in
                                        ((a, charts.AMBER, "A"), (b, charts.CYAN, "B")) if c["ranked"]]))
            st.html('<div class="fips-legend"><span><b>Percentile</b>: the share of the scored counties this '
                    'county does at least as well as, so 100 = best. Lower-is-better factors are flipped, so a '
                    'longer bar is always better.</span><span><b>▲</b> higher is better · <b>▼</b> lower is '
                    'better (inverted) · <b>◆</b> closer to your preferred temperature</span>'
                    '<span>Values and winners are on <b>F2 COMPARE</b>.</span></div>')
