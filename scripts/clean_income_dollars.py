"""Step 6: add income_dollars right after income (income is in thousands of
dollars, so income_dollars = income * 1000). Blank income stays missing. Zero and
negative incomes are kept as the number they show (times 1000) and are only counted.
The original column is kept, and no row is removed.

Run after clean_exempt_to_numeric.py (this step adds a column to its output):
    python -I scripts/clean_income_dollars.py
Never touches data_raw; updates output/cleaning_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
LOG = ROOT / "output" / "cleaning_log.md"
CONTROL = "loan_amount"
TAG = "[step 6 income_dollars]"

df = pd.read_csv(CLEAN, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
rows_before, cols_before = df.shape
control_before = pd.to_numeric(df[CONTROL]).sum()

inc = pd.to_numeric(df["income"].where(df["income"] != ""), errors="coerce")
bad = df["income"].ne("") & inc.isna()
if bad.any():
    raise SystemExit(f"non-numeric income values: {df.loc[bad, 'income'].unique()}")
if (inc.dropna() % 1 != 0).any():
    raise SystemExit("income has fractional values; stop and ask")

if "income_dollars" in df.columns:
    df = df.drop(columns="income_dollars")
dollars = (inc * 1000).astype("Int64")
df.insert(df.columns.get_loc("income") + 1, "income_dollars", dollars.astype(str).replace("<NA>", ""))

n_blank = int(inc.isna().sum())
n_nonpos = int((inc <= 0).sum())
print(f"income: n={int(inc.notna().sum())} blank={n_blank} | median in thousands = {inc.median():,.1f} | "
      f"median in dollars = {dollars.median():,.0f}")
print(f"income zero or negative: {n_nonpos} (zero {int((inc == 0).sum())}, negative {int((inc < 0).sum())})")

la = df["loan_amount"]
ends5000 = la.str.replace(r"\.0+$", "", regex=True).str.endswith("5000")
print(f"loan_amount ending in 5000: {int(ends5000.sum())} of {len(la)} = {ends5000.mean():.4%}")

rows_after, cols_after = df.shape
control_after = pd.to_numeric(df[CONTROL]).sum()
print(f"rows {rows_before} -> {rows_after} | columns {cols_before} -> {cols_after} | "
      f"{CONTROL} total {control_before:,.0f} -> {control_after:,.0f}")

df.to_csv(CLEAN, index=False, compression="gzip")

line = (f"{TAG} income: new column income_dollars = income x 1000; blank ({n_blank}) stays missing; "
        f"{n_nonpos} zero or negative incomes kept as shown; rows affected {rows_before - n_blank} of {rows_before}")
kept = [l for l in LOG.read_text(encoding="utf-8").splitlines() if not l.startswith(TAG)]
LOG.write_text("\n".join(kept + [line]) + "\n", encoding="utf-8")
