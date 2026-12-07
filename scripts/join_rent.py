import pandas as pd
z = pd.read_csv("data_raw/zillow_zori_county.csv", dtype=str, keep_default_na=False)
last = z.columns[-1]
z["GEOID"] = z.StateCodeFIPS + z.MunicipalCodeFIPS
r = z[["GEOID", "RegionName", last]].rename(columns={last: "rent_2026_09"})
r["rent_2026_09"] = pd.to_numeric(r.rent_2026_09)
print("rent rows", len(r), "| level rows:", z.RegionType.unique().tolist(), "| key len", r.GEOID.str.len().unique(), "unique", r.GEOID.is_unique, "| last col", last)
s = pd.read_csv("data_clean/county_table.csv", dtype={"GEOID": str})
print("spine rows", len(s), "cols", s.shape[1], "POP2024", int(s.POPESTIMATE2024.sum()), "unique", s.GEOID.is_unique)
print("EXPECT out", len(s), "matched", int(s.GEOID.isin(r.GEOID).sum()), "other unmatched", int((~r.GEOID.isin(s.GEOID)).sum()))
m = s.merge(r, on="GEOID", how="left", indicator=True)
has = m._merge == "both"
print("OUT rows", len(m), "cols", m.shape[1] - 1, "| matched", int(has.sum()), "| POP2024", int(m.POPESTIMATE2024.sum()))
ou = r[~r.GEOID.isin(s.GEOID)]
print("other unmatched", len(ou)); print(ou[["GEOID", "RegionName"]].to_string(index=False))
su = m[~has]
print("spine unmatched", len(su), "| by USPS: PR", int((su.USPS == "PR").sum()), "non-PR", int((su.USPS != "PR").sum()))
print(su.head(3)[["GEOID", "USPS", "NAME"]].to_string(index=False))
m = m.drop(columns="_merge"); m.to_csv("data_clean/county_table_rent.csv", index=False)
w = m[has]
print("rent mean", w.rent_2026_09.mean(), "median", w.rent_2026_09.median(), "n", len(w))
print("pop-weighted mean", (w.rent_2026_09 * w.POPESTIMATE2024).sum() / w.POPESTIMATE2024.sum())
print("pop in rent counties", int(w.POPESTIMATE2024.sum()), "share", w.POPESTIMATE2024.sum() / m.POPESTIMATE2024.sum())
wo = m[~has].dropna(subset=["POPESTIMATE2024"])
print("median pop with rent", w.POPESTIMATE2024.median(), "n", len(w), "| without rent (excl. PR)", wo.POPESTIMATE2024.median(), "n", len(wo))
print("rent nulls in matched", int(w.rent_2026_09.isna().sum()))
