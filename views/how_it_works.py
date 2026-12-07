"""F5 HOW THIS WORKS: the data, how points become weights, how the fit score is computed,
and the caveats (part 5 of the required five).

Every number on this page is computed from data/counties.csv and the scoring engine
(lib/method.py), never typed in, so the page always agrees with the ranking.
"""
from html import escape

import pandas as pd
import streamlit as st

from lib import method, state, ui
from lib.factors import FACTORS, POINT_BUDGET, fmt_value
from lib.scoring import display_percents, score_counties

REPO = "https://github.com/Vic-Analytics/fips-terminal"
DIRECTION = {"higher": "▲ Higher is better", "lower": "▼ Lower is better (inverted)",
             "closer": "◆ Closer to your preferred temperature"}

df, scored, excluded, blank_counts = ui.get_data()
points, temp, weights, used_equal = state.current()
table, _, _ = score_counties(scored, points, temp)
cov = method.coverage(df, scored, excluded, blank_counts)
n = cov["scored"]


def prose(html):
    """Methodology text: sentence case, normal letter spacing (see .fips-prose in the CSS)."""
    st.html(f'<div class="fips-prose">{html}</div>')


def formula(text):
    st.html(f'<div class="fips-formula">{text}</div>')


# ---- in short ------------------------------------------------------------------------------------
with st.container(border=True, key="panel_how_intro"):
    ui.panel_head("HOW THIS WORKS", "EVERY NUMBER ON THIS PAGE IS COMPUTED FROM THE DATA")
    prose(f"""<p>FIPS TERMINAL ranks <b>{n:,}</b> US counties by how well they fit what you care about.
    You split {POINT_BUDGET} points across seven factors. Each county gets a percentile from 0 to 100 on
    every factor, where 100 is the best of the scored counties. Its <b>fit score</b> is the average of
    those percentiles, weighted by your points. A fit score of 100 would mean the county is the best
    on every factor you gave points to.</p>
    <ol>
      <li><b>Data.</b> Seven public data sets, one value per county per factor.</li>
      <li><b>Which counties.</b> A county is scored only if it has a value for all seven factors.</li>
      <li><b>Weights.</b> Your points are turned into shares that add up to 100%.</li>
      <li><b>Percentiles.</b> Every factor is put on the same 0-100 scale, flipped where lower is better.</li>
      <li><b>Fit score.</b> Weight × percentile, added up over the seven factors.</li>
    </ol>""")

# ---- 1 the data ----------------------------------------------------------------------------------
with st.container(border=True, key="panel_how_data"):
    ui.panel_head("1 · THE DATA", "SOURCES, UNITS AND DATES FROM ONE FACTOR CONFIG")
    prose(f"""<p>The spine is the Census Bureau's 2024 list of counties and county equivalents:
    <b>{cov['total']:,}</b> places, including Virginia's independent cities and Puerto Rico's municipios.
    Each data set is joined onto it by the county's 5-digit FIPS code (2-digit state + 3-digit county),
    kept as text so that Benton County, Arkansas stays <code>05007</code> and does not lose its
    leading zero. Every join is a left join onto the spine, so no county is lost while combining;
    a county a source does not cover simply gets a blank.</p>""")
    st.dataframe(
        pd.DataFrame({
            "FACTOR": [f["label"] for f in FACTORS],
            "WHAT IT MEASURES": [f["tooltip"] for f in FACTORS],
            "UNIT": [f["unit"] for f in FACTORS],
            "DIRECTION": [DIRECTION[f["direction"]] for f in FACTORS],
            "SOURCE": [f["source"] for f in FACTORS],
            "DATE": [f["date"] for f in FACTORS],
            "LINK": [f["url"] for f in FACTORS],
        }),
        hide_index=True, width="stretch", row_height=70,
        column_config={
            "FACTOR": st.column_config.TextColumn(pinned=True, width=150),
            "WHAT IT MEASURES": st.column_config.TextColumn(width=420),
            "SOURCE": st.column_config.TextColumn(width=320),
            "LINK": st.column_config.LinkColumn(display_text="OPEN SOURCE ↗", width=150),
        })
    prose("""<p>Four factors are built from two columns each:</p><ul>
      <li><b>JOB GROWTH</b> = (employed residents 2023 ÷ employed residents 2018 − 1) × 100.</li>
      <li><b>MOMENTUM</b> = net domestic migration July 2023-June 2024 ÷ 2024 population × 1,000.</li>
      <li><b>FINANCE JOBS</b> = finance and insurance businesses (NAICS 52) ÷ 2024 population × 10,000.
          A county that County Business Patterns covers but lists with no finance businesses counts as 0.</li>
      <li><b>CLIMATE</b> = the average of the 120 monthly mean temperatures from 2015 to 2024.</li>
    </ul>""")

# ---- 2 which counties are scored -----------------------------------------------------------------
with st.container(border=True, key="panel_how_blanks"):
    ui.panel_head("2 · WHICH COUNTIES ARE SCORED", "BLANK VALUES: COMPLETE COUNTIES ONLY")
    prose(f"""<p>A county is scored only if it has a value for <b>all seven</b> factors. Filling a
    blank with an average or a zero would invent data, and a county scored on fewer factors would not
    be comparable with the others. Of the {cov['total']:,} counties, <b>{n:,} are scored</b> and
    <b>{cov['excluded']:,} are left out</b> for at least one blank value. The scored counties are home
    to <b>{cov['pop_share']:.1f}%</b> of the people in the spine, because the counties left out are
    mostly small.</p>
    <p>Rent is what decides it: <b>{cov['rent_among']:,}</b> of the {cov['excluded']:,} counties left
    out have no rent value, and <b>{cov['only_rent']:,}</b> are missing nothing else. Zillow publishes
    county rents only where it has enough listings, which means metro and larger micro areas. The
    {cov['ct']} Connecticut planning regions are left out because Zillow, USDA, FEMA and NOAA still
    use Connecticut's 8 old counties, which do not match the 9 regions the Census Bureau uses since 2022.
    The {cov['pr']} Puerto Rico municipios are left out because several sources do not cover Puerto Rico.</p>""")
    blanks = pd.DataFrame({"FACTOR": [f["label"] for f in FACTORS],
                           "COUNTIES WITH A BLANK": [blank_counts[f["key"]] for f in FACTORS]})
    reasons = cov["reasons"].rename_axis("BLANK FACTORS").reset_index(name="COUNTIES LEFT OUT")
    c1, c2 = st.columns([2, 3])
    c1.dataframe(blanks, hide_index=True, width="stretch",
                 column_config={"COUNTIES WITH A BLANK": st.column_config.NumberColumn(format="%,d")})
    c2.dataframe(reasons, hide_index=True, width="stretch",
                 column_config={"COUNTIES LEFT OUT": st.column_config.NumberColumn(format="%,d")})
    prose(f"""<p>The left table counts blanks per factor; a county can be blank on several. The right
    table counts each left-out county once, by its exact set of blanks, and adds up to
    {cov['excluded']:,}. Left-out counties still appear on F2 COMPARE and on the map, marked
    NOT RANKED.</p>""")

# ---- 3 points to weights -------------------------------------------------------------------------
with st.container(border=True, key="panel_how_weights"):
    ui.panel_head("3 · FROM POINTS TO WEIGHTS", "YOUR CURRENT POINTS, LIVE")
    formula(f"weight of a factor = its points ÷ all points given out<br>"
            f"if no points are given out: every weight = 1 ÷ 7 (equal weights)")
    total = sum(points.values())
    pct = display_percents(weights)
    rows = "".join(
        f'<tr><td><b>{f["label"]}</b></td><td class="num">{points[f["key"]]}</td>'
        f'<td class="num">{points[f["key"]]} ÷ {total if total else "—"}</td>'
        f'<td class="num">{weights[f["key"]]:.4f}</td><td class="num">{pct[f["key"]]:.1f}%</td></tr>'
        for f in FACTORS)
    st.html(f"""<div class="fips-cmp-wrap"><table class="fips-cmp"><thead><tr><th>FACTOR</th>
      <th class="num">YOUR POINTS</th><th class="num">CALCULATION</th><th class="num">WEIGHT</th>
      <th class="num">SHOWN AS</th></tr></thead><tbody>{rows}
      <tr class="total"><td><b>TOTAL</b></td><td class="num">{total}</td><td></td>
      <td class="num">{sum(weights.values()):.4f}</td><td class="num">{sum(pct.values()):.1f}%</td></tr>
      </tbody></table></div>""")
    note = ("You have given out no points, so every factor counts equally." if used_equal else
            f"You have given out {total} of {POINT_BUDGET} points.")
    prose(f"""<p>{note} Only the shares matter: giving out fewer than {POINT_BUDGET} points does not
    shrink the fit score, because the weights are always divided by the points you did give out.
    20 points on RENT and 20 on CLIMATE with nothing else ranks the counties exactly like 50 and 50.</p>
    <p>The SHOWN AS column (the WEIGHT % on F1 RANK) is rounded to one decimal so that it adds up to exactly 100.0% (the tenths
    left over from rounding go to the weights that lost the most). The fit score always uses the
    exact weights in the WEIGHT column.</p>""")

# ---- 4 values to percentiles ---------------------------------------------------------------------
with st.container(border=True, key="panel_how_pct"):
    ui.panel_head("4 · FROM VALUES TO PERCENTILES", f"AMONG THE {n:,} SCORED COUNTIES")
    prose("""<p>The seven factors come in different units: dollars, percents, people, counts and
    degrees. To add them up, each is turned into a percentile from 0 to 100 among the scored
    counties. First the direction is set so that bigger is always better:</p><ul>
      <li><b>▲ Higher is better</b> (JOB GROWTH, MOMENTUM, FINANCE JOBS): the value is used as it is.</li>
      <li><b>▼ Lower is better</b> (RENT, JOB MARKET, DISASTER RISK): the value is flipped, so the
          cheapest rent or the lowest unemployment ranks best. These are marked "inverted".</li>
      <li><b>◆ Closer is better</b> (CLIMATE): the distance from your preferred temperature, flipped,
          so the county nearest your preference ranks best whether it is warmer or cooler.</li>
    </ul>""")
    formula(f"percentile = 100 × (other scored counties this county beats or ties) ÷ (scored counties − 1)<br>"
            f"           = 100 × (beats or ties) ÷ {n - 1:,}")
    prose(f"""<p>The best county on a factor beats or ties all {n - 1:,} others and gets 100; the
    worst gets 0. Counties with the same value share the higher percentile, so a tie never pushes a
    county down. Your preferred temperature is now <b>{temp}°F</b>.</p>""")

# ---- 5 the fit score ------------------------------------------------------------------------------
with st.container(border=True, key="panel_how_fit"):
    ui.panel_head("5 · THE FIT SCORE", "A WORKED EXAMPLE, DONE BY HAND FROM THE RAW VALUES")
    formula("fit score = weight<sub>RENT</sub> × percentile<sub>RENT</sub> + weight<sub>JOB MARKET</sub> × "
            "percentile<sub>JOB MARKET</sub> + ... + weight<sub>CLIMATE</sub> × percentile<sub>CLIMATE</sub><br>"
            "          = the sum of weight × percentile over the 7 factors")
    prose("""<p>Because the weights add up to 1 and every percentile is between 0 and 100, the fit
    score is also between 0 and 100. Counties are ranked by fit score, highest first; equal scores
    are listed in alphabetical order. Pick any scored county to see every step:</p>""")
    order = list(table["GEOID"])
    names = dict(zip(table["GEOID"], "#" + table["rank"].astype(str) + " " + table["name"]))
    default = order.index("05007") if "05007" in order else 0
    geoid = st.selectbox("COUNTY FOR THE WORKED EXAMPLE", order, index=default,
                         format_func=lambda g: names[g], key="how_county")
    rows, total_contrib, engine_fit = method.worked_example(table, scored, geoid, weights, temp)
    body = "".join(
        f'<tr><td><b>{r.label}</b></td><td class="num">{escape(fmt_value(r.key, r.value))}</td>'
        f'<td class="num">{r.beats_or_ties:,} of {n - 1:,}</td><td class="num">{r.pct:.2f}</td>'
        f'<td class="num">{r.weight:.4f}</td><td class="num fips-amber">{r.contrib:.2f}</td></tr>'
        for r in rows.itertuples())
    st.html(f"""<div class="fips-cmp-wrap"><table class="fips-cmp"><thead><tr><th>FACTOR</th>
      <th class="num">VALUE</th><th class="num">BEATS OR TIES</th><th class="num">PERCENTILE</th>
      <th class="num">WEIGHT</th><th class="num">WEIGHT × PERCENTILE</th></tr></thead><tbody>{body}
      <tr class="total"><td><b>FIT SCORE</b></td><td></td><td></td><td></td>
      <td class="num">{rows['weight'].sum():.4f}</td>
      <td class="num fips-amber"><b>{total_contrib:.2f}</b></td></tr></tbody></table></div>""")
    same = abs(total_contrib - engine_fit) < 1e-9
    st.html(f'<div class="fips-alert {"is-green" if same else "is-red"}">'
            f'{"CHECK OK" if same else "CHECK FAILED"}: the sum above is {total_contrib:.4f}; the ranking '
            f'shows {escape(names[geoid].split(" ", 1)[1])} with a fit score of {engine_fit:.4f}.</div>')

# ---- caveats ---------------------------------------------------------------------------------------
with st.container(border=True, key="panel_how_caveats"):
    ui.panel_head("CAVEATS", "READ BEFORE YOU PACK")
    prose(f"""<ul>
      <li><b>Percentiles show order, not distance.</b> Where many counties have similar values, a
          small difference (say $20 of rent) can be many percentiles; a county far ahead of all the
          others still gets only 100.</li>
      <li><b>The scores are relative.</b> A fit score compares a county with the other {n:,} scored
          counties. It is not a grade on an absolute scale, and it would shift if counties were added.</li>
      <li><b>Rural America is mostly missing.</b> {cov['excluded']:,} counties have no score, almost all
          for lack of a rent value. A small county with no score is not a bad fit; it just was not measured.</li>
      <li><b>The dates differ.</b> Rent is from 2026, jobs from 2023, migration from 2024, finance
          businesses from 2023 and temperature from 2015-2024. Each is the latest the source offered.</li>
      <li><b>DISASTER RISK counts declarations, not damage.</b> A declaration reflects a request for
          federal aid, so it partly measures how often a county asks. Statewide and tribal declarations
          are not counted, and COVID-19 declarations are left out because they named nearly every county
          at once and would tell counties apart by nothing.</li>
      <li><b>FINANCE JOBS counts businesses, not jobs.</b> Census hides employee counts in small counties
          to protect privacy, so the number of businesses is the complete measure. One large bank
          counts the same as one small insurance office.</li>
      <li><b>JOB MARKET and JOB GROWTH count where people live, not where they work.</b> Someone living
          in one county and working in the next is counted in the county where they live.</li>
      <li><b>An average temperature hides the seasons.</b> Two counties can share a 60°F average with
          very different summers and winters.</li>
      <li><b>A county is big.</b> Every value is a county-wide figure; neighborhoods inside one county
          can differ a lot, especially in large ones.</li>
    </ul>""")

# ---- rebuild it -----------------------------------------------------------------------------------
with st.container(border=True, key="panel_how_rebuild"):
    ui.panel_head("REBUILD IT", "CODE AND CLEANED DATA ARE PUBLIC")
    prose(f"""<p>The code and the cleaned data this site reads are in the public repository
    <a href="{REPO}" target="_blank">{REPO.removeprefix("https://")}</a>. The raw downloads are not in the
    repository because of their size; the scripts in <code>scripts/</code> rebuild
    <code>data/counties.csv</code> and <code>data/counties.geojson</code> from them, and every
    cleaning step and join is logged with its row counts. The engine's fit score for Benton County,
    Arkansas was checked against a spreadsheet built with ordinary formulas; <code>scripts/check_fit_score.py</code>
    repeats that check.</p>""")
