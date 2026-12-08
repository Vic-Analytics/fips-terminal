# FIPS TERMINAL

**Where should a finance graduate live?** A market-terminal style website that ranks US
counties by how well they fit what the visitor cares about. The visitor splits 100 points
across seven factors, the points become weights, and every county gets a fit score from
0 to 100. Two counties can be compared side by side.

**Live site:** https://fips-terminal.streamlit.app/

Capstone project for FINN 43203, Financial Data Analytics I, Sam M. Walton College of
Business, University of Arkansas.

## What the site does

| Key | Page | What is on it |
|---|---|---|
| F1 | RANK | The 100-point budget (presets, an optional TAKE THE QUIZ, RESET, SHARE SETTINGS link), the top-5 analysis with RUN ANALYSIS, and the full ranking: rank, fit score, and every factor's value and percentile, with search, TOP 10/25/50/ALL and sortable columns, and DOWNLOAD CSV of the full ranking |
| F2 | COMPARE | Two searchable pickers and a side-by-side table: value, unit, percentile and winner for every factor, plus each county's fit score under the current weights |
| F3 | CHARTS | A stacked bar of what makes up the top counties' fit scores (weight x percentile), and the two compared counties' percentiles factor by factor |
| F4 | MAP | Every county shaded by fit score, dark to amber; counties without a score in gray; the top 10 outlined |
| F5 | HOW THIS WORKS | Sources and dates, which counties are scored, how points become weights, how the fit score is computed (with a worked example for any county), caveats |

Also: an optional quiz of seven trade-off questions that fills in the 100 points for the
visitor (who can still edit every box afterwards), a ticker tape of the top 20 with places
gained or lost versus equal weights, count-up numbers, optional sound effects and optional
quiet background music (both off by default, made with Web Audio, no audio files), F1-F5
keyboard shortcuts, and a layout that works on phones. Visitors whose system asks for
reduced motion get no animation. Every required part works without JavaScript.

## The seven factors

| Factor | Measure | Better when | Source, date |
|---|---|---|---|
| RENT | typical monthly rent, $ | lower | Zillow Observed Rent Index, Sep 2026 |
| JOB MARKET | unemployment rate, % | lower | USDA ERS (BLS LAUS), 2023 |
| JOB GROWTH | change in employed residents 2018-2023, % | higher | USDA ERS, 2018 and 2023 |
| MOMENTUM | net domestic migration per 1,000 residents | higher | Census Bureau, Vintage 2024 |
| DISASTER RISK | FEMA disaster declarations 2015-2026, COVID-19 excluded | lower | FEMA OpenFEMA |
| FINANCE JOBS | finance and insurance businesses per 10,000 residents | higher | Census County Business Patterns 2023 |
| CLIMATE | average temperature 2015-2024, deg F | closer to the visitor's preference | NOAA nClimDiv |

The single source of truth for labels, units, directions, sources and dates is
`lib/factors.py`; every page reads it.

## How the fit score works

1. **Weights.** weight = a factor's points / all points given out (equal weights of 1/7
   when no points are given out).
2. **Percentiles.** Each factor is flipped where lower is better (and measured as distance
   from the preferred temperature for CLIMATE), then turned into a percentile among the
   scored counties: 100 x (other counties it beats or ties) / (scored counties - 1).
3. **Fit score** = the sum of weight x percentile over the seven factors, 0 to 100.

A county is scored only if it has a value for all seven factors. The site computes and
shows how many are left out and why (almost all lack a Zillow rent value).

## Run it locally

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\streamlit run app.py
```

## Tests

Each script runs the app headless with Streamlit's test runner and prints OK or FAIL per
check. Run from the project root:

```powershell
.venv\Scripts\python scripts\qa_final.py
```

| Script | Checks |
|---|---|
| `scripts/qa_final.py` | the final checklist: fresh visit, all points at 0, same county twice, a county with blanks, a shared URL, weights match the points, every fit score recomputed independently from the CSV, labels and units, repository contents, the CSV download |
| `scripts/check_fit_score.py` | the hand check of Benton County, Arkansas (05007) |
| `scripts/test_input_panel.py` | the 100-point budget, presets, share links |
| `scripts/test_ranking.py` | search, table size, columns |
| `scripts/test_compare.py` | the comparison and its winners |
| `scripts/test_charts.py` | the charts and the map against the engine |
| `scripts/test_how_it_works.py` | every number on the methodology page |
| `scripts/test_motion.py` | the ticker, the reveal, timing, reduced motion |
| `scripts/test_quiz_music.py` | every possible set of quiz answers, the quiz in the app, the music toggle |

## What is in this repository

| Path | What it is |
|---|---|
| `app.py` | entry point: top bar, F-key navigation, ticker, status bar |
| `views/` | the five pages |
| `lib/` | factor config (`factors.py`), data loading, fit-score engine (`scoring.py`), and one module per part of the site |
| `assets/` | the one stylesheet and the one small JavaScript helper |
| `.streamlit/config.toml` | the dark terminal theme |
| `data/counties.csv` | the cleaned county table the website reads (3,222 counties) |
| `data/counties.geojson` | county boundaries for the map (Census 2024, 1:20m) |
| `data_clean/` | intermediate cleaned and joined files |
| `output/` | cleaning log, data memo, combining report, QA report |
| `scripts/` | data prep, tests, and earlier class exercises (below) |

## Rebuild the data

The raw downloads (`data_raw/`) are not in the repository. These scripts rebuild
everything in `data/` from them, logging every cleaning step and join with its row
counts in `output/`:

```powershell
.venv\Scripts\python -I scripts\build_county_table.py
.venv\Scripts\python -I scripts\prep_noaa_temp.py
.venv\Scripts\python -I scripts\prep_cbp_finance.py
.venv\Scripts\python -I scripts\build_factor_table.py
.venv\Scripts\python -I scripts\make_geojson.py
```

Earlier class exercises, kept for the record and not used by the website:
`clean_*.py` and `export_clean_csv.py` (HMDA loan-file cleaning), and `join_*.py`,
`inspect_population.py` and `make_county_xlsx.py` (county join warm-ups, later folded into
`build_county_table.py`).

Data notes: county codes are read as 5-character text so leading zeros survive
(Benton County, Arkansas is 05007). NOAA's own state codes are translated to Census codes
by state name. Connecticut is left out because most sources still use its 8 old counties
while the Census Bureau uses 9 planning regions.

The look is an original design in the style of a market terminal; it is not affiliated
with any terminal or data vendor.
