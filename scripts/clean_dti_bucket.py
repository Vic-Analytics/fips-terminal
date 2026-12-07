"""Step 3: add dti_bucket from debt_to_income_ratio. Published brackets are kept
as they are, the whole numbers 36-49 go into one bracket '36%-49%', and 'Exempt'
and blank become missing. The original column is kept, and no row is removed.

Run after clean_exempt_to_numeric.py (this step adds a column to its output):
    python -I scripts/clean_dti_bucket.py
Never touches data_raw; updates output/cleaning_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
LOG = ROOT / "output" / "cleaning_log.md"
CONTROL = "loan_amount"
TAG = "[step 3 dti_bucket]"
SRC = "debt_to_income_ratio"
PUBLISHED = ["<20%", "20%-<30%", "30%-<36%", "50%-60%", ">60%"]
WHOLE_BUCKET = "36%-49%"

df = pd.read_csv(CLEAN, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
rows_before, cols_before = df.shape
control_before = pd.to_numeric(df[CONTROL]).sum()

s = df[SRC]
is_whole = s.str.fullmatch(r"\d+")
if not s[is_whole].astype(int).between(36, 49).all():
    raise SystemExit("whole numbers outside 36-49 found; stop and ask")
is_pub = s.isin(PUBLISHED)
n_exempt = int((s == "Exempt").sum())
n_blank = int((s == "").sum())
unexpected = ~(is_whole | is_pub | (s == "Exempt") | (s == ""))
if unexpected.any():
    raise SystemExit(f"unexpected values: {s[unexpected].unique()}")

bucket = s.where(is_pub, "")
bucket[is_whole] = WHOLE_BUCKET
df["dti_bucket"] = bucket  # missing is written as an empty field

rows_after, cols_after = df.shape
control_after = pd.to_numeric(df[CONTROL]).sum()
counts = df["dti_bucket"].value_counts()
for b in ["<20%", "20%-<30%", "30%-<36%", WHOLE_BUCKET, "50%-60%", ">60%"]:
    print(f"{b}: {int(counts.get(b, 0))}")
print(f"missing: {int((df['dti_bucket'] == '').sum())} (Exempt {n_exempt}, blank {n_blank})")
print(f"rows {rows_before} -> {rows_after} | columns {cols_before} -> {cols_after} | "
      f"{CONTROL} total {control_before:,.0f} -> {control_after:,.0f}")

df.to_csv(CLEAN, index=False, compression="gzip")

line = (f"{TAG} {SRC}: new column dti_bucket keeps the published brackets, groups the whole numbers 36-49 "
        f"({int(is_whole.sum())}) into '{WHOLE_BUCKET}', sets Exempt ({n_exempt}) and blank ({n_blank}) missing; "
        f"rows affected {int(is_whole.sum()) + n_exempt + n_blank} of {rows_before}")
kept = [l for l in LOG.read_text(encoding="utf-8").splitlines() if not l.startswith(TAG)]
LOG.write_text("\n".join(kept + [line]) + "\n", encoding="utf-8")
