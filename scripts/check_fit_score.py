"""Stage 3 hand check: recompute Benton County's fit score WITHOUT the engine, and compare.

Run from the project root:  .venv/Scripts/python -I scripts/check_fit_score.py

1. A sample visitor's points and preferred temperature (below).
2. For each factor, plain Python loops count how many OTHER scored counties Benton is
   at least as good as, turn that into a percentile, and multiply by the weight.
   No pandas ranking is used here, so this is an independent second calculation.
3. The result is compared with lib/scoring.py, which the website uses.
4. output/stage3_hand_check.xlsx repeats the calculation with live Excel formulas,
   so it can be checked a third way by opening it in Excel.
5. Edge cases: 0 points, all points on one factor, more than 100 points.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))                    # so "import lib" finds the project package

from openpyxl import Workbook
from openpyxl.styles import Font

from lib.data import load_counties, split_by_blanks
from lib.factors import FACTORS, KEYS
from lib.scoring import score_counties, weights_from_points

COUNTY = "05007"                                  # Benton County, AR
POINTS = {"rent": 25, "jobmkt": 10, "jobgrowth": 15, "momentum": 10,
          "disaster": 10, "finance": 20, "climate": 10}
PREF = 60                                         # preferred average temperature, deg F

df = load_counties()
scored, excluded, blank_counts = split_by_blanks(df)
n = len(scored)
print(f"counties in file {len(df):,} | scored {n:,} | excluded for blanks {len(excluded):,}")
print(f"blank counts by factor: {blank_counts}")
print(f"sample visitor: points {POINTS} (total {sum(POINTS.values())}), preferred temperature {PREF} F\n")

# ---- 1. independent hand calculation (plain loops) ------------------------------------
total_pts = sum(POINTS.values())
me = scored[scored.GEOID == COUNTY].iloc[0]
print(f"HAND CHECK: {me['name']}  (n = {n} scored counties, so n - 1 = {n - 1} others)")
print(f"{'factor':14s} {'value':>11s} {'direction':>9s} {'others beaten or tied':>22s} "
      f"{'percentile':>10s} {'weight':>7s} {'contribution':>12s}")
hand_fit, hand = 0.0, {}
for f in FACTORS:
    col, d = f["column"], f["direction"]
    mine = me[col]
    others = [v for g, v in zip(scored.GEOID, scored[col]) if g != COUNTY]
    if d == "higher":
        beaten = sum(1 for v in others if v <= mine)
    elif d == "lower":
        beaten = sum(1 for v in others if v >= mine)
    else:  # closer: compare distances from the preference
        beaten = sum(1 for v in others if abs(v - PREF) >= abs(mine - PREF))
    pct = beaten / (n - 1) * 100
    w = POINTS[f["key"]] / total_pts
    hand[f["key"]] = (beaten, pct, w, w * pct)
    hand_fit += w * pct
    print(f"{f['label']:14s} {mine:11.3f} {d:>9s} {beaten:>15,} of {n - 1:,} {pct:10.2f} {w:7.2f} {w * pct:12.3f}")
print(f"{'FIT SCORE':14s} {'':>11s} {'':>9s} {'':>22s} {'':>10s} {'1.00':>7s} {hand_fit:12.3f}")

# ---- 2. the engine ----------------------------------------------------------------------
table, weights, used_equal = score_counties(scored, POINTS, PREF)
row = table[table.GEOID == COUNTY].iloc[0]
print(f"\nENGINE (lib/scoring.py): fit {row.fit:.3f}, rank {row['rank']} of {n}, equal weights used: {used_equal}")
worst = 0.0
for f in FACTORS:
    k = f["key"]
    diff = abs(row[f"pct_{k}"] - hand[k][1])
    worst = max(worst, diff)
    assert diff < 1e-9, f"{k}: engine {row[f'pct_{k}']} vs hand {hand[k][1]}"
assert abs(row.fit - hand_fit) < 1e-9
print(f"MATCH: every percentile and the fit score agree (largest difference {worst:.1e})")
print(f"weights shown to the visitor: {{{', '.join(f'{k}: {w:.0%}' for k, w in weights.items())}}} "
      f"-> sum {sum(weights.values()):.6f}")

print("\nTop 10 for this visitor:")
print(table.head(10)[["rank", "name", "fit"] + [f"pct_{k}" for k in KEYS]].round(1).to_string(index=False))

# ---- 3. Excel workbook with live formulas -------------------------------------------------
wb = Workbook()
ws = wb.active
ws.title = "scored_counties"
cols = [f["column"] for f in FACTORS]
ws.append(["GEOID", "name"] + cols + ["climate_distance_from_pref"])
clim_col = 3 + KEYS.index("climate")                   # column number of the temperature
clim_letter = ws.cell(row=1, column=clim_col).column_letter
dist_letter = ws.cell(row=1, column=3 + len(cols)).column_letter
for i, r in enumerate(scored.itertuples(index=False), start=2):
    ws.append([r.GEOID, r.name] + [getattr(r, c) for c in cols] +
              [f"=ABS({clim_letter}{i}-benton_check!$C$3)"])
last = n + 1

ck = wb.create_sheet("benton_check")
ck["A1"] = f"Hand check: {me['name']} - open in Excel, the formulas compute themselves"
ck["A1"].font = Font(bold=True)
ck["A3"], ck["B3"], ck["C3"] = "Preferred temperature (deg F)", "", PREF
ck["A4"], ck["C4"] = "Scored counties (n)", f"=COUNTA(scored_counties!A2:A{last})"
heads = ["factor", "direction", "Benton value", "others beaten or tied (Excel)", "percentile (Excel)",
         "points", "weight (Excel)", "contribution (Excel)", "percentile (Python engine)", "difference"]
ck.append([])
ck.append(heads)
for c in ck[6]:
    c.font = Font(bold=True)
for j, f in enumerate(FACTORS):
    r = 7 + j
    letter = ws.cell(row=1, column=3 + j).column_letter
    rng = f"scored_counties!{letter}$2:{letter}${last}"
    mine_ref = f"C{r}"
    if f["direction"] == "higher":
        beaten = f"=SUMPRODUCT(--({rng}<={mine_ref}))-1"
    elif f["direction"] == "lower":
        beaten = f"=SUMPRODUCT(--({rng}>={mine_ref}))-1"
    else:
        drng = f"scored_counties!{dist_letter}$2:{dist_letter}${last}"
        beaten = f"=SUMPRODUCT(--({drng}>=ABS({mine_ref}-$C$3)))-1"
    ck.append([f["label"], f["direction"], float(me[f["column"]]), beaten,
               f"=D{r}/($C$4-1)*100", POINTS[f["key"]], f"=F{r}/SUM($F$7:$F${6 + len(FACTORS)})",
               f"=G{r}*E{r}", float(row[f"pct_{f['key']}"]), f"=E{r}-I{r}"])
end = 6 + len(FACTORS)
ck.append(["FIT SCORE", "", "", "", "", f"=SUM(F7:F{end})", f"=SUM(G7:G{end})", f"=SUM(H7:H{end})",
           float(row.fit), f"=H{end + 1}-I{end + 1}"])
for c in ck[end + 1]:
    c.font = Font(bold=True)
for letter, width in zip("ABCDEFGHIJ", [30, 10, 14, 28, 18, 8, 14, 20, 26, 12]):
    ck.column_dimensions[letter].width = width
wb.move_sheet("benton_check", offset=-1)
out = ROOT / "output" / "stage3_hand_check.xlsx"
wb.save(out)
print(f"\nsaved {out.relative_to(ROOT)} (Excel recomputes everything with formulas)")

# ---- 4. edge cases ----------------------------------------------------------------------
print("\nEDGE CASES")
w0, eq = weights_from_points({k: 0 for k in KEYS})
t0, _, _ = score_counties(scored, {}, PREF)
mean_pct = t0[[f"pct_{k}" for k in KEYS]].mean(axis=1)
assert eq and abs(sum(w0.values()) - 1) < 1e-12 and (abs(t0.fit - mean_pct) < 1e-9).all()
print(f"  0 points: equal weights used = {eq}, each weight {w0['rent']:.4f}, fit = plain average of percentiles: OK")

t1, w1, _ = score_counties(scored, {"rent": 100}, PREF)
assert (abs(t1.fit - t1.pct_rent) < 1e-9).all() and w1["rent"] == 1
cheapest = scored.loc[scored.rent_2026_09.idxmin()]
print(f"  100 points on RENT: fit = rent percentile for every county: OK | #1 is {t1.iloc[0]['name']} "
      f"(cheapest rent: {cheapest['name']}, ${cheapest.rent_2026_09:,.0f})")

t2, w2, _ = score_counties(scored, {"rent": 30, "climate": 10}, PREF)
assert abs(w2["rent"] - 0.75) < 1e-12 and abs(w2["climate"] - 0.25) < 1e-12
print("  40 of 100 points used (30 rent, 10 climate): weights 75% / 25%, they add to 100%: OK")

try:
    weights_from_points({"rent": 60, "climate": 50})
    raise AssertionError("110 points should be refused")
except ValueError as e:
    print(f"  110 points: refused ({e}): OK")

for f in FACTORS:
    p = t0[f"pct_{f['key']}"]
    assert p.max() == 100 and p.min() >= 0
print("  every factor: best county = 100, lowest score >= 0: OK")

hot, _, _ = score_counties(scored, {"climate": 100}, 75)
cold, _, _ = score_counties(scored, {"climate": 100}, 45)
print(f"  CLIMATE only, prefer 75 F: #1 {hot.iloc[0]['name']} ({hot.iloc[0].temp_f_2015_2024:.1f} F) | "
      f"prefer 45 F: #1 {cold.iloc[0]['name']} ({cold.iloc[0].temp_f_2015_2024:.1f} F)")
print("\nALL CHECKS PASSED")
