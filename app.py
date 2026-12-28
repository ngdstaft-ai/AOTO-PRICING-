import io
import pandas as pd
from google.colab import files

uploaded = files.upload()
names = list(uploaded.keys())

def read_any(fname):
    data = uploaded[fname]
    return pd.read_csv(io.BytesIO(data)) if fname.lower().endswith(".csv") else pd.read_excel(io.BytesIO(data))

ngd_df = read_any(names[0])
vdb_df = read_any(names[1])

def norm_s(s):
    return s.astype(str).str.strip().str.upper()

def find_col(cols, cands):
    low = {str(c).strip().lower(): c for c in cols}
    for k in cands:
        if k in low:
            return low[k]
    for c in cols:
        cl = str(c).strip().lower()
        if any(k in cl for k in cands):
            return c
    return None

n_cert = find_col(ngd_df.columns, ["cert", "lab"])
n_shape = find_col(ngd_df.columns, ["shape"])
n_carat = find_col(ngd_df.columns, ["carat"])
n_col = find_col(ngd_df.columns, ["col", "color"])
n_clar = find_col(ngd_df.columns, ["clarity"])

v_cert = find_col(vdb_df.columns, ["lab", "cert"])
v_shape = find_col(vdb_df.columns, ["shape"])
v_carat = find_col(vdb_df.columns, ["weight", "carat", "size"])
v_col = find_col(vdb_df.columns, ["color", "col"])
v_clar = find_col(vdb_df.columns, ["clarity"])
v_ppc = find_col(vdb_df.columns, ["ppc", "price per carat", "price/ct", "price"])

v = vdb_df.copy()
v["_cert"] = norm_s(v[v_cert])
v["_shape"] = norm_s(v[v_shape])
v["_col"] = norm_s(v[v_col])
v["_clar"] = norm_s(v[v_clar])
v["_carat"] = pd.to_numeric(v[v_carat], errors="coerce")
v["_ppc"] = pd.to_numeric(v[v_ppc].astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce")

tol = 0.05
total_d, top_ppc, second_ppc, avg_ppc = [], [], [], []

for _, r in ngd_df.iterrows():
    c_val = pd.to_numeric(r[n_carat], errors="coerce")
    if pd.isna(c_val):
        total_d.append(0); top_ppc.append(""); second_ppc.append(""); avg_ppc.append("")
        continue

    m = v[
        (v["_cert"] == str(r[n_cert]).strip().upper()) &
        (v["_shape"] == str(r[n_shape]).strip().upper()) &
        (v["_col"] == str(r[n_col]).strip().upper()) &
        (v["_clar"] == str(r[n_clar]).strip().upper()) &
        (v["_carat"].between(c_val - tol, c_val + tol))
    ]["_ppc"].dropna().sort_values(ascending=False)

    total_d.append(len(m))
    top_ppc.append(round(float(m.iloc[0]), 2) if len(m) >= 1 else "")
    second_ppc.append(round(float(m.iloc[1]), 2) if len(m) >= 2 else "")
    avg_ppc.append(round(float(m.mean()), 2) if len(m) >= 1 else "")

out = ngd_df.copy()
out["Total Diamond"] = total_d
out["Top PPC"] = top_ppc
out["Second PPC"] = second_ppc
out["VDB Avg PPC"] = avg_ppc

out.to_excel("NGD_VDB_MATCHED.xlsx", index=False)
files.download("NGD_VDB_MATCHED.xlsx")
