"""Shared screen pieces: theme loading, top bar, F-key navigation, status bar, panel headers.

Everything here is plain Streamlit plus a little HTML. The only script is
assets/terminal.js, loaded once in load_theme(); if it fails, nothing breaks.
"""
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import streamlit as st

from lib.data import DATA_DIR, load_counties, split_by_blanks
from lib.factors import FACTORS

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SITE_NAME = "FIPS TERMINAL"
TAGLINE = "Where should a finance graduate live? US counties ranked by your priorities"


@st.cache_data(show_spinner=False)
def _load_cached(file_stamp):
    """Load the county table and apply the blank-value rule (lib/data.py).
    `file_stamp` (the data file's last-change time) is part of the cache key, so a new
    data/counties.csv is loaded fresh instead of serving the old cached copy."""
    df = load_counties()
    scored, excluded, blank_counts = split_by_blanks(df)
    return df, scored, excluded, blank_counts


def get_data():
    """(all counties, scored counties, excluded counties, blank count per factor)."""
    return _load_cached((DATA_DIR / "counties.csv").stat().st_mtime_ns)


def load_theme():
    """Load the one CSS file and the one JS helper into the page."""
    css = (ASSETS / "terminal.css").read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")
    try:
        js = (ASSETS / "terminal.js").read_text(encoding="utf-8")
        st.html(f"<script>{js}</script>", unsafe_allow_javascript=True)
    except Exception:            # decoration only: the site works without it
        pass


def top_bar():
    """Site name on the left; sound and music toggles and live clock on the right (server time
    until the JS clock starts). The two buttons only appear when the JavaScript helper runs."""
    now = datetime.now(timezone.utc).strftime("%d %b %Y  %H:%M:%S UTC").upper()
    st.html(f"""
    <div class="fips-topbar">
      <div>
        <div class="fips-brand"><span class="cursor-block"></span>{SITE_NAME}</div>
        <div class="fips-tagline">{escape(TAGLINE)}</div>
      </div>
      <div class="fips-clock">
        <button type="button" class="fips-sound" data-fips-sound aria-pressed="false"
          title="Sound effects: short blips and a chime when the analysis runs. Off by default.">SOUND: OFF</button>
        <button type="button" class="fips-sound" data-fips-music aria-pressed="false"
          title="Quiet background music, made in your browser. Off by default.">MUSIC: OFF</button>
        <span class="live">● LIVE</span><span id="fips-clock-time">{now}</span></div>
    </div>""")


def fkey_nav(pages, current):
    """One row of function-key buttons. Each is a real page link; the current one is amber."""
    with st.container(key="fkeys", horizontal=True):
        for page in pages:
            st.page_link(page, label=page.title, width="stretch")
    # Highlight the current page's key (CSS can't know which page is open, Python can).
    idx = [p.url_path for p in pages].index(current.url_path) + 1
    st.html(f"""<style>
      .st-key-fkeys > div:nth-child({idx}) [data-testid="stPageLink"] a {{
        background: var(--amber); border-color: var(--amber); }}
      .st-key-fkeys > div:nth-child({idx}) [data-testid="stPageLink"] a p {{ color: #0A0A0A; }}
    </style>""")


def status_bar():
    """Fixed bottom bar: data as-of dates and the scored / excluded counts, computed from the data."""
    df, scored, excluded, _ = get_data()
    asof = " · ".join(f["asof"] for f in FACTORS)
    st.html(f"""
    <div class="fips-statusbar">
      <span>DATA AS OF: <b>{asof}</b></span>
      <span>COUNTIES SCORED: <b class="ok" data-countup="{len(scored)}" data-countup-key="scored">{len(scored):,}</b></span>
      <span>EXCLUDED FOR BLANK VALUES: <b class="warn" data-countup="{len(excluded)}"
        data-countup-key="excluded">{len(excluded):,}</b> of {len(df):,}</span>
    </div>""")


def weights_strip(points, temp, weights, used_equal):
    """One line with the visitor's current weights, for pages without the input panel."""
    from lib.scoring import display_percents
    pct = display_percents(weights)
    parts = " · ".join(f"{f['label']} <b>{pct[f['key']]:.1f}%</b>" for f in FACTORS)
    lead = ("NO POINTS ALLOCATED, EQUAL WEIGHTS:" if used_equal else "YOUR WEIGHTS:")
    st.html(f'<div class="fips-strip">{lead} {parts} · PREFERRED TEMP <b>{temp}°F</b> '
            f'· CHANGE THEM ON F1 RANK</div>')


def panel_head(title, note=""):
    """Amber uppercase panel title with an optional dim note on the right."""
    st.html(f'<div class="fips-panel-head"><span class="fips-panel-title">{escape(title)}</span>'
            f'<span class="fips-panel-note">{escape(note)}</span></div>')
