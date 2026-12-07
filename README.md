# FIPS TERMINAL

**Where should a finance graduate live?** A market-terminal style website that ranks US
counties by how well they fit what the visitor cares about. The visitor allocates 100
points across seven life factors, the points become weights, and every county gets a
fit score from 0 to 100. Two counties can be compared side by side.

Capstone project for FINN 43203, Financial Data Analytics I, Sam M. Walton College of
Business, University of Arkansas.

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
`lib/factors.py`. The full method is on the site's **F5 HOW THIS WORKS** page and in
`lib/scoring.py`.

## Run it locally

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\streamlit run app.py
```

## What is in this repository

| Path | What it is |
|---|---|
| `app.py` | entry point: top bar, F-key navigation, status bar |
| `views/` | the five pages (rank, compare, charts, map, how this works) |
| `lib/` | factor config, data loading, fit-score engine, shared screen pieces |
| `assets/` | the one stylesheet and the one small JavaScript helper |
| `.streamlit/config.toml` | the dark terminal theme |
| `data/counties.csv` | the cleaned county table the website reads (3,222 counties) |
| `data/counties.geojson` | county boundaries for the map (Census 2024, 1:20m) |
| `scripts/` | the data-prep scripts that rebuild `data/` from the raw downloads |
| `data_clean/` | intermediate cleaned files |
| `output/` | cleaning log and data memos |

The raw downloads (`data_raw/`) are not in the repository. `scripts/` documents where
each one comes from and rebuilds everything in `data/` from them:

```
python -I scripts/build_county_table.py
python -I scripts/prep_noaa_temp.py
python -I scripts/prep_cbp_finance.py
python -I scripts/build_factor_table.py
python -I scripts/make_geojson.py
```

Data notes: county codes are read as 5-character text so leading zeros survive
(Benton County, Arkansas is 05007). A county is scored only if all seven factors have a
value; the site counts and reports the excluded counties.
