"""Rebuild data_clean/county_table.csv, and the five joined versions beside it, from data_raw.

Run from the project root:  python -I scripts/build_county_table.py

Order of the steps:
  1. county_table.csv        gazetteer (spine) <- county rows of the population file
  2. county_table_unemp.csv  + USDA unemployment / income
  3. county_table_rent.csv   + Zillow rent
  4. county_table_fema.csv   + FEMA declarations, aggregated to one row per county
  5. county_table_cbsa.csv   + Census CBSA list
  6. county_table_state.csv  + state population and county share of state
Steps 2-6 each join onto the file made in step 1. Raw files are only read.
"""
import pandas as pd

RAW, CLEAN = "data_raw/", "data_clean/"
KEEP = ["POPESTIMATE2024", "NPOPCHG2024", "BIRTHS2024", "DEATHS2024",
        "DOMESTICMIG2024", "INTERNATIONALMIG2024"]


def report(name, df):
    print(f"{name}: rows {len(df)}, cols {df.shape[1]}, POPESTIMATE2024 total {int(df.POPESTIMATE2024.sum())}")


def left_join(spine, other, left_on, right_on, label):
    """Left join with the key checks and the row-count report the joining rules ask for."""
    assert other[right_on].is_unique, f"{label}: other side has more than one row per key"
    expected = len(spine)
    m = spine.merge(other, left_on=left_on, right_on=right_on, how="left", indicator=True)
    both = m._merge == "both"
    unmatched_other = other[~other[right_on].isin(spine[left_on])]
    assert len(m) == expected, f"{label}: left join changed the row count"
    print(f"{label}: rows in {len(spine)} / {len(other)}, out {len(m)}, matched {int(both.sum())}, "
          f"unmatched spine {int((~both).sum())}, unmatched other {len(unmatched_other)}")
    return m.drop(columns="_merge")


def save(df, name):
    df.to_csv(CLEAN + name, index=False, encoding="utf-8")
    report(name, df)


# 1. base table: gazetteer spine, population county rows
pop = pd.read_csv(RAW + "co-est2024-alldata.csv", dtype=str, encoding="latin-1", keep_default_na=False)
print(f"filter SUMLEV 050: rows before {len(pop)}", end=" ")
cty = pop[pop.SUMLEV == "050"].copy()
print(f"after {len(cty)}")
cty["GEOID"] = cty.STATE + cty.COUNTY
cty = cty[["GEOID"] + KEEP].copy()
for c in KEEP:
    cty[c] = pd.to_numeric(cty[c])

gaz = pd.read_csv(RAW + "2024_Gaz_counties_national.txt", sep="\t", dtype=str, encoding="latin-1")
gaz.columns = gaz.columns.str.strip()
gaz = gaz[["GEOID", "USPS", "NAME"]]

base = left_join(gaz, cty, "GEOID", "GEOID", "gazetteer <- population")
base[KEEP] = base[KEEP].astype("Int64")
save(base, "county_table.csv")

# 2. USDA unemployment and income
u = pd.read_excel(RAW + "Unemployment2023.xlsx", header=4, dtype={"FIPS_Code": str})
UCOLS = ["Metro_2023", "Civilian_labor_force_2023", "Unemployment_rate_2023", "Median_Household_Income_2022"]
level = pd.Series("county", index=u.index)
level[u.FIPS_Code.str.endswith("000")] = "state"
level[u.FIPS_Code == "00000"] = "US"
print(f"filter county rows: rows before {len(u)}", end=" ")
u = u[level == "county"][["FIPS_Code"] + UCOLS].copy()
print(f"after {len(u)}")
m = left_join(base, u, "GEOID", "FIPS_Code", "table <- unemployment").drop(columns="FIPS_Code")
for c in ["Metro_2023", "Civilian_labor_force_2023", "Median_Household_Income_2022"]:
    m[c] = m[c].astype("Int64")
save(m, "county_table_unemp.csv")

# 3. Zillow rent (codes are already text with leading zeros in the file)
z = pd.read_csv(RAW + "zillow_zori_county.csv", dtype=str, keep_default_na=False)
last = z.columns[-1]
z["GEOID"] = z.StateCodeFIPS + z.MunicipalCodeFIPS
z = z[["GEOID", "RegionName", last]].rename(columns={last: "rent_2026_09"})
z["rent_2026_09"] = pd.to_numeric(z.rent_2026_09)
m = left_join(base, z, "GEOID", "GEOID", "table <- rent")
save(m, "county_table_rent.csv")

# 4. FEMA: county rows only, aggregated to one row per county
f = pd.read_csv(RAW + "fema_disaster_declarations.csv", dtype=str, keep_default_na=False, encoding="latin-1")
f["GEOID"] = f.fipsStateCode + f.fipsCountyCode
print(f"filter county code != 000: rows before {len(f)}", end=" ")
f = f[f.fipsCountyCode != "000"].copy()
print(f"after {len(f)}")
f["declarationDate"] = pd.to_datetime(f.declarationDate, utc=True)
agg = f.groupby("GEOID").agg(fema_declaration_rows=("disasterNumber", "size"),
                             fema_distinct_disasters=("disasterNumber", "nunique"),
                             fema_latest_declaration=("declarationDate", "max")).reset_index()
agg["fema_latest_declaration"] = agg.fema_latest_declaration.dt.strftime("%Y-%m-%d")
print(f"aggregate FEMA: rows before {len(f)}, after {len(agg)}")
m = left_join(base, agg, "GEOID", "GEOID", "table <- FEMA")
for c in ["fema_declaration_rows", "fema_distinct_disasters"]:
    m[c] = m[c].fillna(0).astype(int)
save(m, "county_table_fema.csv")

# 5. Census CBSA list
cb = pd.read_excel(RAW + "list1_2023.xlsx", header=2, dtype=str)
print(f"CBSA sheet rows {len(cb)}", end=" ")
cb = cb[cb["FIPS State Code"].notna() & cb["FIPS County Code"].notna()].copy()
print(f"after dropping note rows {len(cb)}")
cb["GEOID"] = cb["FIPS State Code"] + cb["FIPS County Code"]
cb = cb[["GEOID", "CBSA Title", "Metropolitan/Micropolitan Statistical Area", "Central/Outlying County"]]
cb.columns = ["GEOID", "cbsa_title", "cbsa_type", "central_outlying"]
m = left_join(base, cb, "GEOID", "GEOID", "table <- CBSA")
save(m, "county_table_cbsa.csv")

# 6. state totals and county share of state
st = pop[pop.SUMLEV == "040"][["STATE", "POPESTIMATE2024"]].copy()
print(f"filter SUMLEV 040: rows before {len(pop)}, after {len(st)}")
st["state_population"] = pd.to_numeric(st.POPESTIMATE2024)
st = st[["STATE", "state_population"]]
b = base.copy()
b["STATE"] = b.GEOID.str[:2]
m = b.merge(st, on="STATE", how="left", indicator=True)
print(f"table <- state population: rows in {len(b)} / {len(st)}, out {len(m)}, matched {int((m._merge == 'both').sum())}, "
      f"unmatched spine {int((m._merge != 'both').sum())}, unmatched other {int((~st.STATE.isin(b.STATE)).sum())}")
assert len(m) == len(b) and st.STATE.is_unique
m = m.drop(columns="_merge")
m["state_population"] = m.state_population.astype("Int64")
m["county_share_of_state"] = (m.POPESTIMATE2024 / m.state_population * 100).astype(float)
save(m, "county_table_state.csv")
