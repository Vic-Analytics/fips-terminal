"""Export: write the cleaned loan file (after steps 1-6) as plain CSV.
Changes nothing in the data; every value is written as the text it already has.

Run last:  python -I scripts/export_clean_csv.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data_clean" / "hmda_lar_nwa_2020_2024_clean.csv.gz"
OUT = ROOT / "data_clean" / "hmda_nwa_2020_2024_clean.csv"

df = pd.read_csv(SRC, compression="gzip", dtype=str, keep_default_na=False, na_values=[])
df.to_csv(OUT, index=False)
print(f"rows {len(df)} | columns {df.shape[1]} | loan_amount total {pd.to_numeric(df['loan_amount']).sum():,.0f}")
