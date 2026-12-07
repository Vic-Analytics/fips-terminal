"""F1 RANK: the 100-point input panel, then a preview of the ranking.
Stage 6 replaces the preview with the full ranking table (search, top 10/25/50, sorting).
"""
import streamlit as st

from lib import ui
from lib.inputs import input_panel
from lib.scoring import score_counties

df, scored, excluded, blank_counts = ui.get_data()
points, temp, weights, used_equal = input_panel()

with st.container(border=True):
    basis = "EQUAL WEIGHTS" if used_equal else "YOUR WEIGHTS"
    ui.panel_head(f"TOP 10 COUNTIES · {basis}", f"PREVIEW · CLIMATE PREFERENCE {temp}°F")
    table, _, _ = score_counties(scored, points, temp)
    st.dataframe(
        table.head(10)[["rank", "name", "fit"]],
        hide_index=True, width="content",
        column_config={
            "rank": st.column_config.NumberColumn("RANK", format="%d"),
            "name": st.column_config.TextColumn("COUNTY, STATE"),
            "fit": st.column_config.NumberColumn("FIT SCORE (0-100)", format="%.1f"),
        },
    )
