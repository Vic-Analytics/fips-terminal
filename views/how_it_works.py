"""F5 HOW THIS WORKS. Stage 4 skeleton: the source table already reads from the factor config.
Stage 9 writes the full methodology (weights, fit score, caveats).
"""
import pandas as pd
import streamlit as st

from lib import ui
from lib.factors import FACTORS

df, scored, excluded, blank_counts = ui.get_data()
DIRECTION = {"higher": "Higher is better", "lower": "Lower is better (inverted)",
             "closer": "Closer to your preference is better"}

with st.container(border=True):
    ui.panel_head("HOW THIS WORKS", "FULL METHODOLOGY ARRIVES IN STAGE 9")
    st.html(f"""<div class="fips-prose"><p>FIPS TERMINAL ranks {len(scored):,} US counties by how well
    they fit what you care about. {len(excluded):,} of the {len(df):,} counties in the 2024 Census
    county list are left out because at least one factor is blank for them.</p></div>""")

with st.container(border=True):
    ui.panel_head("FACTORS, SOURCES AND DATES")
    st.dataframe(
        pd.DataFrame({
            "FACTOR": [f["label"] for f in FACTORS],
            "WHAT IT MEASURES": [f["tooltip"] for f in FACTORS],
            "UNIT": [f["unit"] for f in FACTORS],
            "DIRECTION": [DIRECTION[f["direction"]] for f in FACTORS],
            "SOURCE": [f["source"] for f in FACTORS],
            "DATE": [f["date"] for f in FACTORS],
            "BLANK COUNTIES": [blank_counts[f["key"]] for f in FACTORS],
        }),
        hide_index=True, width="stretch",
    )
