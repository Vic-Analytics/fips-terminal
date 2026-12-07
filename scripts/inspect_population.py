import sys, pandas as pd
p = sys.argv[1]
df = pd.read_csv(p, dtype=str, encoding="latin-1", keep_default_na=False)
print("rows", len(df), "cols", df.shape[1])
print("SUMLEV counts", df.SUMLEV.value_counts().to_dict())
print("STATE n", df.STATE.nunique(), "| STNAME n", df.STNAME.nunique())
print("dup full rows", df.duplicated().sum())
print("dup STATE+COUNTY", df.duplicated(["STATE","COUNTY"]).sum())
print("blank cells per col (nonzero):", {c:int((df[c].str.strip()=="").sum()) for c in df if (df[c].str.strip()=="").any()})
num = df.drop(columns=["SUMLEV","REGION","DIVISION","STATE","COUNTY","STNAME","CTYNAME"])
bad = {}
for c in num:
    n = pd.to_numeric(num[c], errors="coerce")
    nb = int(n.isna().sum() - (num[c].str.strip()=="").sum())
    if nb: bad[c] = (nb, num[c][n.isna()].unique()[:5].tolist())
print("non-numeric values in numeric cols:", bad)
n = num.apply(pd.to_numeric, errors="coerce")
c = df[df.SUMLEV=="050"]; s = df[df.SUMLEV=="040"]
cn = n.loc[c.index]; sn = n.loc[s.index]
print("county rows", len(c), "state rows", len(s))
print("POPESTIMATE2024 min/max", cn.POPESTIMATE2024.min(), cn.POPESTIMATE2024.max())
print("POPESTIMATE2024 sum counties", int(cn.POPESTIMATE2024.sum()), "sum states", int(sn.POPESTIMATE2024.sum()))
print("POPESTIMATE2024 sum all rows", int(n.POPESTIMATE2024.sum()))
print("zero/negative pop 2024:", int((cn.POPESTIMATE2024<=0).sum()))
chk = (cn.POPESTIMATE2020+cn.NPOPCHG2021+cn.NPOPCHG2022+cn.NPOPCHG2023+cn.NPOPCHG2024-cn.POPESTIMATE2024).abs()
print("pop2020+chg != pop2024 rows:", int((chk>1).sum()))
print("state/county code lengths", df.STATE.str.len().unique(), df.COUNTY.str.len().unique())
print("CTYNAME with odd chars:", df.CTYNAME[df.CTYNAME.str.contains(r"[^\x20-\x7e]")].tolist()[:10])
print("States by county count (min/max):", c.groupby("STATE").size().min(), c.groupby("STATE").size().max())
print(df.iloc[:,:7].head(3).to_string())
print(df.dtypes.shape)
