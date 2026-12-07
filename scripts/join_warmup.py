import pandas as pd
g = pd.read_csv("data_raw/2024_Gaz_counties_national.txt", sep="\t", dtype=str, encoding="latin-1")
g.columns = g.columns.str.strip()
ar = g[g.USPS == "AR"][["GEOID", "NAME", "ALAND_SQMI"]].copy()
ar["ALAND_SQMI"] = pd.to_numeric(ar.ALAND_SQMI)
z = pd.read_csv("data_raw/zillow_zori_county.csv", dtype=str, keep_default_na=False)
last = z.columns[-1]
r = z[z.State == "AR"][["RegionName", "StateCodeFIPS", "MunicipalCodeFIPS", last]].copy()
r[last] = pd.to_numeric(r[last].replace("", None))
print("last column:", last, "| AR counties:", len(ar), "| AR rent rows:", len(r),
      "| blank last-month:", int(r[last].isna().sum()), "| RegionType:", z[z.State == "AR"].RegionType.unique().tolist())
with pd.ExcelWriter("output/join_warmup.xlsx", engine="openpyxl") as w:
    ar.to_excel(w, "counties", index=False)
    r.to_excel(w, "rents", index=False)
