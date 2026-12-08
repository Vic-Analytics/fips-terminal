"""Checks of the optional quiz (F1) and the optional background music, run without a browser.

Run from the project root:  .venv/Scripts/python scripts/test_quiz_music.py

1. Every possible set of quiz answers gives whole points in steps of 5 that add to 100.
2. In the app: TAKE THE QUIZ opens the questions, SET MY POINTS waits until all are answered,
   then the normal panel shows the quiz's points, the weights match them, every box can still
   be edited, and F5 still says CHECK OK.
3. The point panel itself is unchanged: same labels, same ▼/▲/◆ arrows, same boxes.
4. Music: a toggle next to SOUND, off by default, kept in this browser, never started when the
   page opens, made with the Web Audio API (no audio files), and no HTML tag in terminal.js.
"""
import itertools
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from lib import quiz  # noqa: E402
from lib.data import load_counties, split_by_blanks  # noqa: E402
from lib.factors import CLIMATE_PREF, FACTORS, KEYS, POINT_BUDGET  # noqa: E402
from lib.inputs import DIRECTION_TAG  # noqa: E402
from lib.scoring import score_counties, weights_from_points  # noqa: E402

APP = str(ROOT / "app.py")
sys.stdout.reconfigure(encoding="utf-8")   # so ▲ ▼ ◆ print on Windows


def check(name, ok):
    print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    assert ok, name


def screen(at):
    return " ".join(str(h.proto.body) for h in at.get("html"))


def weights_on_screen(at):
    """The WEIGHT % column of the input panel (the 7 factor rows, not the TOTAL)."""
    return [float(x) for x in re.findall(r'fips-weight-num">([\d.]+)%<', screen(at))][:len(KEYS)]


print("1. The quiz math, for every possible set of answers")
combos = list(itertools.product(*[range(len(q["options"])) for q in quiz.QUESTIONS]))
bad, temps, distinct = [], set(), set()
for combo in combos:
    answers = {q["id"]: i for q, i in zip(quiz.QUESTIONS, combo)}
    points, temp = quiz.result(answers)
    if (sum(points.values()) != POINT_BUDGET or set(points) != set(KEYS)
            or any(v < 0 or v % quiz.STEP for v in points.values())):
        bad.append(combo)
    temps.add(temp)
    distinct.add(tuple(points.values()))
check(f"5-7 questions ({len(quiz.QUESTIONS)})", 5 <= len(quiz.QUESTIONS) <= 7)
check(f"all {len(combos):,} answer sets: points in steps of 5 that add to {POINT_BUDGET}", not bad)
check(f"every temperature answer is on the slider ({sorted(temps)})",
      all(CLIMATE_PREF["min"] <= t <= CLIMATE_PREF["max"] for t in temps))
check(f"the answers matter: {len(distinct):,} different point sets", len(distinct) > 100)
rent_first = {q["id"]: 0 for q in quiz.QUESTIONS} | {"q_momentum_rent": 2}
finance_first = {q["id"]: 0 for q in quiz.QUESTIONS} | {"q_rent_finance": 2}
pr, pf = quiz.result(rent_first)[0], quiz.result(finance_first)[0]
check(f"'keep my rent low' answers give RENT the most points ({pr})", max(pr, key=pr.get) == "rent")
check(f"'career first' answers give FINANCE JOBS more than RENT ({pf})", pf["finance"] > pf["rent"])

print("2. The quiz in the app (F1)")
at = AppTest.from_file(APP, default_timeout=120)
at.run()
before = dict(at.session_state["points"])
check("no errors on F1", not at.exception)
quiz_btn = [b for b in at.button if b.key == "btn_quiz"]
check("a TAKE THE QUIZ button is on F1", len(quiz_btn) == 1 and quiz_btn[0].label == "TAKE THE QUIZ")
check("the quiz is closed until it is asked for", not [r for r in at.radio if r.key.startswith("quiz_")])
at.button(key="btn_quiz").click().run()
radios = [r for r in at.radio if r.key.startswith("quiz_")]
check(f"pressing it shows the {len(quiz.QUESTIONS)} questions", len(radios) == len(quiz.QUESTIONS))
check("SET MY POINTS waits until every question is answered", at.button(key="quiz_set").disabled)
check("nothing changes while the quiz is open", dict(at.session_state["points"]) == before)
pick = {"q_rent_finance": 2, "q_jobs_weather": 0, "q_growth_disaster": 2, "q_momentum_rent": 1,
        "q_finance_any": 0, "q_weather_matters": 1, "q_temp": 3}
for q in quiz.QUESTIONS[:-1]:
    at.radio(key=f"quiz_{q['id']}").set_value(pick[q["id"]]).run()
check("6 of 7 answered: still waiting", at.button(key="quiz_set").disabled)
at.radio(key="quiz_q_temp").set_value(pick["q_temp"]).run()
want_points, want_temp = quiz.result(pick)
check("all answered: the button is ready and the points are previewed",
      not at.button(key="quiz_set").disabled and "YOUR POINTS" in screen(at))
at.button(key="quiz_set").click().run()
got = dict(at.session_state["points"])
check(f"SET MY POINTS sets the points {got}", got == want_points)
check(f"and the temperature ({want_temp}°F)", at.session_state["climate_pref"] == want_temp)
check("the quiz closes", not [r for r in at.radio if r.key.startswith("quiz_")] and not at.exception)
check("the normal boxes show the quiz's points",
      all(at.number_input(key=f"w_{k}").value == want_points[k] for k in KEYS))
check("the slider shows the quiz's temperature", at.slider(key="w_temp").value == want_temp)
w, _ = weights_from_points(want_points)
shown = weights_on_screen(at)
check(f"WEIGHT % matches points / total (shown {shown})",
      all(abs(s - w[k] * 100) <= 0.1 for s, k in zip(shown, KEYS)) and len(shown) == len(KEYS))
check("a note says the quiz set the points", "Points set by the quiz" in screen(at))
df = load_counties()
scored, _, _ = split_by_blanks(df)
table = score_counties(scored, want_points, want_temp)[0]
shown_top = at.dataframe[0].value
check(f"the ranking is the engine's ranking for these points (#1 {shown_top['name'].iloc[0]})",
      list(shown_top["fit"].round(6)) == list(table["fit"].head(len(shown_top)).round(6)))

at.number_input(key="w_rent").set_value(want_points["rent"] - 5).run()
check("a box can still be edited after the quiz (RENT -5)",
      at.session_state["points"]["rent"] == want_points["rent"] - 5 and not at.exception)
check("and the quiz note goes away", "Points set by the quiz" not in screen(at))
at.switch_page("views/how_it_works.py").run()
s = screen(at)
check(f"F5 uses the edited quiz answers and still says CHECK OK ({want_temp}°F)",
      "CHECK OK" in s and f"{want_temp}°F" in s and not at.exception)

print("3. The point panel is unchanged")
at = AppTest.from_file(APP, default_timeout=120)
at.run()
md = " ".join(str(m.value) for m in at.markdown)
check("every factor label with its arrow (▲ / ▼ / ◆)",
      all(f"**{f['label']}** {DIRECTION_TAG[f['direction']][0]}" in md for f in FACTORS))
check("one points box per factor, plus the temperature slider",
      all(at.number_input(key=f"w_{k}") for k in KEYS) and at.slider(key="w_temp"))
labels = [b.label for b in at.button]
check("the presets, RESET and SHARE SETTINGS are all still there",
      all(x in labels for x in ["BALANCED", "SAVER", "RESET", "SHARE SETTINGS", "TAKE THE QUIZ"]))

print("4. Background music")
js = (ROOT / "assets" / "terminal.js").read_text(encoding="utf-8")
ui = (ROOT / "lib" / "ui.py").read_text(encoding="utf-8")
css = (ROOT / "assets" / "terminal.css").read_text(encoding="utf-8")
check("no HTML tag anywhere in terminal.js", not re.search(r"</?[a-zA-Z!]", js))
check("a MUSIC button next to SOUND in the top bar, OFF to begin with",
      re.search(r"data-fips-sound.*?</button>\s*<button[^>]*data-fips-music[^>]*"
                r'aria-pressed="false"[^>]*>MUSIC: OFF</button>', ui, re.S) is not None)
check("the button is hidden unless the JavaScript helper runs (same class as SOUND)",
      'class="fips-sound" data-fips-music' in ui and ".fips-sound { display: none; }" in css)
check("the choice is kept in this browser (localStorage 'fips-music', on only if saved 'on')",
      'localStorage.getItem("fips-music") === "on"' in js and 'localStorage.setItem("fips-music"' in js)
check("made with the Web Audio API, no audio files",
      "createOscillator" in js and not re.search(r"\.(mp3|wav|ogg|m4a)\b|new Audio\(", js))
starts = [m.start() for m in re.finditer(r"(?<!function )startMusic\(\)", js)]  # calls only
body = js[js.index("function resumeMusic"):]
check("never starts when the page opens: only from a click or key press",
      len(starts) == 2 and all(i > js.index("function resumeMusic") for i in starts)
      and "pointerdown" in body and "autoplay" not in js.lower())
check("the music button updates after every redraw", "syncMusicButtons(); watchReveal();" in js)
app = AppTest.from_file(APP, default_timeout=120).run()
check("the site still runs, and the top bar shows the MUSIC button",
      not app.exception and "data-fips-music" in screen(app))

print("\nALL QUIZ AND MUSIC CHECKS PASSED")
