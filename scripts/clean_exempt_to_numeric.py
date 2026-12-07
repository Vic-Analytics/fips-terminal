"""Step 1: for every column of the raw loan file in which the word 'Exempt' appears,
add a converted numeric column '<col>_num'. 'Exempt' and blank become missing.
The original column is kept as is, and no row is removed.

Run from anywhere:  python -I scripts/clean_exempt_to_numeric.py
Reads data_raw/hmda_lar_nwa_2020_2024.csv.gz (never modified), writes
data_clean/hmda_lar_nwa_2020_2024_clean.csv.gz and updates output/cleaning_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw" / "hmda_lar_nwa_2020_2024.csv.gz"
OUT = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
LOG = ROOT / "output" / "cleaning_log.md"
CONTROL = "loan_amount"
TAG = "[step 1 exempt_to_numeric]"

df = pd.read_csv(RAW, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
rows_before, cols_before = df.shape
control_before = pd.to_numeric(df[CONTROL]).sum()

exempt_cols = [c for c in df.columns if (df[c] == "Exempt").any()]
log_lines = []
print(f"columns containing 'Exempt': {len(exempt_cols)}")
for c in exempt_cols:
    s = df[c]
    n_exempt = int((s == "Exempt").sum())
    n_blank = int((s == "").sum())
    num = pd.to_numeric(s.where(~s.isin(["Exempt", ""])), errors="coerce")
    # values that are neither Exempt, blank nor a number (e.g. DTI brackets like '20%-<30%')
    n_other = int(num.isna().sum()) - n_exempt - n_blank
    df[f"{c}_num"] = num
    print(f"{c}: exempt={n_exempt} blank={n_blank} other-nonnumeric={n_other} numeric={int(num.notna().sum())}")
    note = f", brackets {n_other}" if n_other else ""
    log_lines.append(f"{c} (Exempt {n_exempt}, blank {n_blank}{note}; rows affected {n_exempt + n_blank + n_other})")

rows_after, cols_after = df.shape
control_after = pd.to_numeric(df[CONTROL]).sum()
print(f"rows {rows_before} -> {rows_after} | columns {cols_before} -> {cols_after} | "
      f"{CONTROL} total {control_before:,.0f} -> {control_after:,.0f}")

OUT.parent.mkdir(exist_ok=True)
df.to_csv(OUT, index=False, compression="gzip")

LOG.parent.mkdir(exist_ok=True)
kept = [l for l in LOG.read_text(encoding="utf-8").splitlines() if not l.startswith(TAG)] if LOG.exists() else []
if not kept:
    kept = ["# Cleaning log", ""]
line = (f"{TAG} {len(exempt_cols)} columns containing Exempt: new column <column>_num holds the number, "
        f"Exempt and blank set missing (debt_to_income_ratio brackets are not numbers, so also missing), "
        f"original columns kept, of {rows_before} rows: " + "; ".join(log_lines))
LOG.write_text("\n".join(kept + [line]) + "\n", encoding="utf-8")
