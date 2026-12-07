"""F2 COMPARE. Stage 4 placeholder; Stage 7 builds the side-by-side comparison."""
import streamlit as st

from lib import ui

with st.container(border=True):
    ui.panel_head("COMPARE TWO COUNTIES", "ARRIVES IN STAGE 7")
    st.markdown("Pick two counties and see every factor side by side, with the winner on each.")
