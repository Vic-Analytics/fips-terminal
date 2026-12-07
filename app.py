"""FIPS TERMINAL: the entry point. Run with:  streamlit run app.py

This file only builds the frame every page shares:
  top bar (name + clock) -> F-key navigation -> the page itself -> status bar.
The pages live in views/, the factor config in lib/factors.py, the fit-score
engine in lib/scoring.py, and all styling in assets/terminal.css.
"""
import streamlit as st

from lib import ui

st.set_page_config(page_title=ui.SITE_NAME, page_icon="▮", layout="wide",
                   initial_sidebar_state="collapsed")

# The five pages, in F-key order. position="hidden" because the F-key bar is the navigation.
PAGES = [
    st.Page("views/rank.py", title="F1 RANK", url_path="rank", default=True),
    st.Page("views/compare.py", title="F2 COMPARE", url_path="compare"),
    st.Page("views/charts.py", title="F3 CHARTS", url_path="charts"),
    st.Page("views/map.py", title="F4 MAP", url_path="map"),
    st.Page("views/how_it_works.py", title="F5 HOW THIS WORKS", url_path="how-this-works"),
]
current = st.navigation(PAGES, position="hidden")

ui.load_theme()
ui.top_bar()
ui.fkey_nav(PAGES, current)
current.run()
ui.status_bar()
