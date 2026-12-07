"""Prep the NOAA county temperature file: one row per county with its 2015-2024 average.

Input  (never changed): data_raw/noaa/climdiv-tmpccy-v1.0.0-20261105   (NOAA NCEI nClimDiv)
                        data_raw/noaa/county-readme.txt                 (record layout + state code table)
Output: data_clean/noaa_temp_2015_2024.csv   columns GEOID, temp_f_2015_2024, temp_months

Run from the project root:  .venv/Scripts/python -I scripts/prep_noaa_temp.py

The tricky part: NOAA numbers the states alphabetically (Arkansas = 03), while the
Census Bureau uses FIPS codes (Arkansas = 05). We translate NOAA's state number to the
Census number by matching state NAMES: NOAA's names come from its own readme, the Census
names and codes come from the Census population file already in data_raw. Nothing is typed in.
Control total for this file: the number of monthly temperature values that are present.
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from log_util import ROOT, examples, write_log_block

RAW = ROOT / "data_raw"
SRC = RAW / "noaa" / "climdiv-tmpccy-v1.0.0-20261105"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MISSING_CODE = "-99.90"          # NOAA's "no value yet" code (the readme says -99.99; the file uses -99.90)
log = []


def report(step, df):
    present = int(df[[m + "_f" for m in MONTHS]].notna().sum().sum()) if "jan_f" in df else "n/a"
    print(f"[{step}] rows {len(df):,} | cols {df.shape[1]} | monthly values present (control total) {present:,}")


# Step 1: read every line as text. The 11-character ID holds state(2) county(3) element(2) year(4).
raw = pd.read_fwf(SRC, widths=[11] + [7] * 12, header=None, dtype=str, names=["noaa_id"] + MONTHS)
raw["noaa_state"] = raw.noaa_id.str[0:2]
raw["county3"] = raw.noaa_id.str[2:5]
raw["element"] = raw.noaa_id.str[5:7]
raw["year"] = raw.noaa_id.str[7:11]
print(f"read {SRC.name}: rows {len(raw):,}, elements {raw.element.unique().tolist()}")

# Step 2 (cleaning): monthly text -> number in a NEW column (<month>_f). -99.90 means
# "not available" and becomes missing; the original text column is kept.
n_code = 0
for m in MONTHS:
    is_code = raw[m] == MISSING_CODE
    n_code += int(is_code.sum())
    raw[m + "_f"] = pd.to_numeric(raw[m].where(~is_code))
report("step 2 convert months", raw)
log.append(f"[step 7 noaa_months] NOAA monthly temperature text -> new columns <month>_f (deg F); "
           f"code {MISSING_CODE} (not available) set missing: {n_code} values, all in months not yet "
           f"observed in 2026; originals kept; rows affected {int((raw[MONTHS] == MISSING_CODE).any(axis=1).sum())} of {len(raw)}")

# Step 3 (filter, asked for in the plan): keep the ten years 2015-2024.
before = len(raw)
win = raw[(raw.year >= "2015") & (raw.year <= "2024")].copy()
print(f"[filter years 2015-2024] rows before {before:,}, after {len(win):,}")
report("step 3 filter", win)
log.append(f"[filter noaa_years] keep years 2015-2024: rows before {before}, after {len(win)}")

# Step 4: translate NOAA state numbers to Census state codes, by state name.
readme = (RAW / "noaa" / "county-readme.txt").read_text(encoding="latin-1")
table = readme.split("STATE CODE TABLE")[1].split("FILE FORMAT")[0]
noaa_states = pd.DataFrame(re.findall(r"(\d\d) ([A-Z][a-z]+(?: [A-Z][a-z]+)?)", table),
                           columns=["noaa_state", "state_name"])
pop = pd.read_csv(RAW / "co-est2024-alldata.csv", dtype=str, encoding="latin-1", keep_default_na=False)
census_states = pop[pop.SUMLEV == "040"][["STATE", "STNAME"]].rename(
    columns={"STATE": "census_state", "STNAME": "state_name"})
xwalk = noaa_states.merge(census_states, on="state_name", how="left")
print(f"state crosswalk: NOAA codes {len(noaa_states)}, matched to a Census code "
      f"{int(xwalk.census_state.notna().sum())}, unmatched {examples(xwalk[xwalk.census_state.isna()].state_name)}")
assert xwalk.census_state.notna().all() and xwalk.noaa_state.is_unique
print("  sample:", xwalk[xwalk.state_name.isin(["Alabama", "Arkansas", "Texas", "Alaska"])].values.tolist())

before = len(win)
win = win.merge(xwalk[["noaa_state", "census_state"]], on="noaa_state", how="left")
assert len(win) == before and win.census_state.notna().all()
win["GEOID"] = win.census_state + win.county3          # 5-character text, leading zero kept
# NOAA has no state code for DC; it files DC under Maryland as county 511, which becomes
# 24511 above. Census codes DC as 11001, so translate that one county.
is_dc = win.GEOID == "24511"
win.loc[is_dc, "GEOID"] = "11001"
report("step 4 translate state", win)
log.append(f"[step 8 noaa_state] noaa_state (NOAA alphabetical 01-50) -> new column census_state via state "
           f"names in the NOAA readme and the Census population file (50 of 50 matched); GEOID = "
           f"census_state + county3, and DC (NOAA files it as Maryland county 511 -> 24511) set to 11001 "
           f"({int(is_dc.sum())} rows); rows affected {len(win)} of {len(win)}")

# Step 5 (aggregate before joining): one row per county = mean of its 120 monthly values.
long = win.melt(id_vars=["GEOID"], value_vars=[m + "_f" for m in MONTHS], value_name="temp_f")
agg = long.groupby("GEOID").agg(temp_f_2015_2024=("temp_f", "mean"),
                                temp_months=("temp_f", "count")).reset_index()
print(f"[aggregate to county] rows before {len(win):,} (county-years), after {len(agg):,} (counties) | "
      f"key unique {agg.GEOID.is_unique} | months per county min {agg.temp_months.min()} max {agg.temp_months.max()}")
log.append(f"[aggregate noaa_county] county-year rows {len(win)} -> {len(agg)} counties; "
           f"temp_f_2015_2024 = mean of the 120 monthly averages (every county has "
           f"{agg.temp_months.min()}-{agg.temp_months.max()} months)")

agg["temp_f_2015_2024"] = agg.temp_f_2015_2024.round(2)
out = ROOT / "data_clean" / "noaa_temp_2015_2024.csv"
agg.to_csv(out, index=False)
print(f"saved {out.relative_to(ROOT)}: rows {len(agg)}, cols {agg.shape[1]}")
print("Benton County AR (05007):", agg[agg.GEOID == "05007"].to_dict("records"))
write_log_block("prep_noaa_temp", log)
