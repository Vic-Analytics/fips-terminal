"""Step 4: for each field listed in data_raw/hmda_codes.csv, add '<field>_label'
right after the code column, using the label for that field and code.
The code columns are kept, and no row is removed. A code with no label gets a
missing label and is reported.

Run after clean_exempt_to_numeric.py (this step adds columns to its output):
    python -I scripts/clean_code_labels.py
Never touches data_raw; updates output/cleaning_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CODES = ROOT / "data_raw" / "hmda_codes.csv"
CLEAN = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
LOG = ROOT / "output" / "cleaning_log.md"
CONTROL = "loan_amount"
TAG = "[step 4 code_labels]"

codes = pd.read_csv(CODES, dtype=str, keep_default_na=False, na_values=[])
if codes.duplicated(["field", "code"]).any():
    raise SystemExit("hmda_codes.csv has a repeated field+code; stop and ask")

df = pd.read_csv(CLEAN, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
rows_before, cols_before = df.shape
control_before = pd.to_numeric(df[CONTROL]).sum()

log_lines = []
unlabeled = {}
for field, grp in codes.groupby("field", sort=False):
    label_col = f"{field}_label"
    if label_col in df.columns:
        df = df.drop(columns=label_col)
    mapping = dict(zip(grp["code"], grp["label"]))
    labels = df[field].map(mapping)
    df.insert(df.columns.get_loc(field) + 1, label_col, labels.fillna(""))
    missing_codes = df.loc[labels.isna(), field].value_counts()
    unlabeled[field] = missing_codes.to_dict()
    n_missing = int(labels.isna().sum())
    print(f"{field}: {len(mapping)} labels in codes file, codes with no label: {unlabeled[field] or 'none'}")
    log_lines.append(f"{field} -> {label_col} (rows affected {rows_before - n_missing}, codes with no label {n_missing})")

print("\naction_taken_label counts:")
for lab, n in df["action_taken_label"].value_counts().items():
    print(f"  {lab or '<missing>'}: {n}")

rows_after, cols_after = df.shape
control_after = pd.to_numeric(df[CONTROL]).sum()
print(f"\nrows {rows_before} -> {rows_after} | columns {cols_before} -> {cols_after} | "
      f"{CONTROL} total {control_before:,.0f} -> {control_after:,.0f}")

df.to_csv(CLEAN, index=False, compression="gzip")

kept = [l for l in LOG.read_text(encoding="utf-8").splitlines() if not l.startswith(TAG)]
line = (f"{TAG} {len(log_lines)} code fields in hmda_codes.csv: new column <field>_label next to each code column, "
        f"original columns kept, of {rows_before} rows: " + "; ".join(log_lines))
LOG.write_text("\n".join(kept + [line]) + "\n", encoding="utf-8")
