"""F1 RANK. Stage 4 skeleton: proves the data and the fit-score engine load on the server.
Stage 5 adds the 100-point input panel; Stage 6 replaces the preview with the full ranking table.
"""
import streamlit as st

from lib import ui
from lib.factors import CLIMATE_PREF
from lib.scoring import score_counties

df, scored, excluded, blank_counts = ui.get_data()

with st.container(border=True):
    ui.panel_head("ALLOCATE 100 POINTS", "INPUT PANEL ARRIVES IN STAGE 5")
    st.markdown("Until the input panel is built, every factor carries the same weight.")

with st.container(border=True):
    ui.panel_head("TOP 10 COUNTIES · EQUAL WEIGHTS",
                  f"PREVIEW · CLIMATE PREFERENCE {CLIMATE_PREF['default']}°F")
    table, weights, _ = score_counties(scored, {}, CLIMATE_PREF["default"])
    st.dataframe(
        table.head(10)[["rank", "name", "fit"]],
        hide_index=True, width="content",
        column_config={
            "rank": st.column_config.NumberColumn("RANK", format="%d"),
            "name": st.column_config.TextColumn("COUNTY, STATE"),
            "fit": st.column_config.NumberColumn("FIT SCORE (0-100)", format="%.1f"),
        },
    )
