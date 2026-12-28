import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="AUTO PRICING & MO MATCHER", layout="wide")

st.title("AUTO PRICING & MO MATCHER")
st.caption("Inventory CSV upload કરો, Cert/4C નાખો અને Auto Price + TOTAL/FAST STONE + 2%/5%/10% MO જુઓ.")

# -----------------------------
# Helper functions
# -----------------------------
EXPECTED_COLS = ["cert", "shape", "carat", "col", "clarity", "rap_price", "price"]


def normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    # Common aliases
    rename_map = {
        "certificate": "cert",
        "cert_no": "cert",
        "color": "col",
        "rap": "rap_price",
        "amount": "price",
    }
    df.rename(columns=rename_map, inplace=True)

    for col in ["cert", "shape", "col", "clarity"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.upper()
        else:
            df[col] = ""

    for col in ["carat", "rap_price", "price"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            df[col] = np.nan

    # Fallback base price if price is missing and rap_price exists
    if "base_price" not in df.columns:
        df["base_price"] = df["price"].fillna(df["rap_price"])
    return df


def compute_mo_table(base_price: float, markup_pct: float, fast_rule: str) -> dict:
    if pd.isna(base_price) or base_price <= 0:
        return {
            "auto_price": 0.0,
            "total": 0.0,
            "fast_stone": 0.0,
            "mo_2": 0.0,
            "mo_5": 0.0,
            "mo_10": 0.0,
        }

    auto_price = base_price * (1.0 + markup_pct / 100.0)

    if fast_rule == "First Match":
        fast_stone = auto_price * 0.98
    elif fast_rule == "Aggressive (-5%)":
        fast_stone = auto_price * 0.95
    else:
        fast_stone = auto_price

    total = auto_price + fast_stone

    return {
        "auto_price": round(auto_price, 2),
        "total": round(total, 2),
        "fast_stone": round(fast_stone, 2),
        "mo_2": round(auto_price * 0.98, 2),
        "mo_5": round(auto_price * 0.95, 2),
        "mo_10": round(auto_price * 0.90, 2),
    }


# -----------------------------
# 1. MO Search Section (Unique keys)
# -----------------------------
st.subheader("MO Search")
m1, m2, m3, m4, m5 = st.columns(5)
mo_cert = m1.text_input("Cert", key="mo_search_cert").strip().upper()
mo_shape = m2.text_input("Shape", key="mo_search_shape").strip().upper()
mo_carat = m3.text_input("Carat", key="mo_search_carat").strip()
mo_col = m4.text_input("Col", key="mo_search_col").strip().upper()
mo_clarity = m5.text_input("Clarity", key="mo_search_clarity").strip().upper()

search_clicked = st.button("SEARCH MO", key="btn_search_mo", type="primary")

# -----------------------------
# 2. Inventory CSV Upload
# -----------------------------
st.markdown("### Inventory CSV upload કરો (columns: cert, shape, carat, col, clarity; optional: rap_price / price)")
uploaded_file = st.file_uploader("Upload", type=["csv"], key="inventory_csv_uploader")

p1, p2 = st.columns(2)
markup_pct = p1.number_input(
    "Auto Pricing Markup / Discount (%)",
    min_value=-90.0,
    max_value=500.0,
    value=0.0,
    step=0.5,
    key="auto_pricing_markup_pct",
)
fast_rule = p2.selectbox(
    "FAST STONE Rule",
    options=["First Match", "Aggressive (-5%)", "No Discount"],
    index=0,
    key="fast_stone_rule_select",
)

# -----------------------------
# 3. Direct Cert / 4C Input (Line 80 equivalent, unique keys)
# -----------------------------
st.markdown("### Direct Cert / 4C Lookup")
c1, c2, c3, c4, c5 = st.columns(5)
cert_in = c1.text_input("Cert", key="auto_cert_in").strip().upper()
shape_in = c2.text_input("Shape", key="auto_shape_in").strip().upper()
carat_in = c3.text_input("Carat", key="auto_carat_in").strip()
col_in = c4.text_input("Col", key="auto_col_in").strip().upper()
clarity_in = c5.text_input("Clarity", key="auto_clarity_in").strip().upper()

manual_base_price = st.number_input(
    "Manual Base Price (જો CSV માં match ન મળે તો)",
    min_value=0.0,
    value=0.0,
    step=10.0,
    key="manual_base_price_in",
)

# -----------------------------
# 4. Data Processing & Matching
# -----------------------------
df = pd.DataFrame(columns=EXPECTED_COLS + ["base_price"])
if uploaded_file is not None:
    try:
        raw_df = pd.read_csv(uploaded_file)
        df = normalize_df(raw_df)
        st.success(f"CSV loaded: {len(df)} rows")
    except Exception as e:
        st.error(f"CSV વાંચવામાં ભૂલ આવી: {e}")

# Filter for MO Search button
if search_clicked:
    if df.empty:
        st.warning("પહેલા Inventory CSV upload કરો.")
    else:
        mask = pd.Series(True, index=df.index)
        if mo_cert:
            mask &= df["cert"].str.contains(mo_cert, na=False)
        if mo_shape:
            mask &= df["shape"] == mo_shape
        if mo_col:
            mask &= df["col"] == mo_col
        if mo_clarity:
            mask &= df["clarity"] == mo_clarity
        if mo_carat:
            try:
                target_carat = float(mo_carat)
                mask &= np.isclose(df["carat"], target_carat, atol=0.02)
            except ValueError:
                st.warning("Carat માટે valid number નાખો (દા.ત. 0.50).")

        matches = df[mask].copy()
        st.subheader(f"MO Search Results ({len(matches)})")
        if matches.empty:
            st.info("કોઈ match મળ્યું નથી.")
        else:
            calc_rows = matches["base_price"].apply(
                lambda x: pd.Series(compute_mo_table(x, markup_pct, fast_rule))
            )
            result_df = pd.concat([matches.reset_index(drop=True), calc_rows.reset_index(drop=True)], axis=1)
            st.dataframe(result_df, use_container_width=True)

# Direct Cert / 4C Auto Price calculation
selected_price = manual_base_price
matched_row = pd.DataFrame()

if not df.empty and (cert_in or shape_in or col_in or clarity_in or carat_in):
    m = pd.Series(True, index=df.index)
    if cert_in:
        m &= df["cert"] == cert_in
    if shape_in:
        m &= df["shape"] == shape_in
    if col_in:
        m &= df["col"] == col_in
    if clarity_in:
        m &= df["clarity"] == clarity_in
    if carat_in:
        try:
            m &= np.isclose(df["carat"], float(carat_in), atol=0.02)
        except ValueError:
            pass

    matched_row = df[m]
    if not matched_row.empty and pd.notna(matched_row.iloc[0]["base_price"]):
        selected_price = float(matched_row.iloc[0]["base_price"])

metrics = compute_mo_table(selected_price, markup_pct, fast_rule)

st.subheader("Auto Price & MO Summary")
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Auto Price", f"{metrics['auto_price']:,.2f}")
k2.metric("TOTAL", f"{metrics['total']:,.2f}")
k3.metric("FAST STONE", f"{metrics['fast_stone']:,.2f}")
k4.metric("2% MO", f"{metrics['mo_2']:,.2f}")
k5.metric("5% MO", f"{metrics['mo_5']:,.2f}")
k6.metric("10% MO", f"{metrics['mo_10']:,.2f}")

if not matched_row.empty:
    st.caption("Matched Inventory Row:")
    st.dataframe(matched_row, use_container_width=True)
rename_map = {
    "stone id": "cert",
    "certificate": "cert",
    "cert_no": "cert",
    "color": "col",
    "rap": "rap_price",
    "old rate": "price",
    "amount": "price",
    "cut": "cut",
    "pol": "pol",
    "sym": "sym",
}
import pandas as pd
import streamlit as st

def normalize_vdb_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    rename_map = {
        "stock id": "stone_id",
        "vdb id": "stone_id",
        "pan no": "pan",
        "pan number": "pan",
        "vendor pan": "pan",
        "price/ct": "rap_price",
        "rap": "rap_price",
        "rap price": "rap_price",
        "old rate": "old_rate",
        "ct. from": "ct_from",
        "final adjusted result": "final_adjusted_result",
        "top ppc": "top_ppc",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    for col in ["pan", "rap_price", "old_rate", "final_adjusted_result", "top_ppc"]:
        if col not in df.columns:
            df[col] = None

    # જો rap_price ખાલી હોય તો old_rate અથવા final_adjusted_result પરથી fallback
    df["rap_price"] = pd.to_numeric(df["rap_price"], errors="coerce")
    df["old_rate"] = pd.to_numeric(df["old_rate"], errors="coerce")
    df["final_adjusted_result"] = pd.to_numeric(df["final_adjusted_result"], errors="coerce")
    df["rap_price"] = df["rap_price"].fillna(df["old_rate"]).fillna(df["final_adjusted_result"])

    df["pan"] = df["pan"].fillna("").astype(str).replace({"None": "", "nan": ""})
    return df

# Sidebar / Main માં VDB Export (CSV/XLSX) અપલોડ કરવા માટે:
vdb_file = st.file_uploader("Upload VDB Export (CSV / XLSX)", type=["csv", "xlsx"], key="vdb_upload")
if vdb_file is not None:
    vdb_df = pd.read_csv(vdb_file) if vdb_file.name.endswith(".csv") else pd.read_excel(vdb_file)
    vdb_df = normalize_vdb_df(vdb_df)
    st.session_state["vdb_df"] = vdb_df
