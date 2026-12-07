"""The comparison (F2 COMPARE, part 3 of the required five).

The visitor picks two counties. For every factor the table shows each county's value
(with units), its 0-100 percentile, and which county wins; above it, each county's fit
score and rank under the visitor's current weights. County A is amber, county B is cyan
(the same colors the charts use).

Any of the 3,222 counties can be picked. A county left out of the ranking for blank
values still shows the values it has, marked NOT RANKED, with "—" for the blanks.
"""
from html import escape

import pandas as pd
import streamlit as st

from lib.factors import FACTORS, fmt_value
from lib.inputs import DIRECTION_TAG
from lib.scoring import display_percents, goodness
from lib.ui import panel_head

DEFAULT_A, DEFAULT_B = "05007", "48113"      # Benton County, AR and Dallas County, TX


# ---- the two picks, kept across page switches (same pattern as lib/state.py) -------------
def _init(df):
    for key, default in (("cmp_a", DEFAULT_A), ("cmp_b", DEFAULT_B)):
        if key not in st.session_state or st.session_state[key] not in set(df["GEOID"]):
            st.session_state[key] = default
        st.session_state["w_" + key] = st.session_state[key]


def _on_pick(key):
    st.session_state[key] = st.session_state["w_" + key]


def _swap():
    st.session_state["cmp_a"], st.session_state["cmp_b"] = st.session_state["cmp_b"], st.session_state["cmp_a"]


# ---- one county's numbers ----------------------------------------------------------------
def county_card(geoid, df, table, excluded):
    """Everything the page shows about one county, scored or not."""
    row = df[df["GEOID"] == geoid].iloc[0]
    ranked = table[table["GEOID"] == geoid]
    card = {"geoid": geoid, "name": row["name"], "metro": row["cbsa_title"],
            "population": row["population_2024"], "values": {f["key"]: row[f["column"]] for f in FACTORS}}
    if len(ranked):
        r = ranked.iloc[0]
        card.update(ranked=True, fit=r["fit"], rank=int(r["rank"]),
                    pct={f["key"]: r[f"pct_{f['key']}"] for f in FACTORS},
                    contrib={f["key"]: r[f"contrib_{f['key']}"] for f in FACTORS})
    else:
        missing = excluded.loc[excluded["GEOID"] == geoid, "missing"]
        card.update(ranked=False, missing=missing.iloc[0] if len(missing) else "")
    return card


def winner(f, a_value, b_value, temp):
    """'A', 'B', 'TIE', or None when either value is blank. Uses the factor's direction."""
    if a_value != a_value or b_value != b_value:          # NaN check: a blank value
        return None
    ga, gb = goodness(pd.Series([a_value, b_value]), f["direction"], temp)
    return "TIE" if ga == gb else ("A" if ga > gb else "B")


# ---- drawing -------------------------------------------------------------------------------
def _card_html(card, side, n):
    pop = "—" if card["population"] != card["population"] else f"{int(card['population']):,}"
    metro = card["metro"] if isinstance(card["metro"], str) else "Not in a metro or micro area"
    if card["ranked"]:
        score = (f'<div class="fips-label">FIT SCORE (0-100), YOUR WEIGHTS</div>'
                 f'<div class="fips-cmp-fit" data-countup="{card["fit"]:.1f}" data-countup-key="cmp-{side}">{card["fit"]:.1f}</div>'
                 f'<div class="fips-dim">RANK <b>{card["rank"]:,}</b> OF {n:,}</div>')
    else:
        score = (f'<div class="fips-label">FIT SCORE</div><div class="fips-cmp-fit">—</div>'
                 f'<div class="fips-red">NOT RANKED: missing {escape(card["missing"])}</div>')
    return (f'<div class="fips-cmp-card side-{side.lower()}">'
            f'<div class="fips-cmp-tag">COUNTY {side}</div>'
            f'<div class="fips-cmp-name">{escape(card["name"])}</div>'
            f'<div class="fips-dim">{escape(metro)} · POP. 2024 {pop}</div>{score}</div>')


def _pct_cell(card, key, weight_pct, side):
    if not card["ranked"]:
        return '<td class="num fips-dim">—</td>'
    p, c = card["pct"][key], card["contrib"][key]
    return (f'<td class="num"><div>{p:.0f}</div>'
            f'<div class="fips-bar bar-{side}"><span style="width:{p:.0f}%"></span></div>'
            f'<div class="fips-dim fips-small">× {weight_pct:.1f}% = {c:.1f}</div></td>')


def comparison_table(a, b, weights, temp):
    pct_w = display_percents(weights)
    wins = {"A": 0, "B": 0, "TIE": 0}
    rows = []
    for f in FACTORS:
        k = f["key"]
        arrow, words = DIRECTION_TAG[f["direction"]]
        w = winner(f, a["values"][k], b["values"][k], temp)
        if w:
            wins[w] += 1
        win_txt = {"A": f'<span class="fips-amber">◀ {escape(a["name"])}</span>',
                   "B": f'<span class="fips-cyan">{escape(b["name"])} ▶</span>',
                   "TIE": '<span class="fips-dim">TIE</span>',
                   None: '<span class="fips-dim">— (blank value)</span>'}[w]
        a_cls = "win-a" if w == "A" else ""
        b_cls = "win-b" if w == "B" else ""
        pref = f" · YOUR PREFERENCE {temp}°F" if f["direction"] == "closer" else ""
        rows.append(
            f'<tr><td><b title="{escape(f["tooltip"])}">{f["label"]} {arrow}</b>'
            f'<div class="fips-dim fips-small">{escape(f["unit"])} · {words}{pref}</div></td>'
            f'<td class="num">{pct_w[k]:.1f}%</td>'
            f'<td class="num {a_cls}">{escape(fmt_value(k, a["values"][k]))}</td>{_pct_cell(a, k, pct_w[k], "a")}'
            f'<td class="num {b_cls}">{escape(fmt_value(k, b["values"][k]))}</td>{_pct_cell(b, k, pct_w[k], "b")}'
            f'<td>{win_txt}</td></tr>')
    fa = f'{a["fit"]:.1f}' if a["ranked"] else "—"
    fb = f'{b["fit"]:.1f}' if b["ranked"] else "—"
    rows.append(f'<tr class="total"><td><b>FIT SCORE (0-100)</b><div class="fips-dim fips-small">'
                f'sum of weight × percentile</div></td><td class="num">100.0%</td>'
                f'<td class="num fips-amber" colspan="2">{fa}</td><td class="num fips-cyan" colspan="2">{fb}</td>'
                f'<td>{_fit_winner(a, b)}</td></tr>')
    st.html(f"""<div class="fips-cmp-wrap"><table class="fips-cmp">
      <thead><tr><th>FACTOR</th><th class="num">YOUR WEIGHT</th>
        <th class="num th-a">A: VALUE</th><th class="num th-a">A: PCTL (0-100)</th>
        <th class="num th-b">B: VALUE</th><th class="num th-b">B: PCTL (0-100)</th><th>WINNER</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table></div>""")
    return wins


def _fit_winner(a, b):
    if not (a["ranked"] and b["ranked"]):
        return '<span class="fips-dim">— (a county is not ranked)</span>'
    if round(a["fit"], 1) == round(b["fit"], 1):
        return '<span class="fips-dim">TIE</span>'
    return (f'<span class="fips-amber">◀ {escape(a["name"])}</span>' if a["fit"] > b["fit"]
            else f'<span class="fips-cyan">{escape(b["name"])} ▶</span>')


def pickers(df, excluded):
    """The two county pickers and the SWAP button. F2 COMPARE and F3 CHARTS both use them,
    so the same two counties show on both pages. Returns (GEOID A, GEOID B), or None after
    showing a warning when the same county is picked twice."""
    _init(df)
    labels = dict(zip(df["GEOID"], df["name"]))
    unranked = set(excluded["GEOID"])
    options = sorted(df["GEOID"], key=lambda g: labels[g])

    def label(g):
        return labels[g] + ("  · NOT RANKED" if g in unranked else "")

    c1, c2, c3 = st.columns([5, 1, 5], vertical_alignment="bottom")
    c1.selectbox("COUNTY A (AMBER)", options, format_func=label, key="w_cmp_a",
                 on_change=_on_pick, args=("cmp_a",))
    c2.button("⇄ SWAP", on_click=_swap, help="Swap county A and county B.", width="stretch")
    c3.selectbox("COUNTY B (CYAN)", options, format_func=label, key="w_cmp_b",
                 on_change=_on_pick, args=("cmp_b",))

    ga, gb = st.session_state["cmp_a"], st.session_state["cmp_b"]
    if ga == gb:
        st.html(f'<div class="fips-alert is-amber">SAME COUNTY PICKED TWICE: {escape(labels[ga])} is both '
                f'A and B. Pick a different county B to see a comparison.</div>')
        return None
    return ga, gb


def compare_panel(df, table, excluded, weights, temp):
    """Pickers, the same-county check, the two cards and the side-by-side table.
    Returns (card A, card B) or None when the same county is picked twice."""
    n = len(table)
    with st.container(border=True, key="panel_compare_pick"):
        panel_head("PICK TWO COUNTIES", "TYPE TO SEARCH · ANY OF THE 3,222 COUNTIES")
        picked = pickers(df, excluded)
    if picked is None:
        return None
    ga, gb = picked

    a = county_card(ga, df, table, excluded)
    b = county_card(gb, df, table, excluded)
    with st.container(border=True, key="panel_compare"):
        panel_head("SIDE BY SIDE", "◀ AMBER = COUNTY A WINS · CYAN ▶ = COUNTY B WINS")
        st.html(f'<div class="fips-cmp-cards">{_card_html(a, "A", n)}{_card_html(b, "B", n)}</div>')
        wins = comparison_table(a, b, weights, temp)
        st.html(f'<div class="fips-cmp-summary"><span class="fips-amber">{escape(a["name"])}</span> wins '
                f'<b>{wins["A"]}</b> · <span class="fips-cyan">{escape(b["name"])}</span> wins <b>{wins["B"]}</b>'
                f' · ties <b>{wins["TIE"]}</b> of {len(FACTORS)} factors. Winning more factors does not always '
                f'mean a higher fit score: the fit score weights each factor by your points.</div>')
        st.html('<div class="fips-legend"><span><b>PCTL</b> percentile 0-100 among the '
                f'{n:,} scored counties, 100 = best</span><span><b>× w% = pts</b> the factor\'s share of the '
                'fit score (weight × percentile)</span><span><b>▲</b> higher is better · <b>▼</b> lower is '
                'better (inverted) · <b>◆</b> closer to your preferred temperature</span>'
                '<span><b>—</b> blank value (the county is not ranked)</span></div>')
    return a, b
