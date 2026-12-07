"""Prep Census County Business Patterns 2023: finance & insurance businesses per county.

Input  (never changed): data_raw/cbp/cbp23co.zip   (Census CBP 2023, county file)
Output: data_clean/cbp_finance_2023.csv   columns GEOID, cbp_total_est, finance_est

Run from the project root:  .venv/Scripts/python -I scripts/prep_cbp_finance.py

The file splits the county code into two columns (fipstate, fipscty). We read both as
text so the leading zeros stay, and glue them into the 5-character GEOID.
NAICS code "52----" is sector 52, Finance and Insurance; "------" is all industries.
Control total for this file: the sum of the est (establishments) column.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from log_util import ROOT, examples, write_log_block

log = []


def report(step, df):
    print(f"[{step}] rows {len(df):,} | cols {df.shape[1]} | est total (control total) "
          f"{int(pd.to_numeric(df.est).sum()):,}")


cbp = pd.read_csv(ROOT / "data_raw" / "cbp" / "cbp23co.zip", dtype=str, keep_default_na=False)
report("read cbp23co", cbp)
print("  key part lengths: fipstate", cbp.fipstate.str.len().unique().tolist(),
      "fipscty", cbp.fipscty.str.len().unique().tolist())

# Step 1 (cleaning): build the county key as text from the two split columns.
cbp["GEOID"] = cbp.fipstate + cbp.fipscty
report("step 1 build GEOID", cbp)
log.append(f"[step 9 cbp_geoid] new column GEOID = fipstate + fipscty (text, leading zeros kept); "
           f"rows affected {len(cbp)} of {len(cbp)}")

# Filter A: drop the 'statewide' rows (county code 999 = businesses with no fixed county).
before = len(cbp)
cbp = cbp[cbp.fipscty != "999"].copy()
print(f"[filter county 999] rows before {before:,}, after {len(cbp):,}")
report("after filter 999", cbp)
log.append(f"[filter cbp_statewide] drop fipscty 999 (statewide, no county): rows before {before}, after {len(cbp)}")

# Filter B: two industry rows per county: all industries, and finance & insurance.
tot = cbp[cbp.naics == "------"][["GEOID", "est"]].rename(columns={"est": "cbp_total_est"})
fin = cbp[cbp.naics == "52----"][["GEOID", "est"]].rename(columns={"est": "finance_est"})
print(f"[filter naics] rows before {len(cbp):,}; all-industry rows {len(tot):,}; finance (52) rows {len(fin):,}")
print(f"  key unique: all-industry {tot.GEOID.is_unique}, finance {fin.GEOID.is_unique}")
log.append(f"[filter cbp_naics] keep naics '------' (all industries): rows before {len(cbp)}, after {len(tot)}; "
           f"keep naics '52----' (finance & insurance): rows before {len(cbp)}, after {len(fin)}")

# Join finance onto the list of counties CBP covers. CBP publishes a row whenever a county
# has at least one business in that industry, so a covered county with no row has 0.
print(f"join: spine = all-industry rows ({len(tot)}), key GEOID text/text, unique {tot.GEOID.is_unique}/"
      f"{fin.GEOID.is_unique}; expected rows out {len(tot)}")
m = tot.merge(fin, on="GEOID", how="left", indicator=True)
no_fin = m._merge == "left_only"
assert len(m) == len(tot)
print(f"  rows in {len(tot)} / {len(fin)}, out {len(m)}, matched {int((~no_fin).sum())}, "
      f"spine unmatched {int(no_fin.sum())} {examples(m[no_fin].GEOID)}, "
      f"other unmatched {int((~fin.GEOID.isin(tot.GEOID)).sum())}")
m = m.drop(columns="_merge")

# Step 2 (cleaning): est text -> numbers in new columns; no finance row -> 0.
m["cbp_total_est"] = pd.to_numeric(m.cbp_total_est)
m["finance_est"] = pd.to_numeric(m.finance_est).fillna(0).astype(int)
log.append(f"[step 10 cbp_finance_zero] finance_est: counties CBP covers but with no NAICS 52 row set to 0 "
           f"(no finance businesses); rows affected {int(no_fin.sum())} of {len(m)}")
print(f"[step 2 zero-fill] rows {len(m)} | cols {m.shape[1]} | finance_est total {int(m.finance_est.sum()):,} | "
      f"all-industry est total {int(m.cbp_total_est.sum()):,}")

out = ROOT / "data_clean" / "cbp_finance_2023.csv"
m.to_csv(out, index=False)
print(f"saved {out.relative_to(ROOT)}: rows {len(m)}, cols {m.shape[1]}")
print("Benton County AR (05007):", m[m.GEOID == "05007"].to_dict("records"))
write_log_block("prep_cbp_finance", log)
