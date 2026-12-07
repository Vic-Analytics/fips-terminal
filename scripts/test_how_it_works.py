"""Stage 9 checks of the "How this works" page (F5), run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_how_it_works.py

Checks that every count on the page comes from the data, and that the worked example
(the fit score done by hand) matches the engine for many counties and weight settings.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib import method  # noqa: E402
from lib.data import load_counties, split_by_blanks  # noqa: E402
from lib.factors import KEYS, PRESETS  # noqa: E402
from lib.scoring import score_counties, weights_from_points  # noqa: E402

APP = str(ROOT / "app.py")


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


def screen(at):
    return " ".join(str(h.proto.body) for h in at.get("html"))


df = load_counties()
scored, excluded, blank_counts = split_by_blanks(df)
cov = method.coverage(df, scored, excluded, blank_counts)

print("1. Counts come from the data")
check(f"scored + left out = all counties ({cov['scored']:,} + {cov['excluded']:,} = {cov['total']:,})",
      cov["scored"] + cov["excluded"] == cov["total"] == len(df))
check("the blank-set table adds up to the left-out count", cov["reasons"].sum() == cov["excluded"])
check(f"every left-out county lacks rent ({cov['rent_among']:,})", cov["rent_among"] == cov["excluded"])
check(f"left out for rent only: {cov['only_rent']:,}",
      cov["only_rent"] == int((excluded["missing"] == "RENT").sum()))
check(f"Connecticut {cov['ct']} and Puerto Rico {cov['pr']} all left out",
      cov["ct"] == int((df["state"] == "CT").sum()) and cov["pr"] == int((df["state"] == "PR").sum()))
src = (ROOT / "views" / "how_it_works.py").read_text(encoding="utf-8")
check("no count is typed into the page's code",
      not any(f"{v:,}" in src for v in (cov["scored"], cov["excluded"], cov["total"], cov["only_rent"])))

print("2. The worked example matches the engine")
cases = [("BALANCED", 60), ("CAREER LAUNCH", 60), ("SUNSEEKER", 72), ("SAVER", 45)]
for preset, temp in cases:
    pts = PRESETS[preset]["points"]
    table, weights, _ = score_counties(scored, pts, temp)
    picks = list(table["GEOID"].iloc[[0, 1, len(table) // 2, -1]]) + ["05007"]
    worst = max(abs(s - f) for s, f in (method.worked_example(table, scored, g, weights, temp)[1:]
                                       for g in picks))
    check(f"{preset} at {temp}°F: #1, #2, middle, last and Benton all match (largest gap {worst:.1e})",
          worst < 1e-9)
zero = {k: 0 for k in KEYS}
table, weights, used_equal = score_counties(scored, zero, 60)
rows, total, fit = method.worked_example(table, scored, "05007", weights, 60)
check("0 points: equal weights of 1/7, and the sum still matches", used_equal and abs(total - fit) < 1e-9
      and all(abs(w - 1 / 7) < 1e-12 for w in rows["weight"]))
check("weights add to 1", abs(sum(weights_from_points(PRESETS["SAVER"]["points"])[0].values()) - 1) < 1e-12)

print("3. The page")
at = AppTest.from_file(APP, default_timeout=90)
at.run()
at.switch_page("views/how_it_works.py").run()
s = screen(at)
check("no errors", not at.exception)
check("says how many are scored and left out",
      f"{cov['scored']:,} are scored" in s and f"{cov['excluded']:,} are left out" in s)
check("worked example: CHECK OK for Benton County, AR", "CHECK OK" in s and "Benton County, AR" in s)
check("sources, dates and links listed", len(at.dataframe[0].value) == len(KEYS)
      and at.dataframe[0].value["LINK"].str.startswith("https://").all())
at.selectbox(key="how_county").set_value(at.selectbox(key="how_county").options[0]).run()
check("pick the #1 county: still CHECK OK", "CHECK OK" in screen(at) and not at.exception)

at = AppTest.from_file(APP, default_timeout=90)
at.query_params.update({k: "0" for k in KEYS} | {"temp": "70"})
at.run()
at.switch_page("views/how_it_works.py").run()
s = screen(at)
check("a 0-points link: page says equal weights, shows 0.1429 and 70°F",
      "no points, so every factor counts equally" in s and "0.1429" in s and "70°F" in s)
check("and the worked example still checks out", "CHECK OK" in s and not at.exception)

print("\nALL HOW-THIS-WORKS CHECKS PASSED")
