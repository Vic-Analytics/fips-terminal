"""F3 CHARTS. Stage 4 placeholder; Stage 8 adds the contribution and comparison charts."""
import streamlit as st

from lib import ui

with st.container(border=True):
    ui.panel_head("CHARTS", "ARRIVE IN STAGE 8")
    st.markdown("A stacked bar of what drives each top county's fit score, and a radar chart "
                "comparing two counties.")
