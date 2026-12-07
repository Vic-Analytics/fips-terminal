"""F4 MAP. Stage 4 placeholder; Stage 8 adds the fit-score map from data/counties.geojson."""
import streamlit as st

from lib import ui

with st.container(border=True):
    ui.panel_head("FIT SCORE MAP", "ARRIVES IN STAGE 8")
    st.markdown("Every county shaded from dark (low fit) to amber (high fit). Counties excluded "
                "for blank values are shown in gray.")
