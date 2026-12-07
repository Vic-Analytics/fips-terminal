import pandas as pd
d = pd.read_excel("data_raw/list1_2023.xlsx", header=2, dtype=str)
print("sheet rows read", len(d), end=" ")
d = d[d["FIPS State Code"].notna() & d["FIPS County Code"].notna()].copy()
print("| after dropping note/blank rows", len(d))
d["GEOID"] = d["FIPS State Code"] + d["FIPS County Code"]
print("key len", d.GEOID.str.len().unique(), "unique", d.GEOID.is_unique, "| types:", d["Metropolitan/Micropolitan Statistical Area"].value_counts().to_dict())
d = d[["GEOID", "CBSA Title", "Metropolitan/Micropolitan Statistical Area", "Central/Outlying County"]].copy()
d.columns = ["GEOID", "cbsa_title", "cbsa_type", "central_outlying"]
s = pd.read_csv("data_clean/county_table.csv", dtype={"GEOID": str})
for k in s.columns[3:]: s[k] = s[k].astype("Int64")
print("spine rows", len(s), "cols", s.shape[1], "POP2024", int(s.POPESTIMATE2024.sum()), "unique", s.GEOID.is_unique)
print("EXPECT out", len(s), "matched", int(s.GEOID.isin(d.GEOID).sum()), "other unmatched", int((~d.GEOID.isin(s.GEOID)).sum()))
m = s.merge(d, on="GEOID", how="left", indicator=True)
has = m._merge == "both"
ou = d[~d.GEOID.isin(s.GEOID)]
print("OUT rows", len(m), "cols", m.shape[1] - 1, "| matched", int(has.sum()), "| spine unmatched", int((~has).sum()), "| other unmatched", len(ou))
print(m[~has & (m.USPS != "PR")].head(3)[["GEOID", "USPS", "NAME"]].values.tolist(), "| spine-unmatched PR:", int((~has & (m.USPS == "PR")).sum()))
print(ou.head(3)[["GEOID"]].join(pd.Series(dtype=str)).GEOID.tolist() if len(ou) else "", ou.head(5).values.tolist())
m = m.drop(columns="_merge"); m.to_csv("data_clean/county_table_cbsa.csv", index=False)
print("saved", m.shape, "POP2024", int(m.POPESTIMATE2024.sum()))
no = m[~has]
print("no area: counties", len(no), "| with population (excl PR):", int(no.POPESTIMATE2024.notna().sum()),
      "| pop", int(no.POPESTIMATE2024.sum()), "share", no.POPESTIMATE2024.sum() / m.POPESTIMATE2024.sum())
b = m[m.GEOID == "05007"].iloc[0]; print("Benton:", b.cbsa_title, "|", b.cbsa_type)
g = m[m.cbsa_title == b.cbsa_title]; print(len(g), g[["GEOID", "NAME", "USPS", "central_outlying", "POPESTIMATE2024"]].to_string(index=False))
u = pd.read_csv("data_clean/county_table_unemp.csv", dtype={"GEOID": str})[["GEOID", "Metro_2023"]]
c = m.merge(u, on="GEOID", how="left")
c["area"] = c.cbsa_type.map({"Metropolitan Statistical Area": "metro", "Micropolitan Statistical Area": "micro"}).fillna("none")
print(pd.crosstab(c.area, c.Metro_2023.astype("object").fillna("missing"), margins=True))
dis = c[(c.Metro_2023.notna()) & ((c.area == "metro") != (c.Metro_2023 == 1))]
print("disagree (Metro_2023 present):", len(dis), "| in PR", int((dis.USPS == "PR").sum()))
print(dis.head(10)[["GEOID", "USPS", "NAME", "cbsa_title", "cbsa_type", "Metro_2023"]].to_string(index=False))
