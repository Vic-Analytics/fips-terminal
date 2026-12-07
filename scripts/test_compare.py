"""Stage 7 checks of the comparison page (F2 COMPARE), run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_compare.py

Loads the app with Streamlit's own test runner, opens F2 COMPARE, picks counties,
and checks what is on screen against numbers computed straight from the engine.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib.compare import winner  # noqa: E402
from lib.data import load_counties, split_by_blanks  # noqa: E402
from lib.factors import BY_KEY, PRESETS  # noqa: E402
from lib.scoring import score_counties  # noqa: E402

APP = str(ROOT / "app.py")
BENTON_AR, DALLAS, BENTON_IN = "05007", "48113", "18007"


def screen(at):
    """All the custom HTML on the page, as one string."""
    return " ".join(str(h.proto.body) for h in at.get("html"))


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


def open_compare():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    at.switch_page("views/compare.py").run()
    return at


# The engine's own numbers, to check the page against.
df = load_counties()
scored, excluded, _ = split_by_blanks(df)
table, _, _ = score_counties(scored, PRESETS["BALANCED"]["points"], 60)
row = table.set_index("GEOID")

print("1. Default page: Benton County, AR vs Dallas County, TX")
at = open_compare()
s = screen(at)
check("no errors", not at.exception)
check("pickers start on Benton (A) and Dallas (B)",
      at.selectbox(key="w_cmp_a").value == BENTON_AR and at.selectbox(key="w_cmp_b").value == DALLAS)
check(f"Benton fit {row.loc[BENTON_AR, 'fit']:.1f} shown, matches the engine", f"{row.loc[BENTON_AR, 'fit']:.1f}" in s)
check(f"Dallas fit {row.loc[DALLAS, 'fit']:.1f} shown, matches the engine", f"{row.loc[DALLAS, 'fit']:.1f}" in s)
check(f"Benton rank {int(row.loc[BENTON_AR, 'rank'])} of {len(table):,}",
      f"RANK <b>{int(row.loc[BENTON_AR, 'rank'])}</b> OF {len(table):,}" in s)
check("every factor label is in the table", all(f["label"] in s for f in BY_KEY.values()))
check("units shown ($/mo for rent)", "$1,607/mo" in s or "/mo" in s)

print("2. Winner logic follows each factor's direction")
check("RENT (lower is better): $1,000 beats $2,000", winner(BY_KEY["rent"], 1000, 2000, 60) == "A")
check("JOB GROWTH (higher is better): +5% beats +2%", winner(BY_KEY["jobgrowth"], 2, 5, 60) == "B")
check("CLIMATE (closer to 60°F): 62°F beats 50°F", winner(BY_KEY["climate"], 62, 50, 60) == "A")
check("CLIMATE (closer to 72°F): 70°F beats 62°F", winner(BY_KEY["climate"], 62, 70, 72) == "B")
check("equal values are a TIE", winner(BY_KEY["disaster"], 3, 3, 60) == "TIE")
check("a blank value has no winner", winner(BY_KEY["rent"], float("nan"), 900, 60) is None)
a_rent, b_rent = row.loc[BENTON_AR, "rent_2026_09"], row.loc[DALLAS, "rent_2026_09"]
check(f"Benton wins RENT on screen (${a_rent:,.0f} vs ${b_rent:,.0f})",
      a_rent < b_rent and "◀ Benton County, AR" in s)

print("3. SWAP")
next(b for b in at.button if "SWAP" in b.label).click().run()
check("A is now Dallas and B is Benton",
      at.selectbox(key="w_cmp_a").value == DALLAS and at.selectbox(key="w_cmp_b").value == BENTON_AR)
check("no errors", not at.exception)

print("4. The same county picked twice")
at.selectbox(key="w_cmp_b").set_value(DALLAS).run()
s = screen(at)
check("friendly warning, no error", "SAME COUNTY PICKED TWICE" in s and not at.exception)
check("no comparison table drawn", '<table class="fips-cmp">' not in s)

print("5. A county left out of the ranking for blanks")
at.selectbox(key="w_cmp_b").set_value(BENTON_IN).run()
s = screen(at)
missing = excluded.set_index("GEOID").loc[BENTON_IN, "missing"]
check("no errors", not at.exception)
check(f"card says NOT RANKED: missing {missing}", f"NOT RANKED: missing {missing}" in s)
check("blank cells show — and the fit row has no winner", "— (blank value)" in s and "a county is not ranked" in s)
check("its label in the picker says NOT RANKED",
      "NOT RANKED" in at.selectbox(key="w_cmp_b").format_func(BENTON_IN))

print("6. The picks survive a page switch, and weights carry over from F1")
at.switch_page("views/rank.py").run()
next(b for b in at.button if b.label == "CAREER LAUNCH").click().run()
at.switch_page("views/compare.py").run()
s = screen(at)
career, _, _ = score_counties(scored, PRESETS["CAREER LAUNCH"]["points"], 60)
dallas_fit = career.set_index("GEOID").loc[DALLAS, "fit"]
check("picks kept (Dallas vs Benton, IN)",
      at.selectbox(key="w_cmp_a").value == DALLAS and at.selectbox(key="w_cmp_b").value == BENTON_IN)
check(f"Dallas fit updates to {dallas_fit:.1f} under CAREER LAUNCH", f"{dallas_fit:.1f}" in s)
check("weights column shows FINANCE JOBS 35.0%", "35.0%" in s)

print("\nALL COMPARISON CHECKS PASSED")
