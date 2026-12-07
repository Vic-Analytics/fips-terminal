import pandas as pd
f = pd.read_csv("data_raw/fema_disaster_declarations.csv", dtype=str, keep_default_na=False, encoding="latin-1")
f["GEOID"] = f.fipsStateCode + f.fipsCountyCode
print("filter county code != 000: rows before", len(f), end=" ")
c = f[f.fipsCountyCode != "000"].copy()
print("after", len(c))
c["declarationDate"] = pd.to_datetime(c.declarationDate, utc=True)
a = c.groupby("GEOID").agg(fema_declaration_rows=("disasterNumber", "size"),
                           fema_distinct_disasters=("disasterNumber", "nunique"),
                           fema_latest_declaration=("declarationDate", "max")).reset_index()
a["fema_latest_declaration"] = a.fema_latest_declaration.dt.strftime("%Y-%m-%d")
print("aggregate: rows before", len(c), "after", len(a), "| key unique", a.GEOID.is_unique)
s = pd.read_csv("data_clean/county_table.csv", dtype={"GEOID": str})
for k in s.columns[3:]: s[k] = s[k].astype("Int64")
print("spine rows", len(s), "cols", s.shape[1], "POP2024", int(s.POPESTIMATE2024.sum()))
print("EXPECT out", len(s), "matched", int(s.GEOID.isin(a.GEOID).sum()), "other unmatched", int((~a.GEOID.isin(s.GEOID)).sum()))
m = s.merge(a, on="GEOID", how="left", indicator=True)
nm = m[m._merge == "left_only"]; ou = a[~a.GEOID.isin(s.GEOID)]
print("OUT rows", len(m), "| matched", int((m._merge == "both").sum()), "| spine unmatched", len(nm), "| other unmatched", len(ou))
print("spine unmatched (no declaration):"); print(nm[["GEOID","USPS","NAME"]].to_string(index=False))
print("other unmatched examples:", ou.head(3).GEOID.tolist())
m = m.drop(columns="_merge")
for k in ["fema_declaration_rows", "fema_distinct_disasters"]: m[k] = m[k].fillna(0).astype(int)
m.to_csv("data_clean/county_table_fema.csv", index=False)
print("saved", m.shape, "POP2024", int(m.POPESTIMATE2024.sum()))
cols = ["GEOID","USPS","NAME","fema_declaration_rows","fema_distinct_disasters"]
print(m.nlargest(5, "fema_declaration_rows")[cols].to_string(index=False))
print("median rows", m.fema_declaration_rows.median(), "median distinct", m.fema_distinct_disasters.median())
print("median among counties with >=1:", m[m.fema_declaration_rows>0].fema_declaration_rows.median(), m[m.fema_declaration_rows>0].fema_distinct_disasters.median())
print(m[m.GEOID.isin(["05007","05143"])][cols+["fema_latest_declaration"]].to_string(index=False))
