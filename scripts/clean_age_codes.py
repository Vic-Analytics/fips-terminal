"""Step 2: applicant_age and co-applicant_age hold age brackets plus the codes
8888 (not applicable) and 9999 (no co-applicant). Add applicant_age_clean and
co_applicant_age_clean, keeping the brackets as text and setting both codes to
missing. The original columns are kept, and no row is removed.

Run after clean_exempt_to_numeric.py (this step adds columns to its output):
    python -I scripts/clean_age_codes.py
Never touches data_raw; updates output/cleaning_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
LOG = ROOT / "output" / "cleaning_log.md"
CONTROL = "loan_amount"
TAG = "[step 2 age_codes]"
CODES = ["8888", "9999"]
PAIRS = {"applicant_age": "applicant_age_clean", "co-applicant_age": "co_applicant_age_clean"}

df = pd.read_csv(CLEAN, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
rows_before, cols_before = df.shape
control_before = pd.to_numeric(df[CONTROL]).sum()

log_lines = []
for src, dst in PAIRS.items():
    s = df[src]
    counts = {code: int((s == code).sum()) for code in CODES}
    n_blank = int((s == "").sum())
    new = s.where(~s.isin(CODES) & (s != ""))
    df[dst] = new.fillna("")  # missing is written as an empty field
    print(f"{src}: " + ", ".join(f"{k}={v}" for k, v in counts.items()) + f", blank={n_blank}"
          f" | {dst}: values={int((df[dst] != '').sum())}, missing={int((df[dst] == '').sum())}")
    log_lines.append(f"{src} -> {dst} (8888 {counts['8888']}, 9999 {counts['9999']}; "
                     f"rows affected {counts['8888'] + counts['9999']})")

rows_after, cols_after = df.shape
control_after = pd.to_numeric(df[CONTROL]).sum()
print(f"rows {rows_before} -> {rows_after} | columns {cols_before} -> {cols_after} | "
      f"{CONTROL} total {control_before:,.0f} -> {control_after:,.0f}")

df.to_csv(CLEAN, index=False, compression="gzip")

kept = [l for l in LOG.read_text(encoding="utf-8").splitlines() if not l.startswith(TAG)]
line = (f"{TAG} applicant_age and co-applicant_age: new columns keep the brackets as text and set the codes "
        f"8888 and 9999 missing, original columns kept, of {rows_before} rows: " + "; ".join(log_lines))
LOG.write_text("\n".join(kept + [line]) + "\n", encoding="utf-8")
