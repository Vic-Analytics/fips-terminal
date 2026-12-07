# Stage 11: final QA report

Site: https://fips-terminal.streamlit.app/ · Repository: https://github.com/Vic-Analytics/fips-terminal
Checked on 7 December 2026 against the code in the commit that adds this report.

How each item was checked:
- **Script:** `scripts/qa_final.py` runs the app without a browser (Streamlit's test runner) and
  checks what is on the page. Result: **55 of 55 checks passed.**
- **Live:** opened on the live site in a browser.
- **API:** asked GitHub's public API, with no login.

## The checklist

| # | Item | How | Result |
|---|---|---|---|
| 1 | Private window: a fresh visit | Script + live | **Pass.** A new session starts on BALANCED with sound OFF, with no share-link note, and all five pages open with no error. Live: a fresh session showed the reveal, the ticker and the status bar. |
| 2 | All points at 0 | Script + live | **Pass.** Typing 0 in all seven boxes shows the amber NO POINTS ALLOCATED warning. Weights fall back to 1/7 each: six show 14.3% and one 14.2%, and the column adds to 100.0%. All 1,358 counties are still ranked, and their fit scores match an independent equal-weights calculation. All five pages work. Live: a 0-points link showed the warning and EQUAL weights. |
| 3 | The same county twice | Script | **Pass.** F2 and F3 both show "SAME COUNTY PICKED TWICE", with no error and no comparison drawn. |
| 4 | A county with blanks | Script | **Pass.** Benton County, IN has no rent value. F1: it is left out of the table, and a note names it. F2: "NOT RANKED: missing RENT", with "—" in its blank cells. F3: a note, and the chart still draws. F4: it is in the gray layer. |
| 5 | A shared URL | Script + live | **Pass.** SHARE SETTINGS writes all seven points and the temperature into the address. A new visitor opening that link gets the same points, the same 68°F and the same #1 county. A broken link is refused with a reason. Live: the CAREER LAUNCH link at 68°F loaded with "Settings loaded from the shared link." and #1 Lincoln County, SD at 94.7. |
| 6 | Weights match the answers | Script | **Pass.** Four point splits were tested: totals of 100, 28 and 30, and 100 on one factor. Every weight shown equals points ÷ total, within the 0.1 display rounding, and the column adds to 100.0%. The weights strip on the other pages shows the same numbers. |
| 7 | Fit score matches the methodology | Script | **Pass.** Every fit score was recomputed straight from `data/counties.csv` with a few lines of numpy, without the site's engine. This was done for BALANCED at 60°F, SUNSEEKER at 72°F and a 1-2-3-4-5-6-7 split at 45°F. All 1,358 scores on the page match to within 3×10⁻¹⁴, sorted best first. The Stage 3 hand check still holds: Benton County, AR = 67.749, rank 76. `scripts/check_fit_score.py` also passes. |
| 8 | Labels and units | Script | **Pass.** Every factor's table header names it with its unit, e.g. "RENT ▼ ($/MO)". The input panel shows each unit. Lower-is-better factors carry ▼ and "INVERTED". Every chart has a title, and both bar charts have axis titles with units. F5 lists every unit, source, date and link. |
| 9 | Repo is public with its data | API + script | **Pass.** GitHub reports `"private": false` and `"visibility": "public"`. `data/counties.csv` (340 KB) and `data/counties.geojson` (1.4 MB) are there and download without a login. GitHub's `main` is the same commit as the local copy. |

## Repository contents

- **Required files are present:** the code, the cleaned data (`data/`), the boundary file, `README.md` and `requirements.txt`.
- **Nothing forbidden is present:**
  - no `data_raw/`, `notes/`, `.venv/`, `.env` or secrets file
  - none in the git history either
  - every commit uses the GitHub noreply address
- **No file over 100 MB.** The largest is `data/counties.geojson` at 1.4 MB, and no file in the history is over 50 MB.
- **Every import is listed in `requirements.txt`:** streamlit, pandas, plotly, openpyxl and pyshp (imported as `shapefile`).
- **Relative paths only.** No absolute path appears in the code; every path is built from the file's own location.
- **No email address, password or key** in any tracked file.

## Not checked here (for you to check)

- **A real private window and a real phone.** The test runner and the browser pane give a fresh session each time, which is what a private window gives. Phone width was tested at 420 px in the browser pane, not on a device.
- **The sound itself.** The SOUND toggle and the audio engine were checked to start without errors, but nothing was listened to.
- **Reduced motion.** Checked by reading the CSS and JS rules (the script confirms they are there), not by switching the system setting on.
