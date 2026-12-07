"""Stage 6 checks of the ranking table, run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_ranking.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib.data import load_counties, split_by_blanks  # noqa: E402
from lib.factors import FACTORS, PRESETS  # noqa: E402
from lib.ranking import filter_rows  # noqa: E402
from lib.scoring import score_counties  # noqa: E402


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


scored, excluded, _ = split_by_blanks(load_counties())
table, _, _ = score_counties(scored, PRESETS["BALANCED"]["points"], 60)
table = table.merge(scored[["GEOID", "state_name"]], on="GEOID")

print("1. Search rules")
r = filter_rows(table, "benton")
check(f"'benton' finds {len(r)} scored Benton counties incl. Benton County, AR",
      "Benton County, AR" in set(r["name"]))
r = filter_rows(table, "AR")
check(f"'AR' = exactly the {len(r)} scored Arkansas counties", set(r["state"]) == {"AR"})
check("'arkansas' gives the same counties as 'AR'", set(filter_rows(table, "arkansas")["GEOID"]) == set(r["GEOID"]))
check("'Benton County, AR' finds exactly one county", len(filter_rows(table, "Benton County, AR")) == 1)
check("ranks are kept from the full ranking (not renumbered)",
      filter_rows(table, "benton county, ar")["rank"].iloc[0] == table.set_index("GEOID").loc["05007", "rank"])
ex = excluded.assign(state_name=excluded["state_name"].fillna(""))
r = filter_rows(ex, "fairfield")
check("'fairfield' finds excluded counties with the factors they miss",
      len(r) > 0 and r["missing"].str.len().gt(0).all())

print("2. The table on the page")
at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
at.run()
check("no errors", not at.exception)
df = at.dataframe[0].value
check(f"TOP 10 shows 10 rows", len(df) == 10)
need = ["rank", "move", "name", "fit"] + [c for f in FACTORS for c in (f["column"], f"pct_{f['key']}")]
check("columns: rank, move, county, fit, and value + percentile for all 7 factors", list(df.columns) == need)
check("rows are in rank order 1-10", list(df["rank"]) == list(range(1, 11)))
at.segmented_control(key="rank_size").set_value("TOP 50").run()
check("TOP 50 shows 50 rows", len(at.dataframe[0].value) == 50)
at.text_input(key="search").set_value("TX").run()
df = at.dataframe[0].value
check(f"search 'TX' with TOP 50 shows only Texas ({len(df)} rows)", df["name"].str.endswith(", TX").all())
at.text_input(key="search").set_value("zzzz").run()
check("a search with no match shows a message, not an error", not at.exception)

print("\nALL RANKING CHECKS PASSED")
