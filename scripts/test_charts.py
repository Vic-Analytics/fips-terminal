"""Stage 8 checks of the charts (F3 CHARTS) and the map (F4 MAP), run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_charts.py

Part 1 builds each figure straight from the engine and checks what it plots.
Part 2 opens the pages with Streamlit's test runner and checks they draw without errors.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib import charts  # noqa: E402
from lib.compare import county_card  # noqa: E402
from lib.data import DATA_DIR, load_counties, split_by_blanks  # noqa: E402
from lib.factors import FACTORS, PRESETS  # noqa: E402
from lib.scoring import score_counties  # noqa: E402

APP = str(ROOT / "app.py")


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


def titled(fig):
    """The chart has a title and both axes have a title."""
    lay = fig.layout
    return bool(lay.title.text) and bool(lay.xaxis.title.text) and bool(lay.yaxis.title.text)


df = load_counties()
scored, excluded, _ = split_by_blanks(df)
points = PRESETS["CAREER LAUNCH"]["points"]
table, weights, _ = score_counties(scored, points, 60)

print("1. Stacked bar: what makes up the fit score")
fig = charts.contribution_bar(table, weights, 10)
bars = [t for t in fig.data if t.type == "bar"]
check("one piece per factor, in the factor order", [t.name for t in bars] == [f["label"] for f in FACTORS])
check("each factor keeps its own color", [t.marker.color for t in bars] == [charts.FACTOR_COLORS[f["key"]] for f in FACTORS])
total = [sum(t.x[i] for t in bars) for i in range(10)]
fits = list(table["fit"].head(10).iloc[::-1])
check("the pieces of every bar add up to its fit score",
      all(abs(a - b) < 1e-9 for a, b in zip(total, fits)))
check("rank 1 is the top bar", bars[0].y[-1].startswith("#1 "))
check("title and axis labels, with units", titled(fig) and "0-100" in fig.layout.xaxis.title.text)
check("TOP 25 gives 25 bars", len(charts.contribution_bar(table, weights, 25).data[0].y) == 25)

print("2. Two counties' percentiles")
a, b = county_card("05007", df, table, excluded), county_card("48113", df, table, excluded)
fig = charts.comparison_bars(a, b, 60)
check("two series: A amber, B cyan",
      [t.marker.color for t in fig.data] == [charts.AMBER, charts.CYAN] and fig.data[0].name.startswith("A: Benton"))
check("7 factors each", all(len(t.x) == len(FACTORS) for t in fig.data))
check("bar lengths are the engine's percentiles",
      list(fig.data[0].x) == [a["pct"][f["key"]] for f in FACTORS])
check("percentile axis runs 0-100", tuple(fig.layout.xaxis.range) == (0, 100))
check("title and axis labels", titled(fig))
benton_in = county_card("18007", df, table, excluded)
check("an unranked county is left out (one series)", len(charts.comparison_bars(a, benton_in, 60).data) == 1)

print("3. The map")
geo = json.loads((DATA_DIR / "counties.geojson").read_text(encoding="utf-8"))
ids = {f["id"] for f in geo["features"]}
check(f"boundary file has a shape for every county ({len(ids):,})", ids == set(df["GEOID"]))
fig = charts.fit_map(table, excluded, geo, highlight=list(table["GEOID"].head(10)))
gray, shaded, top = fig.data
check(f"gray layer = the {len(excluded):,} unranked counties", len(gray.locations) == len(excluded))
check(f"shaded layer = the {len(table):,} ranked counties, colored by fit",
      len(shaded.locations) == len(table) and list(shaded.z) == list(table["fit"]))
check("color scale covers every fit score", shaded.zmin <= table["fit"].min() and shaded.zmax >= table["fit"].max())
check("dark to amber", shaded.colorscale[-1][1] == charts.AMBER)
check("top 10 outlined", len(top.locations) == 10 and set(top.locations) == set(table["GEOID"].head(10)))
check("map has a title", bool(fig.layout.title.text))

print("4. The pages draw without errors")
at = AppTest.from_file(APP, default_timeout=90)
at.run()
next(btn for btn in at.button if btn.label == "CAREER LAUNCH").click().run()
for page, n_charts in [("views/charts.py", 2), ("views/map.py", 1)]:
    at.switch_page(page).run()
    check(f"{page}: no errors, {n_charts} chart(s)", not at.exception and len(at.get("plotly_chart")) == n_charts)
at.switch_page("views/charts.py").run()
at.selectbox(key="w_cmp_b").set_value("05007").run()
html = " ".join(str(h.proto.body) for h in at.get("html"))
check("same county twice: warning and only the stacked bar",
      "SAME COUNTY PICKED TWICE" in html and len(at.get("plotly_chart")) == 1 and not at.exception)
at.selectbox(key="w_cmp_b").set_value("18007").run()
html = " ".join(str(h.proto.body) for h in at.get("html"))
check("unranked county B: note and the chart still draws",
      "IS NOT RANKED" in html and len(at.get("plotly_chart")) == 2 and not at.exception)

print("\nALL CHART CHECKS PASSED")
