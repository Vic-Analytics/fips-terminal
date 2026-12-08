"""Stage 11: the final QA checklist, run without a browser.

Run from the project root:  .venv/Scripts/python scripts/qa_final.py

One section per item on the Stage 11 list:
  1. a fresh visit (what a private window sees)      6. weights match the answers
  2. all points at 0                                  7. the fit score matches the methodology
  3. the same county twice                            8. labels and units
  4. a county with blanks                             9. the repository: public files only
  5. a shared URL                                    10. the CSV download of the ranking
Item 7 rebuilds every fit score from data/counties.csv with its own few lines of numpy,
without lib/scoring.py, and compares them with what the page shows.
The live-site checks (private window, real phone) are in output/stage11_qa_report.md.
"""
import ast
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.runtime.memory_media_file_storage import MemoryMediaFileStorage  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from lib.factors import FACTORS, KEYS, PRESETS  # noqa: E402

APP = str(ROOT / "app.py")
PAGES = ["views/rank.py", "views/compare.py", "views/charts.py", "views/map.py", "views/how_it_works.py"]
results = []


def check(name, ok):
    results.append((name, ok))
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


def screen(at):
    return " ".join(str(h.proto.body) for h in at.get("html"))


def open_app(query=None):
    at = AppTest.from_file(APP, default_timeout=120)
    if query:
        at.query_params.update(query)
    at.run()
    return at


def weights_on_screen(at):
    """The WEIGHT % column of the input panel, top to bottom (the 7 factor rows, not the TOTAL)."""
    return [float(x) for x in re.findall(r'fips-weight-num">([\d.]+)%<', screen(at))][:len(KEYS)]


def full_ranking(at):
    at.segmented_control(key="rank_size").set_value("ALL").run()
    return at.dataframe[0].value


# ---- an independent fit score: plain numpy, straight from the CSV ---------------------------
raw = pd.read_csv(ROOT / "data" / "counties.csv", dtype={"GEOID": str})
complete = raw.dropna(subset=[f["column"] for f in FACTORS]).reset_index(drop=True)


def independent_fit(points, temp):
    """Fit score of every complete county: sum over factors of (points / total) x percentile,
    percentile = 100 x (other counties it beats or ties) / (n - 1)."""
    total = sum(points.values())
    n = len(complete)
    fit = np.zeros(n)
    for f in FACTORS:
        v = complete[f["column"]].to_numpy(float)
        good = {"higher": v, "lower": -v, "closer": -np.abs(v - temp)}[f["direction"]]
        beats_or_ties = np.searchsorted(np.sort(good), good, side="right") - 1
        weight = points[f["key"]] / total if total else 1 / len(FACTORS)
        fit += weight * 100 * beats_or_ties / (n - 1)
    return pd.Series(fit, index=complete["county"] + ", " + complete["state"])


print("1. A fresh visit (what a private window sees)")
at = open_app()
check("no errors on F1", not at.exception)
check("starts on BALANCED with no share-link note",
      at.number_input(key="w_rent").value == 15 and "was not used" not in screen(at))
check("sound starts OFF", "SOUND: OFF" in screen(at))
for page in PAGES:
    at.switch_page(page).run()
    check(f"{page} opens without an error", not at.exception)

print("2. All points at 0")
at = open_app()
for k in KEYS:
    at.number_input(key=f"w_{k}").set_value(0).run()
s = screen(at)
check("typing 0 in every box: warning shown", "NO POINTS ALLOCATED" in s and not at.exception)
check("weights fall back to equal: 1/7 each (14.3% or 14.2% after rounding), column adds to 100.0%",
      all(abs(w - 100 / 7) < 0.1 for w in weights_on_screen(at)) and abs(sum(weights_on_screen(at)) - 100) < 1e-6)
table = full_ranking(at)
ind = independent_fit({k: 0 for k in KEYS}, 60)
check("the ranking still has all scored counties, scored with equal weights",
      len(table) == len(complete) and np.allclose(table.set_index("name")["fit"].sort_index(), ind.sort_index()))
for page in PAGES[1:]:
    at.switch_page(page).run()
    check(f"0 points, {page}: no error", not at.exception)

print("3. The same county twice")
at = open_app()
for page in ["views/compare.py", "views/charts.py"]:
    at.switch_page(page).run()
    at.selectbox(key="w_cmp_b").set_value("05007").run()
    check(f"{page}: friendly warning, no error, no comparison drawn",
          "SAME COUNTY PICKED TWICE" in screen(at) and not at.exception
          and '<table class="fips-cmp">' not in screen(at))
    at.selectbox(key="w_cmp_b").set_value("48113").run()

print("4. A county with blanks (Benton County, IN: no rent value)")
at = open_app()
at.text_input(key="search").set_value("benton").run()
check("F1 search: Benton County, IN is not in the table, and a note names it",
      "Benton County, IN" not in set(at.dataframe[0].value["name"]) and "Benton County, IN" in screen(at))
at.switch_page("views/compare.py").run()
at.selectbox(key="w_cmp_b").set_value("18007").run()
check("F2: card says NOT RANKED: missing RENT, blanks show —, no error",
      "NOT RANKED: missing RENT" in screen(at) and "— (blank value)" in screen(at) and not at.exception)
at.switch_page("views/charts.py").run()
check("F3: note that it has no percentiles, chart still drawn",
      "IS NOT RANKED" in screen(at) and len(at.get("plotly_chart")) == 2 and not at.exception)
at.switch_page("views/map.py").run()
gray = json.loads(at.get("plotly_chart")[0].proto.spec)["data"][0]
check("F4: it is in the gray NOT RANKED layer of the map", "18007" in gray["locations"])

print("5. A shared URL")
at = open_app()
next(b for b in at.button if b.label == "CAREER LAUNCH").click().run()
at.slider(key="w_temp").set_value(68).run()
next(b for b in at.button if b.label == "SHARE SETTINGS").click().run()
link = {k: v[0] if isinstance(v, list) else v for k, v in at.query_params.items()}
first = at.dataframe[0].value.iloc[0]["name"]
check(f"SHARE SETTINGS writes the points and 68°F into the address ({len(link)} values)",
      link.get("finance") == "35" and link.get("temp") == "68")
fresh = open_app(link)
check("a new visitor opening that link gets the same points and temperature",
      all(fresh.number_input(key=f"w_{k}").value == PRESETS["CAREER LAUNCH"]["points"][k] for k in KEYS)
      and fresh.slider(key="w_temp").value == 68)
check(f"... and the same #1 county ({first})", fresh.dataframe[0].value.iloc[0]["name"] == first)
bad = open_app({"rent": "abc"})
check("a broken link is refused with a reason, not an error", "was not used" in screen(bad) and not bad.exception)

print("6. Weights match the answers")
answers = [{"rent": 37, "jobmkt": 0, "jobgrowth": 13, "momentum": 0, "disaster": 25, "finance": 25, "climate": 0},
           {"rent": 1, "jobmkt": 2, "jobgrowth": 3, "momentum": 4, "disaster": 5, "finance": 6, "climate": 7},
           {"rent": 10, "jobmkt": 10, "jobgrowth": 10, "momentum": 0, "disaster": 0, "finance": 0, "climate": 0},
           {"rent": 100, "jobmkt": 0, "jobgrowth": 0, "momentum": 0, "disaster": 0, "finance": 0, "climate": 0}]
for pts in answers:
    at = open_app({k: str(v) for k, v in pts.items()} | {"temp": "60"})
    total = sum(pts.values())
    shown = weights_on_screen(at)
    exact = [100 * pts[k] / total for k in KEYS]
    check(f"{total} points {list(pts.values())}: every weight = points / {total} (within rounding), "
          f"column = 100.0%",
          all(abs(a - b) < 0.1 for a, b in zip(shown, exact)) and abs(sum(shown) - 100) < 1e-6)
    at.switch_page("views/compare.py").run()
    strip = screen(at)
    check("   ... and the weights strip on the other pages shows the same numbers",
          all(f"{f['label']} <b>{w:.1f}%" in strip for f, w in zip(FACTORS, shown)))

print("7. The fit score matches the methodology (independent recomputation)")
for name, pts, temp in [("BALANCED", PRESETS["BALANCED"]["points"], 60),
                        ("SUNSEEKER", PRESETS["SUNSEEKER"]["points"], 72),
                        ("odd split", answers[1], 45)]:
    at = open_app({k: str(v) for k, v in pts.items()} | {"temp": str(temp)})
    table = full_ranking(at).set_index("name")
    ind = independent_fit(pts, temp)
    gap = (table["fit"] - ind.reindex(table.index)).abs().max()
    check(f"{name} at {temp}°F: all {len(table):,} fit scores on the page match (largest gap {gap:.1e})",
          len(table) == len(ind) and gap < 1e-9)
    order = ind.sort_values(ascending=False, kind="stable")
    check("   ... and the page is sorted by fit score, best first",
          table["fit"].is_monotonic_decreasing and table.index[0] == order.index[0])
benton = open_app({k: str(v) for k, v in {"rent": 25, "jobmkt": 10, "jobgrowth": 15, "momentum": 10,
                                          "disaster": 10, "finance": 20, "climate": 10}.items()} | {"temp": "60"})
bt = full_ranking(benton).set_index("name").loc["Benton County, AR"]
check(f"the Stage 3 hand check still holds: Benton County, AR = {bt['fit']:.3f} (67.749), rank {bt['rank']} (76)",
      round(bt["fit"], 3) == 67.749 and bt["rank"] == 76)

print("8. Labels and units")
at = open_app()
cfg = json.loads(at.dataframe[0].proto.columns)
for f in FACTORS:
    col = cfg[f["column"]]
    check(f"{f['label']}: table header names it with its unit ({col['label']}); input panel shows the unit",
          f["label"] in col["label"] and f["short_unit"] in col["label"] and f"UNIT: {f['unit']}" in screen(at))
check("lower-is-better factors are marked ▼ and 'inverted' in their header tooltip",
      all("▼" in cfg[f["column"]]["label"] and "INVERTED" in cfg[f["column"]]["help"]
          for f in FACTORS if f["direction"] == "lower"))
at.switch_page("views/charts.py").run()
specs = [json.loads(c.proto.spec)["layout"] for c in at.get("plotly_chart")]
at.switch_page("views/map.py").run()
specs += [json.loads(c.proto.spec)["layout"] for c in at.get("plotly_chart")]
check("every chart has a title; the two bar charts have both axis titles with units",
      all(sp.get("title", {}).get("text") for sp in specs)
      and all(sp["xaxis"]["title"]["text"] and sp["yaxis"]["title"]["text"] for sp in specs[:2])
      and "0-100" in specs[0]["xaxis"]["title"]["text"] and "0-100" in specs[1]["xaxis"]["title"]["text"])
at.switch_page("views/how_it_works.py").run()
src = at.dataframe[0].value
check("F5 lists every factor's unit, source, date and a link",
      list(src["UNIT"]) == [f["unit"] for f in FACTORS] and src["SOURCE"].str.len().gt(0).all()
      and src["DATE"].str.len().gt(0).all() and src["LINK"].str.startswith("https://").all())

print("9. The repository: public files only")
files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
check("has the code, data/counties.csv, the boundary file and a README",
      {"app.py", "data/counties.csv", "data/counties.geojson", "README.md", "requirements.txt"} <= set(files))
check("has no data_raw/, notes/, .venv/, secrets or .env",
      not [f for f in files if re.match(r"(data_raw|notes|\.venv|venv)/|\.env$|secrets\.toml$", f)])
biggest = max(files, key=lambda f: (ROOT / f).stat().st_size)
check(f"no file over 100 MB (largest: {biggest}, {(ROOT / biggest).stat().st_size / 1e6:.1f} MB)",
      (ROOT / biggest).stat().st_size < 100e6)
mods = set()
for f in files:
    if f.endswith(".py"):
        for node in ast.walk(ast.parse((ROOT / f).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                mods |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods.add(node.module.split(".")[0])
third_party = {m for m in mods if m not in sys.stdlib_module_names and m not in {"lib", "log_util"}}
reqs = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
pip_name = {"shapefile": "pyshp"}
check(f"every import is in requirements.txt ({', '.join(sorted(third_party))})",
      all(pip_name.get(m, m) + "==" in reqs for m in third_party))
code = " ".join((ROOT / f).read_text(encoding="utf-8") for f in files
               if f.endswith((".py", ".toml", ".js", ".css")) and f != "scripts/qa_final.py")
# A drive path is a lone letter, a colon, a slash and a name (C:\Users, D:/data); "/Users/" and
# "/home/" are Mac and Linux home folders. This file is skipped because it holds the pattern.
check("no absolute paths in the code (relative to each file only)",
      not re.search(r"(?<![A-Za-z])[A-Za-z]:[\\/][A-Za-z]|/Users/|/home/",
                    code.replace("https://", "").replace("http://", "")))

print("10. The CSV download of the ranking (F1)")
# The test runner keeps downloads in a hidden in-memory store. Record each file as the app hands
# it over, so the checks below read the exact bytes a visitor would download.
served = {}
_store = MemoryMediaFileStorage.load_and_get_id


def _keep(self, path_or_data, mimetype, kind, filename=None):
    if filename:
        served[filename] = path_or_data
    return _store(self, path_or_data, mimetype, kind, filename)


MemoryMediaFileStorage.load_and_get_id = _keep
pts, temp = PRESETS["SAVER"]["points"], 45
at = open_app({k: str(v) for k, v in pts.items()} | {"temp": str(temp)})
at.text_input(key="search").set_value("TX").run()          # the screen now shows Texas, TOP 10
MemoryMediaFileStorage.load_and_get_id = _store
btn = at.get("download_button")
check("F1 has one DOWNLOAD CSV button",
      len(btn) == 1 and btn[0].proto.label == "DOWNLOAD CSV" and not at.exception)
csv = pd.read_csv(io.BytesIO(served["fips_terminal_ranking.csv"]), dtype={"FIPS": str})
check(f"it holds the full ranking, {len(csv):,} counties, while the screen shows 10 Texas rows",
      len(csv) == len(complete) and csv["STATE"].nunique() > 1)
want = ["RANK", "COUNTY", "STATE", "FIPS", "FIT SCORE (0-100)"]
for f in FACTORS:
    best = f"closest to {temp} deg F" if f["direction"] == "closer" else "best"
    want += [f"{f['label']} ({f['unit']})", f"{f['label']} PERCENTILE (0-100, 100 = {best})"]
check("columns: rank, county, state, FIPS, fit score, then each factor's value and percentile, "
      "units in every name", list(csv.columns) == want)
names = csv["COUNTY"] + ", " + csv["STATE"]
geo = raw.set_index(raw["county"] + ", " + raw["state"])["GEOID"]
check("FIPS is 5-digit text with its leading zero (Benton County, AR = 05007) and matches the data",
      csv["FIPS"].str.fullmatch(r"\d{5}").all() and (csv["FIPS"].values == names.map(geo).values).all()
      and csv.loc[names == "Benton County, AR", "FIPS"].item() == "05007")
ind = independent_fit(pts, temp)
gap = np.abs(csv["FIT SCORE (0-100)"].values - ind.reindex(names).values).max()
check(f"fit scores use the visitor's weights (SAVER, {temp}°F), recomputed independently "
      f"(largest gap {gap:.1e}; the file rounds to 3 decimals, so up to 0.0005)", gap < 0.0005 + 1e-9)
check("rows are in rank order 1..n, best fit first",
      list(csv["RANK"]) == list(range(1, len(csv) + 1))
      and csv["FIT SCORE (0-100)"].is_monotonic_decreasing)
vals = complete.set_index(complete["county"] + ", " + complete["state"]).reindex(names)
check("each factor's value is the value in data/counties.csv",
      all(np.allclose(csv[f"{f['label']} ({f['unit']})"].values, vals[f["column"]].values)
          for f in FACTORS))
pct_cols = [c for c in csv.columns if "PERCENTILE" in c]
check("every percentile is between 0 and 100",
      bool(csv[pct_cols].ge(0).all().all() and csv[pct_cols].le(100).all().all()))

print(f"\nALL {len(results)} FINAL QA CHECKS PASSED")
