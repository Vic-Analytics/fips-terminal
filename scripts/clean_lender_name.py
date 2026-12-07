"""Step 5: add 'lender' right after 'lei', holding each lender's most recent name
(the name on its latest activity_year in the filers file). No row is removed. A loan
row whose lei is not in the filers file gets a missing lender and is reported.

Run after clean_exempt_to_numeric.py (this step adds a column to its output):
    python -I scripts/clean_lender_name.py
Never touches data_raw; updates output/cleaning_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FILERS = ROOT / "data_raw" / "hmda_filers_nwa_2020_2024.csv"
CLEAN = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
LOG = ROOT / "output" / "cleaning_log.md"
CONTROL = "loan_amount"
TAG = "[step 5 lender]"

fl = pd.read_csv(FILERS, dtype=str, keep_default_na=False, na_values=[])
if fl.duplicated(["activity_year", "lei"]).any():
    raise SystemExit("filers file has two rows for one lei and year; stop and ask")
fl = fl.sort_values(["lei", "activity_year"])

names_per_lei = fl.groupby("lei")["name"].nunique()
multi = names_per_lei[names_per_lei > 1].index
print(f"lenders (lei) in filers: {fl['lei'].nunique()} | with more than one name: {len(multi)}")
for lei in multi[:3]:
    print("  example", lei, fl[fl.lei == lei][["activity_year", "name"]].values.tolist())
# does the difference survive ignoring case, spacing and punctuation?
norm = fl["name"].str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
print("with more than one name after ignoring case/spacing/punctuation:",
      int((norm.groupby(fl["lei"]).nunique() > 1).sum()))

latest = fl.groupby("lei").tail(1).set_index("lei")["name"]

df = pd.read_csv(CLEAN, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
rows_before, cols_before = df.shape
control_before = pd.to_numeric(df[CONTROL]).sum()

if "lender" in df.columns:
    df = df.drop(columns="lender")
lender = df["lei"].map(latest)
n_none = int(lender.isna().sum())
df.insert(df.columns.get_loc("lei") + 1, "lender", lender.fillna(""))

print(f"loan rows with no lender name: {n_none}")
top = df.groupby(["lei", "lender"]).size().sort_values(ascending=False).head(5)
print("top five lenders by loan rows:")
for (lei, name), n in top.items():
    print(f"  {n}  {name}  ({lei})")

rows_after, cols_after = df.shape
control_after = pd.to_numeric(df[CONTROL]).sum()
print(f"rows {rows_before} -> {rows_after} | columns {cols_before} -> {cols_after} | "
      f"{CONTROL} total {control_before:,.0f} -> {control_after:,.0f}")

df.to_csv(CLEAN, index=False, compression="gzip")

line = (f"{TAG} lei: new column lender holds each lender's most recent name from the filers file; "
        f"{len(multi)} lenders have more than one name; {n_none} rows got no name; "
        f"rows affected {rows_before - n_none} of {rows_before}")
kept = [l for l in LOG.read_text(encoding="utf-8").splitlines() if not l.startswith(TAG)]
LOG.write_text("\n".join(kept + [line]) + "\n", encoding="utf-8")
