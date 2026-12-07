import pandas as pd
d = pd.read_csv("data_clean/county_table.csv", dtype=str, keep_default_na=False)
n = len(d)
blank = {c: int((d[c].str.strip() == "").sum()) for c in d.columns}
print("rows", n, "| blanks:", {c: v for c, v in blank.items() if v})
num = [c for c in d.columns if c not in ("GEOID", "USPS", "NAME")]
for c in num: d[c] = pd.to_numeric(d[c].replace("", None)).astype("Int64")
d.insert(0, "row_number", range(1, n + 1))
d.to_excel("output/county_table.xlsx", index=False, sheet_name="county_table")
