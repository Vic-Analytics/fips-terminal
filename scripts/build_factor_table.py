"""Join the 7 factors onto the county spine and write the file the website reads.

Spine (every row must survive): data_clean/county_table.csv, the 2024 Census gazetteer,
3,222 rows (50 states + DC + 78 Puerto Rico municipios). Every join is a LEFT join onto it.

Inputs (only read):
  data_clean/county_table_rent.csv      Zillow rent, Sep 2026            -> RENT
  data_clean/county_table_unemp.csv     USDA ERS unemployment 2023       -> JOB MARKET
  data_raw/Unemployment2023.xlsx        USDA ERS employed 2018, 2023     -> JOB GROWTH
  data_clean/county_table.csv           Census domestic migration 2024   -> MOMENTUM
  data_raw/fema_disaster_declarations.csv  FEMA declarations 2015-2026   -> DISASTER RISK
  data_clean/cbp_finance_2023.csv       Census CBP 2023 (prep_cbp_finance.py)   -> FINANCE JOBS
  data_clean/noaa_temp_2015_2024.csv    NOAA nClimDiv (prep_noaa_temp.py)       -> CLIMATE
  data_clean/county_table_cbsa.csv      metro area name, for display only
Outputs:
  data_clean/county_factors.csv   (full working table)
  data/counties.csv               (what the website reads; same rows, fewer columns)

Run from the project root, after the two prep scripts:
  .venv/Scripts/python -I scripts/build_factor_table.py
Control total after every step: the sum of POPESTIMATE2024.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from log_util import ROOT, examples, write_log_block

RAW, CLEAN, APP = ROOT / "data_raw", ROOT / "data_clean", ROOT / "data"
BENTON = "05007"
log, combine = [], []          # cleaning-log lines and join summaries (for the data memo)


def report(step, df):
    print(f"   [{step}] rows {len(df):,} | cols {df.shape[1]} | POPESTIMATE2024 total (control) "
          f"{int(df.POPESTIMATE2024.sum()):,}")


def read_clean(name, cols):
    """Read a county_table_* file with GEOID as text and keep only the columns we need."""
    return pd.read_csv(CLEAN / name, dtype={"GEOID": str})[["GEOID"] + cols]


def left_join(spine, other, value_cols, label, other_key="GEOID"):
    """Left join `other` onto the spine by GEOID, with every check the joining rules ask for."""
    print(f"\n== JOIN {label}")
    # Before: key, type and uniqueness on each side, and the expected row count.
    print(f"   key: spine GEOID ({spine.GEOID.dtype}, len {sorted(spine.GEOID.str.len().unique())}, "
          f"unique {spine.GEOID.is_unique}) | other {other_key} ({other[other_key].dtype}, "
          f"len {sorted(other[other_key].str.len().unique())}, unique {other[other_key].is_unique})")
    assert spine.GEOID.is_unique and other[other_key].is_unique, "a key is not unique"
    print(f"   expected rows out: {len(spine):,} (left join onto a unique key keeps the spine)")
    other = other.rename(columns={other_key: "GEOID"})
    m = spine.merge(other, on="GEOID", how="left", indicator=True)
    assert len(m) == len(spine), "row count changed"
    hit = m._merge == "both"
    spine_un = m[~hit]
    other_un = other[~other.GEOID.isin(spine.GEOID)]
    # After: rows in, rows out, matched, unmatched each side with examples.
    print(f"   rows in {len(spine):,} / {len(other):,} | out {len(m):,} | matched {int(hit.sum()):,}")
    print(f"   spine unmatched {len(spine_un):,} (Puerto Rico {int((spine_un.USPS == 'PR').sum())}) "
          f"e.g. {examples(spine_un.GEOID + ' ' + spine_un.NAME + ', ' + spine_un.USPS)}")
    print(f"   other unmatched {len(other_un):,} e.g. {examples(other_un.GEOID)}")
    for c in value_cols:
        print(f"   {c}: counties with a value {int(m[c].notna().sum()):,}, without {int(m[c].isna().sum()):,}")
    print(f"   Benton County, AR: {m.loc[m.GEOID == BENTON, value_cols].to_dict('records')[0]}")
    report("after join", m.drop(columns="_merge"))
    combine.append(f"- **{label}**: key GEOID (text, 5 chars) on both sides, left join onto the spine. "
                   f"Rows in {len(spine):,} / {len(other):,}, out {len(m):,}, matched {int(hit.sum()):,}. "
                   f"Spine unmatched {len(spine_un):,} (PR {int((spine_un.USPS == 'PR').sum())}), "
                   f"e.g. {examples(spine_un.GEOID + ' ' + spine_un.NAME + ', ' + spine_un.USPS)}. "
                   f"Other unmatched {len(other_un):,}, e.g. {examples(other_un.GEOID)}.")
    return m.drop(columns="_merge")


# ---- spine ---------------------------------------------------------------------------
t = pd.read_csv(CLEAN / "county_table.csv", dtype={"GEOID": str})
t = t[["GEOID", "USPS", "NAME", "POPESTIMATE2024", "DOMESTICMIG2024"]]
print("SPINE data_clean/county_table.csv")
report("spine", t)

# ---- 1. RENT (Zillow, from the county table) ------------------------------------------
t = left_join(t, read_clean("county_table_rent.csv", ["rent_2026_09"]), ["rent_2026_09"],
              "RENT <- county_table_rent.csv")

# ---- 2. JOB MARKET (USDA unemployment rate, from the county table) ---------------------
u = read_clean("county_table_unemp.csv", ["Unemployment_rate_2023"]).rename(
    columns={"Unemployment_rate_2023": "unemp_rate_2023"})
t = left_join(t, u, ["unemp_rate_2023"], "JOB MARKET <- county_table_unemp.csv")

# ---- 3. JOB GROWTH (USDA employed residents 2018 and 2023, raw file) -------------------
x = pd.read_excel(RAW / "Unemployment2023.xlsx", header=4, dtype={"FIPS_Code": str})
level = pd.Series("county", index=x.index)
level[x.FIPS_Code.str.endswith("000")] = "state"
level[x.FIPS_Code == "00000"] = "US"
print(f"\nfilter USDA file to county rows (it mixes US, state and county rows): rows before {len(x):,}, "
      f"after {int((level == 'county').sum()):,}  {level.value_counts().to_dict()}")
x = x[level == "county"][["FIPS_Code", "Employed_2018", "Employed_2023"]]
t = left_join(t, x, ["Employed_2018", "Employed_2023"], "JOB GROWTH <- Unemployment2023.xlsx",
              other_key="FIPS_Code")
t["job_growth_pct"] = (t.Employed_2023 / t.Employed_2018 - 1) * 100
n = int(t.job_growth_pct.notna().sum())
log.append(f"[step 11 job_growth] new column job_growth_pct = (Employed_2023 / Employed_2018 - 1) x 100; "
           f"originals kept; rows affected {n} of {len(t)} (blank where either year is blank)")
report("step job_growth", t)

# ---- 4. MOMENTUM (net domestic migration per 1,000 residents, from the county table) ----
t["dom_mig_per_1k"] = t.DOMESTICMIG2024 / t.POPESTIMATE2024 * 1000
n = int(t.dom_mig_per_1k.notna().sum())
log.append(f"[step 12 dom_mig_rate] new column dom_mig_per_1k = DOMESTICMIG2024 / POPESTIMATE2024 x 1000; "
           f"originals kept; rows affected {n} of {len(t)} (blank for the 78 PR rows with no population)")
report("step dom_mig_rate", t)
# Cross-check against the rate Census itself publishes (it divides by the average of 2023 and 2024).
p = pd.read_csv(RAW / "co-est2024-alldata.csv", dtype=str, encoding="latin-1", keep_default_na=False)
census_rate = float(p[(p.STATE + p.COUNTY == BENTON) & (p.SUMLEV == "050")].RDOMESTICMIG2024.iloc[0])
print(f"   check Benton: our rate {t.loc[t.GEOID == BENTON, 'dom_mig_per_1k'].iloc[0]:.2f} vs "
      f"Census RDOMESTICMIG2024 {census_rate:.2f}")

# ---- 5. DISASTER RISK (FEMA, county rows, natural hazards only) ------------------------
f = pd.read_csv(RAW / "fema_disaster_declarations.csv", dtype=str, keep_default_na=False, encoding="latin-1")
f["GEOID"] = f.fipsStateCode + f.fipsCountyCode
b = len(f)
f = f[f.fipsCountyCode != "000"]
print(f"\nfilter FEMA to county rows (000 = statewide or tribal): rows before {b:,}, after {len(f):,}")
b = len(f)
f = f[f.incidentType != "Biological"].copy()
print(f"filter FEMA: drop Biological (COVID-19, declared in every county): rows before {b:,}, after {len(f):,}")
# Cleaning: older declarations use county codes Census has since changed. Translate the three
# one-to-one renames to today's code (new column GEOID_2024; the original GEOID is kept).
# Source: Census Bureau, "Substantial Changes to Counties and County Equivalent Entities".
RENAMED = {"46113": "46102",   # Shannon County, SD -> Oglala Lakota County (2015)
           "02270": "02158",   # Wade Hampton Census Area, AK -> Kusilvak Census Area (2015)
           "51515": "51019"}   # Bedford city, VA -> merged into Bedford County (2013)
f["GEOID_2024"] = f.GEOID.replace(RENAMED)
n_re = int((f.GEOID_2024 != f.GEOID).sum())
log.append(f"[step 13 fema_recode] new column GEOID_2024: 3 renamed county codes translated to the 2024 code "
           f"(46113->46102, 02270->02158, 51515->51019); original GEOID kept; rows affected {n_re} of {len(f)}")
print(f"recode renamed counties: rows affected {n_re}")
agg = (f.groupby("GEOID_2024").agg(fema_disasters=("disasterNumber", "nunique")).reset_index()
       .rename(columns={"GEOID_2024": "GEOID"}))
print(f"aggregate FEMA to one row per county (count of distinct disaster numbers): rows before {len(f):,}, "
      f"after {len(agg):,}")
t = left_join(t, agg, ["fema_disasters"], "DISASTER RISK <- fema_disaster_declarations.csv")
# A county with no declaration had no disaster: 0. Except Connecticut: FEMA files it under the
# 8 old counties, which do not map one-to-one onto the 9 planning regions, so CT stays blank.
ct = t.GEOID.str.startswith("09")
fill = t.fema_disasters.isna() & ~ct
t.loc[fill, "fema_disasters"] = 0
t["fema_disasters"] = t.fema_disasters.astype("Int64")
log.append(f"[step 14 fema_zero] fema_disasters: counties with no county-level non-COVID declaration "
           f"Jan 2015-Oct 2026 set to 0, rows affected {int(fill.sum())} of {len(t)}; the 9 CT planning "
           f"regions left blank (FEMA uses the old CT counties)")
print(f"   zero-filled {int(fill.sum())}, CT left blank {int(ct.sum())}")
report("step fema_zero", t)

# ---- 6. FINANCE JOBS (Census CBP 2023, NEW source) --------------------------------------
c = pd.read_csv(CLEAN / "cbp_finance_2023.csv", dtype={"GEOID": str})[["GEOID", "finance_est"]]
t = left_join(t, c, ["finance_est"], "FINANCE JOBS <- cbp_finance_2023.csv (NEW source)")
t["finance_per_10k"] = t.finance_est / t.POPESTIMATE2024 * 10000
n = int(t.finance_per_10k.notna().sum())
log.append(f"[step 15 finance_rate] new column finance_per_10k = finance_est / POPESTIMATE2024 x 10,000; "
           f"originals kept; rows affected {n} of {len(t)}")
report("step finance_rate", t)

# ---- 7. CLIMATE (NOAA nClimDiv 2015-2024 mean temperature, NEW source) ------------------
n_ = pd.read_csv(CLEAN / "noaa_temp_2015_2024.csv", dtype={"GEOID": str})[["GEOID", "temp_f_2015_2024"]]
t = left_join(t, n_, ["temp_f_2015_2024"], "CLIMATE <- noaa_temp_2015_2024.csv (NEW source)")

# ---- context column for display (metro area name) ---------------------------------------
t = left_join(t, read_clean("county_table_cbsa.csv", ["cbsa_title"]), ["cbsa_title"],
              "metro name <- county_table_cbsa.csv (display only)")

# ---- context column for search (full state name, e.g. "Arkansas") ------------------------
# Many counties share one state, so this is a many-to-one join on the 2-digit state code.
# The state side has one row per code; the spine side repeats codes, which is expected.
print("\n== JOIN state name <- co-est2024-alldata.csv (SUMLEV 040), display and search only")
st_names = p[p.SUMLEV == "040"][["STATE", "STNAME"]].rename(columns={"STNAME": "state_name"})
print(f"   filter population file to state rows: rows before {len(p):,}, after {len(st_names)}")
t["STATE"] = t.GEOID.str[:2]
print(f"   key: spine STATE (text, len 2, {t.STATE.nunique()} distinct, repeats by design) | "
      f"other STATE (text, len 2, unique {st_names.STATE.is_unique})")
assert st_names.STATE.is_unique
print(f"   expected rows out: {len(t):,}")
m = t.merge(st_names, on="STATE", how="left", indicator=True)
assert len(m) == len(t)
hit = m._merge == "both"
other_un = st_names[~st_names.STATE.isin(t.STATE)]
print(f"   rows in {len(t):,} / {len(st_names)} | out {len(m):,} | matched {int(hit.sum()):,} | "
      f"spine unmatched {int((~hit).sum())} {m[~hit].USPS.unique().tolist()[:3]} | "
      f"other unmatched {len(other_un)} {other_un.STNAME.tolist()[:3] if 'STNAME' in other_un else other_un.state_name.tolist()[:3]}")
print(f"   Benton County, AR: {m.loc[m.GEOID == BENTON, 'state_name'].iloc[0]}")
combine.append(f"- **state name <- co-est2024-alldata.csv (state rows)**: key 2-digit state code (text) on both "
               f"sides, many-to-one left join (states unique). Rows in {len(t):,} / {len(st_names)}, out {len(m):,}, "
               f"matched {int(hit.sum()):,}, spine unmatched {int((~hit).sum())} "
               f"({m[~hit].USPS.unique().tolist()[:3]}), other unmatched {len(other_un)}.")
t = m.drop(columns=["_merge", "STATE"])
report("after join", t)

# ---- blank-value check: a county is scored only if all 7 factors have a value -----------
FACTORS = {"RENT": "rent_2026_09", "JOB MARKET": "unemp_rate_2023", "JOB GROWTH": "job_growth_pct",
           "MOMENTUM": "dom_mig_per_1k", "DISASTER RISK": "fema_disasters",
           "FINANCE JOBS": "finance_per_10k", "CLIMATE": "temp_f_2015_2024"}
blank = t[list(FACTORS.values())].isna()
complete = ~blank.any(axis=1)
print("\n== BLANK VALUES (rule: a county is scored only if all 7 factors have a value)")
for k, col in FACTORS.items():
    print(f"   {k:14s} {col:18s} blank {int(blank[col].sum()):5,}")
print(f"   scored {int(complete.sum()):,} | excluded {int((~complete).sum()):,} of {len(t):,} "
      f"| excluded incl. PR {int((~complete & (t.USPS == 'PR')).sum())}, CT {int((~complete & (t.USPS == 'CT')).sum())}")
print(f"   population in scored counties {t[complete].POPESTIMATE2024.sum() / t.POPESTIMATE2024.sum():.1%}")
only = blank[~complete].sum(axis=1) == 1
print(f"   excluded counties missing ONLY rent: {int((only & blank.rent_2026_09[~complete]).sum()):,}")

# ---- save -------------------------------------------------------------------------------
t = t.rename(columns={"NAME": "county", "USPS": "state", "POPESTIMATE2024": "population_2024"})
t.to_csv(CLEAN / "county_factors.csv", index=False)
app = t[["GEOID", "county", "state", "state_name", "cbsa_title", "population_2024"] + list(FACTORS.values()) +
        ["Employed_2018", "Employed_2023", "DOMESTICMIG2024", "finance_est"]].copy()
for col, d in {"rent_2026_09": 2, "unemp_rate_2023": 1, "job_growth_pct": 3, "dom_mig_per_1k": 3,
               "finance_per_10k": 3, "temp_f_2015_2024": 2}.items():
    app[col] = app[col].round(d)
for col in ["population_2024", "Employed_2018", "Employed_2023", "DOMESTICMIG2024", "finance_est"]:
    app[col] = app[col].astype("Int64")
APP.mkdir(exist_ok=True)
app.to_csv(APP / "counties.csv", index=False)
print(f"\nsaved data_clean/county_factors.csv {t.shape} and data/counties.csv {app.shape} "
      f"({(APP / 'counties.csv').stat().st_size / 1024:.0f} KB)")
print("\nSPOT CHECK (website file):")
show = app[app.GEOID.isin([BENTON, "05143", "29510", "48113"])].set_index("GEOID").T
print(show.to_string())

write_log_block("build_factor_table", log)
(ROOT / "output" / "stage2_combining.md").write_text("\n".join(combine) + "\n", encoding="utf-8")
