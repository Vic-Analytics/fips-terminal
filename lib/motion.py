"""Motion (Stage 10): the ticker tape and the RUN ANALYSIS top-5 reveal.

Both are plain HTML that already contains the final numbers. The movement comes from CSS
(assets/terminal.css), so:
  - if the JavaScript helper fails, both still show, fully readable;
  - visitors who ask their system for reduced motion get them standing still;
  - the reveal takes about 3.3 seconds and SKIP ANIMATION ends it at once.
The JavaScript helper (assets/terminal.js) only adds extras: numbers that count up,
the SKIP button, and the optional sound.
"""
from html import escape

import streamlit as st

from lib.factors import FACTORS
from lib.scoring import rank_change_vs_equal
from lib.ui import panel_head

TICKER_N = 20                    # counties on the ticker tape
TOP_N = 5                        # counties in the reveal
# Seconds after the start at which each piece appears: four log lines, then #5 down to #1.
LINE_DELAYS = [0.0, 0.3, 0.6, 0.9]
CARD_DELAYS = {5: 1.2, 4: 1.6, 3: 2.0, 2: 2.4, 1: 2.9}


def _move(m):
    """Places gained or lost versus equal weights: green up arrow, red down arrow, or '='."""
    if m > 0:
        return f'<span class="up">▲{m}</span>'
    if m < 0:
        return f'<span class="down">▼{-m}</span>'
    return '<span class="same">=</span>'


def ticker(table, scored, temp):
    """A tape of the top 20 under the visitor's weights, scrolling right to left. Each county
    shows its fit score and how many places it moved compared with equal weights."""
    moves = rank_change_vs_equal(table, scored, temp)
    items = "".join(
        f'<span class="tk"><b>#{r.rank}</b> {escape(r.name.upper())} <span class="fit">{r.fit:.1f}</span> '
        f'{_move(int(m))}</span>'
        for r, m in zip(table.head(TICKER_N).itertuples(), moves.head(TICKER_N)))
    # The items are written twice so the loop has no gap; screen readers skip the copy.
    st.html(f"""<div class="fips-ticker" title="Top {TICKER_N} under your weights. ▲ / ▼ = places gained
      or lost compared with giving every factor the same weight. Hover to pause.">
      <div class="fips-ticker-label">TOP {TICKER_N} · ▲▼ VS EQUAL WEIGHTS</div>
      <div class="fips-ticker-window"><div class="fips-ticker-track">
        <div class="fips-ticker-run">{items}</div><div class="fips-ticker-run" aria-hidden="true">{items}</div>
      </div></div></div>""")


def _best_factor(row):
    """The factor that adds the most points to this county's fit score."""
    best = max(FACTORS, key=lambda f: row[f"contrib_{f['key']}"])
    return best["label"], row[f"pct_{best['key']}"]


def _start_boot():
    st.session_state["boot_now"] = True
    st.session_state["boot_count"] = st.session_state.get("boot_count", 0) + 1


def analysis_panel(table, scored, excluded, df, temp):
    """The top 5 under the visitor's weights. Plays the boot sequence the first time F1 is
    opened in a visit and whenever RUN ANALYSIS is pressed; otherwise it just shows the cards."""
    first_visit = not st.session_state.get("boot_seen")
    booting = bool(st.session_state.pop("boot_now", False)) or first_visit
    st.session_state["boot_seen"] = True
    moves = rank_change_vs_equal(table, scored, temp)

    with st.container(border=True, key="panel_analysis"):
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        with c1:
            panel_head(f"ANALYSIS · TOP {TOP_N} UNDER YOUR WEIGHTS",
                       "▲▼ PLACES VS EQUAL WEIGHTS")
        c2.button("▶ RUN ANALYSIS", on_click=_start_boot, width="stretch", key="run_analysis",
                  help="Replay the analysis: the top 5 are revealed from #5 to #1.")

        lines = [f"&gt; LOADING {len(df):,} COUNTIES ........ OK",
                 f"&gt; BLANK-VALUE RULE ........ {len(scored):,} SCORED · {len(excluded):,} LEFT OUT",
                 f"&gt; WEIGHTING {len(FACTORS)} FACTORS BY YOUR POINTS ........ OK",
                 f"&gt; RANKING {len(table):,} COUNTIES ........ TOP {TOP_N}:"]
        log = "".join(f'<div class="ln" style="--d:{d}s">{t}</div>' for t, d in zip(lines, LINE_DELAYS))
        cards = []
        for r, m in zip(table.head(TOP_N).itertuples(index=False), moves.head(TOP_N)):
            row = r._asdict()
            label, pct = _best_factor(row)
            metro = row["cbsa_title"] if isinstance(row["cbsa_title"], str) else "Not in a metro or micro area"
            cards.append(
                f'<div class="fips-boot-card{" is-first" if r.rank == 1 else ""}" data-rank="{r.rank}" '
                f'style="--d:{CARD_DELAYS[r.rank]}s">'
                f'<div class="fips-boot-rank">#{r.rank} {_move(int(m))}</div>'
                f'<div class="fips-boot-name">{escape(r.name)}</div>'
                f'<div class="fips-dim fips-small">{escape(metro)}</div>'
                f'<div class="fips-label">FIT SCORE</div>'
                f'<div class="fips-boot-fit" data-countup="{r.fit:.1f}">{r.fit:.1f}</div>'
                f'<div class="fips-dim fips-small">BIGGEST BOOST: {label} (PCTL {pct:.0f})</div></div>')
        state = "booting" if booting else "static"
        # data-run changes on every replay, so the browser draws a fresh copy and the animation restarts.
        st.html(f"""<div class="fips-boot {state}" data-run="{st.session_state.get('boot_count', 0)}">
          <button type="button" class="fips-skip" data-fips-skip>SKIP ANIMATION ▸▸</button>
          <div class="fips-boot-log">{log}</div>
          <div class="fips-boot-cards">{''.join(cards)}</div></div>""")
