"""The 100-point budget panel (F1 RANK, part 1 of the required five).

The visitor gives each factor 0-100 points; the total can never pass 100.
Weight = points / total points, shown in the WEIGHT % column (exact formula in lib/scoring.py).
"""
from html import escape

import streamlit as st

from lib import quiz, state
from lib.ui import panel_head
from lib.factors import BY_KEY, CLIMATE_PREF, FACTORS, KEYS, POINT_BUDGET, PRESETS
from lib.scoring import display_percents

DIRECTION_TAG = {
    "higher": ("▲", "HIGHER IS BETTER"),
    "lower": ("▼", "LOWER IS BETTER · INVERTED"),
    "closer": ("◆", "CLOSER TO YOUR PREFERENCE IS BETTER"),
}


def _status_strip(points, used_equal):
    """POINTS REMAINING (amber; red when the visitor tried to go over), ALLOCATED, PRESET."""
    allocated = sum(points.values())
    remaining = POINT_BUDGET - allocated
    over = st.session_state.pop("over", None)          # set by the callback, shown once
    preset = state.active_preset() or "CUSTOM"
    st.html(f"""
    <div class="fips-budget">
      <div class="fips-budget-cell {'is-over' if over else ''}">
        <div class="fips-label">POINTS REMAINING</div>
        <div class="fips-budget-big" data-countup="{remaining}">{remaining}</div>
      </div>
      <div class="fips-budget-cell">
        <div class="fips-label">ALLOCATED</div>
        <div class="fips-budget-mid">{allocated} / {POINT_BUDGET}</div>
      </div>
      <div class="fips-budget-cell">
        <div class="fips-label">PRESET</div>
        <div class="fips-budget-mid">{escape(preset)}</div>
      </div>
    </div>""")
    if over:
        label, asked, allowed = over
        st.html(f'<div class="fips-alert is-red">OVER BUDGET: you asked for {asked} points on '
                f'{escape(label)}, but only {allowed} were left, so {escape(label)} is set to '
                f'{allowed}. Take points from another factor first.</div>')
    if used_equal:
        st.html(f'<div class="fips-alert is-amber">NO POINTS ALLOCATED. Until you give at least one '
                f'factor some points, the ranking uses equal weights: 1/{len(KEYS)} = '
                f'{100 / len(KEYS):.1f}% each.</div>')
    note = st.session_state.get("url_note")
    if note:
        kind, text = note
        st.html(f'<div class="fips-alert {"is-green" if kind == "ok" else "is-red"}">'
                f'{escape(text)}</div>')


def _controls():
    """Preset buttons, RESET and SHARE SETTINGS."""
    with st.container(horizontal=True, key="presets"):
        for name, p in PRESETS.items():
            st.button(name, help=p["note"], on_click=state.apply_preset, args=(name,))
        if st.button("TAKE THE QUIZ", key="btn_quiz", help=f"{len(quiz.QUESTIONS)} quick "
                     "trade-off questions that fill in the points for you. Optional."):
            _quiz_dialog()
        st.button("RESET", help="Back to BALANCED and 60°F.", on_click=state.reset, key="btn_reset")
        st.button("SHARE SETTINGS", help="Put your points in the page address so the link "
                  "reproduces this ranking.", on_click=state.share, type="primary", key="btn_share")
    if st.session_state.get("shared"):
        base = str(st.context.url).split("?")[0]
        query = "&".join(f"{k}={v}" for k, v in st.query_params.to_dict().items())
        st.caption("SHARE LINK: copy it with the button on the right, or from your address bar.")
        st.code(f"{base}?{query}", language=None)


@st.dialog("TAKE THE QUIZ", width="large")
def _quiz_dialog():
    """The optional quiz (lib/quiz.py). Its answers fill in the 100 points and the temperature;
    nothing changes until the visitor presses SET MY POINTS."""
    st.caption(f"{len(quiz.QUESTIONS)} QUESTIONS. YOUR ANSWERS FILL IN THE {POINT_BUDGET} POINTS. "
               "AFTERWARDS YOU CAN STILL CHANGE ANY BOX.")
    answers = {}
    for n, q in enumerate(quiz.QUESTIONS, start=1):
        labels = [o["label"] for o in q["options"]]
        answers[q["id"]] = st.radio(f"{n}. {q['text']}", options=range(len(labels)),
                                    format_func=lambda i, labels=labels: labels[i],
                                    index=None, key=f"quiz_{q['id']}")
    done = sum(a is not None for a in answers.values())
    if quiz.all_answered(answers):
        points, temp = quiz.result(answers)
        parts = " · ".join(f"{escape(BY_KEY[k]['label'])} <b>{points[k]}</b>" for k in KEYS)
        st.html(f'<div class="fips-quiz-result"><div class="fips-label">YOUR POINTS</div>'
                f'{parts} · PREFERRED TEMPERATURE <b>{temp}°F</b></div>')
    else:
        st.html(f'<div class="fips-quiz-result fips-dim">{done} OF {len(quiz.QUESTIONS)} '
                'ANSWERED. Answer every question to see your points.</div>')
    if st.button("SET MY POINTS", type="primary", key="quiz_set",
                 disabled=not quiz.all_answered(answers)):
        state.apply_quiz(*quiz.result(answers))
        st.rerun()                     # a full redraw closes the quiz and shows the new points


def _factor_rows(points, weights, used_equal):
    """One row per factor: name + tooltip, points box, description, weight."""
    pct = display_percents(weights)
    total = sum(points.values())
    # Each row sits in its own keyed container so the CSS can separate the factors on phones,
    # where Streamlit stacks the four columns (and hides the header row, which no longer fits).
    with st.container(key="frow_head"):
        head = st.columns([2.3, 1.4, 4.3, 2.4], vertical_alignment="bottom")
        for col, text in zip(head, ["FACTOR", "POINTS", "WHAT IT MEASURES", "WEIGHT %"]):
            col.html(f'<div class="fips-colhead">{text}</div>')

    for f in FACTORS:
        k = f["key"]
        arrow, words = DIRECTION_TAG[f["direction"]]
        c1, c2, c3, c4 = st.container(key=f"frow_{k}").columns([2.3, 1.4, 4.3, 2.4],
                                                              vertical_alignment="center")
        with c1:
            st.markdown(f"**{f['label']}** {arrow}", help=f["tooltip"])
        with c2:
            st.number_input(f"{f['label']} points", min_value=0, max_value=POINT_BUDGET, step=5,
                            format="%d", key=state.widget_key(k), on_change=state.on_points_change,
                            args=(k,), label_visibility="collapsed")
        with c3:
            st.html(f'<div class="fips-desc">{escape(f["description"])}<br>'
                    f'<span class="fips-dim">{arrow} {words} · UNIT: {escape(f["unit"])}</span></div>')
            if f["direction"] == "closer":
                st.slider("PREFERRED AVERAGE TEMPERATURE (°F)", min_value=CLIMATE_PREF["min"],
                          max_value=CLIMATE_PREF["max"], step=CLIMATE_PREF["step"],
                          key=state.TEMP_WIDGET, on_change=state.on_temp_change, format="%d°F",
                          help="Counties whose 2015-2024 average temperature is closest to this "
                               "score highest on CLIMATE.")
        with c4:
            share_txt = "EQUAL" if used_equal else f"{points[k]} / {total} PTS"
            st.html(f"""<div class="fips-weight">
                <div class="fips-weight-num">{pct[k]:.1f}%</div>
                <div class="fips-bar"><span style="width:{pct[k]:.1f}%"></span></div>
                <div class="fips-dim fips-small">{share_txt}</div></div>""")

    t1, _, _, t4 = st.columns([2.3, 1.4, 4.3, 2.4])
    t1.html('<div class="fips-colhead">TOTAL</div>')
    t4.html(f'<div class="fips-weight"><div class="fips-weight-num">'
            f'{sum(pct.values()):.1f}%</div></div>')
    st.caption("WEIGHT = A FACTOR'S POINTS ÷ ALL POINTS YOU ALLOCATED. Percentages are rounded to "
               "0.1% so the column adds to exactly 100.0%; the fit score uses the exact fractions "
               "shown under each percentage.")


def input_panel():
    """Draw the whole panel and return the answers: (points, temp, weights, used_equal)."""
    state.sync_widgets()
    points, temp, weights, used_equal = state.current()
    with st.container(border=True, key="panel_input"):
        panel_head(f"ALLOCATE {POINT_BUDGET} POINTS", "HOVER (?) FOR DETAILS · ▼ = LOWER IS BETTER (INVERTED)")
        _status_strip(points, used_equal)
        _controls()
        _factor_rows(points, weights, used_equal)
    return points, temp, weights, used_equal
