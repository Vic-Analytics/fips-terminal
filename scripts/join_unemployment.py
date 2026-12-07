import pandas as pd
COLS = ["Metro_2023", "Civilian_labor_force_2023", "Unemployment_rate_2023", "Median_Household_Income_2022"]
u = pd.read_excel("data_raw/Unemployment2023.xlsx", header=4, dtype={"FIPS_Code": str})
f = u.FIPS_Code
level = pd.Series("county", index=u.index)
level[f.str.endswith("000")] = "state"
level[f == "00000"] = "US"
print("levels:", level.value_counts().to_dict(), "| total rows", len(u))
us = u[level == "US"][["FIPS_Code", "Area_Name"] + COLS]
print("US row:\n", us.to_string(index=False))
c = u[level == "county"][["FIPS_Code", "Area_Name"] + COLS].copy()
print("filter county: rows before", len(u), "after", len(c))
s = pd.read_csv("data_clean/county_table.csv", dtype={"GEOID": str})
print("spine in: rows", len(s), "cols", s.shape[1], "POP2024", int(s.POPESTIMATE2024.sum()),
      "| key unique", s.GEOID.is_unique, "| other key unique", c.FIPS_Code.is_unique, "len", c.FIPS_Code.str.len().unique())
exp_match = s.GEOID.isin(c.FIPS_Code).sum()
print("EXPECT rows out", len(s), "matched", exp_match, "spine unmatched", len(s) - exp_match,
      "other unmatched", (~c.FIPS_Code.isin(s.GEOID)).sum())
m = s.merge(c.drop(columns="Area_Name").rename(columns={"FIPS_Code": "GEOID"}), on="GEOID", how="left", indicator=True)
sl = m[m._merge == "left_only"]
ou = c[~c.FIPS_Code.isin(s.GEOID)]
print("OUT rows", len(m), "| matched", int((m._merge == "both").sum()))
print("spine unmatched", len(sl)); print(sl[["GEOID", "USPS", "NAME"]].to_string(index=False))
print("other unmatched", len(ou)); print(ou[["FIPS_Code", "Area_Name"]].to_string(index=False))
m = m.drop(columns="_merge")
for k in ["Metro_2023", "Civilian_labor_force_2023", "Median_Household_Income_2022"]: m[k] = m[k].astype("Int64")
m.to_csv("data_clean/county_table_unemp.csv", index=False)
print("saved", m.shape, "POP2024", int(m.POPESTIMATE2024.sum()))
print("nulls in joined cols (all rows):", m[COLS].isna().sum().to_dict())
ar = m[m.GEOID.isin(["05007", "05143"])][["GEOID", "NAME"] + COLS]
print(ar.to_string(index=False))
d = m.dropna(subset=["Median_Household_Income_2022"])
cols = ["GEOID", "USPS", "NAME", "Median_Household_Income_2022"]
print("highest\n", d.nlargest(2, "Median_Household_Income_2022")[cols].to_string(index=False))
print("lowest\n", d.nsmallest(2, "Median_Household_Income_2022")[cols].to_string(index=False))
