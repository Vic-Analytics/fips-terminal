"""Stage 10 checks of the motion, sound and polish, run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_motion.py

The animations themselves run in the browser; these checks make sure the content they
animate is right and is already in the page without any script (so nothing depends on
JavaScript), that the reveal stays under 4 seconds, and that reduced motion is respected.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib import motion  # noqa: E402
from lib.data import load_counties, split_by_blanks  # noqa: E402
from lib.factors import PRESETS  # noqa: E402
from lib.scoring import rank_change_vs_equal, score_counties  # noqa: E402

APP = str(ROOT / "app.py")
JS = (ROOT / "assets" / "terminal.js").read_text(encoding="utf-8")
CSS = (ROOT / "assets" / "terminal.css").read_text(encoding="utf-8")


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


def screen(at):
    return " ".join(str(h.proto.body) for h in at.get("html"))


def boot_html(at):
    return next(str(h.proto.body) for h in at.get("html") if 'class="fips-boot ' in str(h.proto.body))


df = load_counties()
scored, excluded, _ = split_by_blanks(df)
table, _, _ = score_counties(scored, PRESETS["BALANCED"]["points"], 60)
moves = rank_change_vs_equal(table, scored, 60)

print("1. Timing, reduced motion, and the JavaScript file")
last = max(motion.CARD_DELAYS.values()) + 0.5          # #1 appears last and its animation lasts 0.5 s
check(f"the reveal ends after {last:.1f} s (under 4 s)", last < 4)
check("#5 appears first and #1 last", sorted(motion.CARD_DELAYS, key=motion.CARD_DELAYS.get) == [5, 4, 3, 2, 1])
check("CSS stops all animation for reduced-motion visitors",
      re.search(r"prefers-reduced-motion: reduce\)\s*{\s*\*, \*::before, \*::after { animation: none !important",
                CSS) is not None)
check("JS skips the count-up for reduced-motion visitors", "prefers-reduced-motion: reduce" in JS)
check("no HTML tag anywhere in terminal.js (a tag stops the whole script)",
      re.search(r"</?[a-zA-Z!]", JS) is None)        # a tag starts with < then a letter
check("sound is made in code (Web Audio), no audio files", "createOscillator" in JS
      and not re.search(r"\.(mp3|wav|ogg)\b", JS))
check("sound is off unless the visitor turned it on", 'localStorage.getItem("fips-sound") === "on"' in JS)

print("2. First visit to F1: the reveal, with everything already in the page")
at = AppTest.from_file(APP, default_timeout=90)
at.run()
b = boot_html(at)
check("no errors", not at.exception)
check("the reveal plays on the first visit", 'class="fips-boot booting"' in b)
for r in table.head(5).itertuples():
    check(f"#{r.rank} {r.name} {r.fit:.1f} is in the page before any script runs",
          f'data-rank="{r.rank}"' in b and r.name in b and f">{r.fit:.1f}<" in b)
check("SKIP ANIMATION button present", "data-fips-skip" in b)
check("the log shows the counts from the data",
      f"{len(scored):,} SCORED · {len(excluded):,} LEFT OUT" in b)

print("3. After that it stands still, and RUN ANALYSIS replays it")
next(btn for btn in at.button if btn.label == "SAVER").click().run()
b = boot_html(at)
check("the next click shows the cards without the reveal", 'class="fips-boot static"' in b)
saver, _, _ = score_counties(scored, PRESETS["SAVER"]["points"], 60)
check(f"the cards follow the new weights (#1 is now {saver['name'].iloc[0]})",
      'data-rank="1"' in b and saver["name"].iloc[0] in b)
at.button(key="run_analysis").click().run()
b = boot_html(at)
check("RUN ANALYSIS plays it again", 'class="fips-boot booting"' in b and 'data-run="1"' in b)

print("4. Ticker tape, sound button and status bar on every page")
at = AppTest.from_file(APP, default_timeout=90)
at.run()
for page in ["views/rank.py", "views/compare.py", "views/charts.py", "views/map.py", "views/how_it_works.py"]:
    at.switch_page(page).run()
    s = screen(at)
    tape = next(str(h.proto.body) for h in at.get("html") if "fips-ticker" in str(h.proto.body))
    check(f"{page}: ticker with 20 counties (twice, for the loop), sound button, no errors",
          tape.count('class="tk"') == 2 * motion.TICKER_N and "data-fips-sound" in s and not at.exception)
first = table.iloc[0]
m = int(moves.iloc[0])
arrow = f"▲{m}" if m > 0 else (f"▼{-m}" if m < 0 else "=")
check(f"ticker #1 shows {first['name']} {first['fit']:.1f} {arrow} (places vs equal weights)",
      f"<b>#1</b> {first['name'].upper()} <span class=\"fit\">{first['fit']:.1f}</span>" in tape and arrow in tape)
s = screen(at)
check("status bar counts carry their count-up values",
      f'data-countup="{len(scored)}"' in s and f'data-countup="{len(excluded)}"' in s)

print("\nALL MOTION CHECKS PASSED")
