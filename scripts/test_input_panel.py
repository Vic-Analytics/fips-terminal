"""Stage 5 checks of the 100-point input panel, run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_input_panel.py

Uses Streamlit's own test runner (streamlit.testing) to load the app, click buttons,
type into the points boxes and open shared links, then checks what is on screen.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib.factors import KEYS  # noqa: E402

APP = str(ROOT / "app.py")


def run(query=None):
    at = AppTest.from_file(APP, default_timeout=60)
    if query:
        at.query_params.update(query)
    at.run()
    return at


def screen(at):
    """All the custom HTML on the page, as one string."""
    return " ".join(str(h.proto.body) for h in at.get("html"))


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


print("1. A link with 0 points everywhere")
at = run({k: "0" for k in KEYS} | {"temp": "60"})
s = screen(at)
check("no errors", not at.exception)
check("warning: NO POINTS ALLOCATED, equal weights 14.3% each", "NO POINTS ALLOCATED" in s and "14.3% each" in s)
check("ranking still shows 10 counties", len(at.dataframe[0].value) == 10)
check("weight column adds to 100.0%", "100.0%" in s)

print("2. A bad link (points add to 130)")
at = run({"rent": "80", "jobmkt": "50"})
check("link refused with a reason, BALANCED used", "was not used" in screen(at)
      and at.number_input(key="w_rent").value == 15)

print("3. Presets, page switch, cap at 100, reset")
at = run()
next(b for b in at.button if b.label == "CAREER LAUNCH").click().run()
check("CAREER LAUNCH sets finance 35, rent 10",
      at.number_input(key="w_finance").value == 35 and at.number_input(key="w_rent").value == 10)
at.switch_page("views/compare.py").run()
check("COMPARE shows the weights strip with FINANCE JOBS 35.0%", "FINANCE JOBS <b>35.0%" in screen(at))
at.switch_page("views/rank.py").run()
check("points survive the page switch", at.number_input(key="w_finance").value == 35)
at.number_input(key="w_climate").set_value(70).run()
check("asking 70 on CLIMATE with 0 free keeps it at 0 and shows OVER BUDGET",
      at.number_input(key="w_climate").value == 0 and "OVER BUDGET" in screen(at))
next(b for b in at.button if b.label == "SUNSEEKER").click().run()
check("SUNSEEKER sets climate 45 and 72°F",
      at.number_input(key="w_climate").value == 45 and at.slider(key="w_temp").value == 72)
next(b for b in at.button if b.label == "RESET").click().run()
check("RESET returns to BALANCED and 60°F",
      at.number_input(key="w_rent").value == 15 and at.slider(key="w_temp").value == 60)

print("4. Every page opens without an error")
for page in ["views/compare.py", "views/charts.py", "views/map.py", "views/how_it_works.py", "views/rank.py"]:
    at.switch_page(page).run()
    check(page, not at.exception)

print("\nALL INPUT PANEL CHECKS PASSED")
