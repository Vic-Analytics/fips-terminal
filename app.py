"""FIPS TERMINAL: the entry point. Run with:  streamlit run app.py

This file only builds the frame every page shares:
  top bar (name + clock + sound) -> F-key navigation -> ticker tape -> the page -> status bar.
The pages live in views/, the factor config in lib/factors.py, the fit-score
engine in lib/scoring.py, and all styling in assets/terminal.css.
"""
import sys

import streamlit as st

# When new code is pushed, Streamlit Cloud updates the files, but a running server can
# keep the OLD copies of our lib/ modules in memory (that broke the site once). Forgetting
# them at the start of every run makes each page import the files as they are on disk.
# They are a few small files, so this costs milliseconds; the data stays cached.
for _name in [m for m in sys.modules if m == "lib" or m.startswith("lib.")]:
    del sys.modules[_name]

from lib import motion, state, ui  # noqa: E402  (must come after the cleanup above)
from lib.scoring import score_counties  # noqa: E402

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

state.init_state()          # the visitor's points: from a share link, or BALANCED

ui.load_theme()
ui.top_bar()
ui.fkey_nav(PAGES, current)
# Ticker tape: the top 20 under the visitor's current weights, with places moved vs equal weights.
_, _scored, _, _ = ui.get_data()
_points, _temp, _, _ = state.current()
motion.ticker(score_counties(_scored, _points, _temp)[0], _scored, _temp)
if current.url_path != PAGES[0].url_path:      # F1 RANK has the full input panel instead
    ui.weights_strip(*state.current())
current.run()
ui.status_bar()
