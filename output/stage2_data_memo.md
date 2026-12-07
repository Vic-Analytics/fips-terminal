# Stage 2 data memo: FIPS TERMINAL factor table

Built 2026-12-06. Rebuild in this order from the project root:

```
.venv/Scripts/python -I scripts/prep_noaa_temp.py
.venv/Scripts/python -I scripts/prep_cbp_finance.py
.venv/Scripts/python -I scripts/build_factor_table.py
.venv/Scripts/python -I scripts/make_geojson.py
```

## Data

| Factor | Column in data/counties.csv | Unit | Better when | Source and date | In county table? |
|---|---|---|---|---|---|
| RENT | rent_2026_09 | $ per month | lower | Zillow Observed Rent Index (ZORI), Sep 2026 | yes |
| JOB MARKET | unemp_rate_2023 | % of labor force | lower | USDA ERS (from BLS LAUS), 2023 annual average | yes |
| JOB GROWTH | job_growth_pct | % change in employed residents, 2018 to 2023 | higher | USDA ERS, 2018 and 2023 | same raw file as the table |
| MOMENTUM | dom_mig_per_1k | net domestic movers per 1,000 residents | higher | Census Bureau population estimates, Vintage 2024 | yes |
| DISASTER RISK | fema_disasters | distinct federal disaster declarations, Jan 2015 to Oct 2026, COVID-19 excluded | lower | FEMA OpenFEMA | yes (same raw file) |
| FINANCE JOBS | finance_per_10k | finance and insurance businesses (NAICS 52) per 10,000 residents | higher | Census County Business Patterns, 2023 | **new source** |
| CLIMATE | temp_f_2015_2024 | average temperature 2015 to 2024, deg F | closer to the visitor's preference | NOAA NCEI nClimDiv county file, version 20261105 | **new source** |

The map boundaries are in data/counties.geojson (Census cartographic boundary file 2024, 1:20m), with 3,222 shapes that match the 3,222 table rows one to one.

## Missing and duplicates

- data/counties.csv: 3,222 rows, 16 columns, no duplicate GEOID, and no duplicate rows. Control total POPESTIMATE2024 is 340,110,988 after every step.
- Blanks per factor: RENT 1,864; JOB MARKET 10; JOB GROWTH 12; MOMENTUM 78; DISASTER RISK 9; FINANCE JOBS 80; CLIMATE 88.
- **Blank-value rule:** a county is scored only if all 7 factors have a value. Scored: **1,358**. Excluded: **1,864** of 3,222. The excluded rows include all 78 Puerto Rico rows and all 9 Connecticut rows. Of the 1,864, 1,772 are missing only rent. Every county that has a rent value is scored. Scored counties hold 90.8% of the population.
- The website will count these from the data itself. None of these numbers will be typed into the app.

## Cleaning

Steps 7 to 15 in output/cleaning_log.md. No step removed a spine row.

- Step 7: NOAA monthly text was converted to numbers. The code -99.90 ("not available") was set to missing: 6,284 values, all in 2026 months not yet observed.
- Filter: NOAA years 2015 to 2024. Rows went from 413,364 to 31,420.
- Step 8: NOAA state numbers (alphabetical, Arkansas = 03) were translated to Census codes (Arkansas = 05) by matching state names. All 50 matched. NOAA files DC under Maryland as county 511, so 24511 was set to 11001 (10 rows).
- Aggregate: NOAA went from 31,420 county-year rows to 3,142 counties. Each value is the mean of 120 months, and every county has all 120.
- Step 9: the CBP county key was built as text from the separate state and county columns, keeping leading zeros.
- Filter: CBP county 999 (businesses with no fixed county) was dropped. Rows went from 1,100,961 to 1,090,436.
- Filter: CBP NAICS was kept at all-industry rows (3,142) and finance rows (3,022).
- Step 10: 120 counties that CBP covers but that have no finance row were set to 0 finance businesses.
- Step 11: job_growth_pct = (Employed_2023 / Employed_2018 - 1) x 100. It has a value for 3,210 rows.
- Step 12: dom_mig_per_1k = DOMESTICMIG2024 / POPESTIMATE2024 x 1000. It has a value for 3,144 rows. Benton's rate is 17.79 here; Census publishes 18.05 because it divides by the 2023-2024 average population.
- Step 13: FEMA codes for 3 renamed counties were translated to the 2024 codes (46113 to 46102, 02270 to 02158, 51515 to 51019). This affected 9 rows.
- Step 14: 290 counties with no county-level declaration were set to 0. The 9 Connecticut planning regions were left blank.
- Step 15: finance_per_10k = finance_est / POPESTIMATE2024 x 10,000. It has a value for 3,142 rows.
- FEMA filters (on the FEMA file, not the spine): county rows only, 26,199 to 25,286. COVID-19 ("Biological") removed, 25,286 to 18,049.
- USDA filter: the file mixes US, state and county rows, so only county rows were kept, 3,286 to 3,233.

## Combining

Every join is a left join onto the spine, data_clean/county_table.csv (the 2024 gazetteer, 3,222 rows). The key is GEOID: 5-character text, unique on both sides. Expected rows out: 3,222. Rows out was 3,222 every time.

| Join | Rows in (spine / other) | Matched | Spine unmatched | Other unmatched |
|---|---|---|---|---|
| RENT, county_table_rent.csv | 3,222 / 3,222 | 3,222 (1,358 have a rent) | 0 | 0 |
| JOB MARKET, county_table_unemp.csv | 3,222 / 3,222 | 3,222 (3,212 have a rate) | 0 | 0 |
| JOB GROWTH, Unemployment2023.xlsx | 3,222 / 3,233 | 3,221 | 1: 15005 Kalawao, HI | 12: 02201, 02232, 02261 (old Alaska codes) |
| DISASTER RISK, FEMA | 3,222 / 2,947 | 2,923 | 299: 02013 Aleutians East, 02060 Bristol Bay, 02063 Chugach, AK | 24: 02201, 02280, 09001 (old AK and CT codes, territories) |
| FINANCE JOBS, CBP 2023 | 3,222 / 3,142 | 3,142 | 80 (78 PR): 15005 Kalawao, HI; 48269 King, TX | 0 |
| CLIMATE, NOAA nClimDiv | 3,222 / 3,142 | 3,134 | 88 (78 PR, 9 CT, 51678 Lexington city, VA): 09110, 09120, 09130 | 8: 09001, 09003, 09005 (the old CT counties) |
| Metro name, county_table_cbsa.csv | 3,222 / 3,222 | 3,222 (1,915 in a metro or micro area) | 0 | 0 |

## Spot check: Benton County, AR (05007)

Rent $1,607.48 per month. Unemployment 2.4%. Job growth 16.31% (129,967 to 151,167 employed). Domestic migration 17.79 per 1,000. FEMA disasters 6 (8 before removing the two COVID declarations). Finance businesses 406, or 12.63 per 10,000 residents. Average temperature 59.11 deg F.

## Caveats found so far

- Connecticut is excluded: Zillow, USDA, FEMA and NOAA use the 8 old counties, while Census 2024 uses 9 planning regions.
- Rent covers only metro and larger micro counties. That is why most excluded counties are small and rural.
- FEMA counts declarations, which reflect federal aid requests, not physical risk. Statewide and tribal declarations (county code 000) are not counted.
- MOMENTUM uses 2024 population as its denominator, so it differs slightly from Census's published rate.
- FINANCE JOBS counts businesses, not jobs. Census hides employee counts in small counties, so businesses are the complete measure.
