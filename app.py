import pandas as pd
import streamlit as st

st.set_page_config(page_title="DIAMOND MO MATCHER", layout="wide")
st.title("DIAMOND MO MATCHER")
st.caption("Cert, Shape, Carat, Col, Clarity નાખીને TOTAL STONE, FAST STONE અને 2% / 5% / 10% MO જુઓ.")

uploaded = st.file_uploader("Inventory CSV upload કરો (columns: cert, shape, carat, col, clarity)", type=["csv"])

c1, c2, c3, c4, c5 = st.columns(5)
cert_in = c1.text_input("Cert").strip()
shape_in = c2.text_input("Shape").strip()
carat_in = c3.text_input("Carat").strip()
col_in = c4.text_input("Col").strip()
clarity_in = c5.text_input("Clarity").strip()

if st.button("SEARCH MO", type="primary"):
    if uploaded is None:
        st.error("પહેલા inventory CSV file upload કરો.")
        st.stop()

    df = pd.read_csv(uploaded, dtype=str).fillna("")
    df.columns = [c.strip().lower() for c in df.columns]
    df["carat_num"] = pd.to_numeric(df["carat"], errors="coerce")

    mask = pd.Series(True, index=df.index)
    if cert_in:
        mask &= df["cert"].str.strip().str.lower().eq(cert_in.lower())
    if shape_in:
        mask &= df["shape"].str.strip().str.lower().eq(shape_in.lower())
    if col_in:
        mask &= df["col"].str.strip().str.upper().eq(col_in.upper())
    if clarity_in:
        mask &= df["clarity"].str.strip().str.upper().eq(clarity_in.upper())

    matched = df[mask].copy()
    total_stone = len(matched)
    fast_stone = matched.iloc[0]["cert"] if total_stone > 0 else "N/A"

    mo_2 = mo_5 = mo_10 = 0
    try:
        target_ct = float(carat_in)
        valid_ct = matched["carat_num"].dropna()
        mo_2 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.02).sum())
        mo_5 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.05).sum())
        mo_10 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.10).sum())
    except ValueError:
        st.info("Carat numeric ન હોવાથી 2%/5%/10% MO count 0 બતાવ્યો છે.")

    st.subheader("Summary")
    st.table([{
        "TOTAL STONE": total_stone,
        "FAST STONE": fast_stone,
        "2% MO": mo_2,
        "5% MO": mo_5,
        "10% MO": mo_10,
    }])

    if total_stone > 0:
        st.subheader("Matched Stones")
        show_cols = [c for c in ["cert", "shape", "carat", "col", "clarity"] if c in matched.columns]
        st.dataframe(matched[show_cols], use_container_width=True)
import pandas as pd
import streamlit as st

st.set_page_config(page_title="AUTO PRICING & MO MATCHER", layout="wide")
st.title("AUTO PRICING & MO MATCHER")
st.caption("Inventory CSV upload કરો, Cert/4C નાખો અને Auto Price + TOTAL/FAST STONE + 2%/5%/10% MO જુઓ.")

uploaded = st.file_uploader(
    "Inventory CSV upload કરો (columns: cert, shape, carat, col, clarity; optional: rap_price / price)",
    type=["csv"],
)

p1, p2 = st.columns(2)
markup_pct = p1.number_input("Auto Pricing Markup / Discount (%)", value=0.0, step=0.5)
fast_sort_col = p2.selectbox("FAST STONE Rule", ["First Match", "Lowest Price"])

c1, c2, c3, c4, c5 = st.columns(5)
cert_in = c1.text_input("Cert").strip()
shape_in = c2.text_input("Shape").strip()
carat_in = c3.text_input("Carat").strip()
col_in = c4.text_input("Col").strip()
clarity_in = c5.text_input("Clarity").strip()

if st.button("CALCULATE NOW", type="primary"):
    if uploaded is None:
        st.error("પહેલા inventory CSV file upload કરો.")
        st.stop()

    df = pd.read_csv(uploaded, dtype=str).fillna("")
    df.columns = [c.strip().lower() for c in df.columns]
    df["carat_num"] = pd.to_numeric(df["carat"], errors="coerce")

    price_col = "price" if "price" in df.columns else ("rap_price" if "rap_price" in df.columns else None)
    if price_col:
        df["base_price_num"] = pd.to_numeric(df[price_col], errors="coerce")
        df["auto_price"] = (df["base_price_num"] * (1 + markup_pct / 100.0)).round(2)
    else:
        df["auto_price"] = None

    mask = pd.Series(True, index=df.index)
    if cert_in:
        mask &= df["cert"].str.strip().str.lower().eq(cert_in.lower())
    if shape_in:
        mask &= df["shape"].str.strip().str.lower().eq(shape_in.lower())
    if col_in:
        mask &= df["col"].str.strip().str.upper().eq(col_in.upper())
    if clarity_in:
        mask &= df["clarity"].str.strip().str.upper().eq(clarity_in.upper())

    matched = df[mask].copy()
    if fast_sort_col == "Lowest Price" and "auto_price" in matched.columns and matched["auto_price"].notna().any():
        matched = matched.sort_values(by="auto_price", ascending=True, na_position="last")

    total_stone = len(matched)
    fast_stone = matched.iloc[0]["cert"] if total_stone > 0 else "N/A"
    fast_auto_price = matched.iloc[0]["auto_price"] if (total_stone > 0 and price_col) else "N/A"

    mo_2 = mo_5 = mo_10 = 0
    try:
        target_ct = float(carat_in)
        valid_ct = matched["carat_num"].dropna()
        mo_2 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.02).sum())
        mo_5 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.05).sum())
        mo_10 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.10).sum())
    except ValueError:
        st.info("Carat numeric ન હોવાથી 2%/5%/10% MO count 0 બતાવ્યો છે.")

    st.subheader("Summary")
    st.table([{
        "TOTAL STONE": total_stone,
        "FAST STONE": fast_stone,
        "FAST AUTO PRICE": fast_auto_price,
        "2% MO": mo_2,
        "5% MO": mo_5,
        "10% MO": mo_10,
    }])

    if total_stone > 0:
        st.subheader("Matched Stones")
        show_cols = [c for c in ["cert", "shape", "carat", "col", "clarity", price_col, "auto_price"] if c and c in matched.columns]
        st.dataframe(matched[show_cols], use_container_width=True)
import io
import pandas as pd
import streamlit as st

st.set_page_config(page_title="AUTO PRICING & MO MATCHER", layout="wide")
st.title("AUTO PRICING & MO MATCHER")

uploaded = st.file_uploader(
    "Inventory CSV / Excel upload કરો (columns: cert, shape, carat, col, clarity; optional: price)",
    type=["csv", "xlsx"],
)

p1, p2 = st.columns(2)
markup_pct = p1.number_input("Auto Pricing Markup / Discount (%)", value=0.0, step=0.5)
fast_sort_col = p2.selectbox("FAST STONE Rule", ["First Match", "Lowest Price"])

c1, c2, c3, c4, c5 = st.columns(5)
cert_in = c1.text_input("Cert").strip()
shape_in = c2.text_input("Shape").strip()
carat_in = c3.text_input("Carat").strip()
col_in = c4.text_input("Col").strip()
clarity_in = c5.text_input("Clarity").strip()

if st.button("CALCULATE NOW", type="primary"):
    if uploaded is None:
        st.error("પહેલા CSV અથવા Excel file upload કરો.")
        st.stop()

    if uploaded.name.lower().endswith(".xlsx"):
        df = pd.read_excel(uploaded, dtype=str).fillna("")
    else:
        df = pd.read_csv(uploaded, dtype=str).fillna("")

    df.columns = [c.strip().lower() for c in df.columns]
    df["carat_num"] = pd.to_numeric(df["carat"], errors="coerce")

    price_col = "price" if "price" in df.columns else ("rap_price" if "rap_price" in df.columns else None)
    if price_col:
        df["base_price_num"] = pd.to_numeric(df[price_col], errors="coerce")
        df["auto_price"] = (df["base_price_num"] * (1 + markup_pct / 100.0)).round(2)
    else:
        df["auto_price"] = None

    mask = pd.Series(True, index=df.index)
    if cert_in:
        mask &= df["cert"].str.strip().str.lower().eq(cert_in.lower())
    if shape_in:
        mask &= df["shape"].str.strip().str.lower().eq(shape_in.lower())
    if col_in:
        mask &= df["col"].str.strip().str.upper().eq(col_in.upper())
    if clarity_in:
        mask &= df["clarity"].str.strip().str.upper().eq(clarity_in.upper())

    matched = df[mask].copy()
    if fast_sort_col == "Lowest Price" and "auto_price" in matched.columns and matched["auto_price"].notna().any():
        matched = matched.sort_values(by="auto_price", ascending=True, na_position="last")

    total_stone = len(matched)
    fast_stone = matched.iloc[0]["cert"] if total_stone > 0 else "N/A"
    fast_auto_price = matched.iloc[0]["auto_price"] if (total_stone > 0 and price_col) else "N/A"

    mo_2 = mo_5 = mo_10 = 0
    try:
        target_ct = float(carat_in)
        valid_ct = matched["carat_num"].dropna()
        mo_2 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.02).sum())
        mo_5 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.05).sum())
        mo_10 = int((valid_ct.sub(target_ct).abs() <= target_ct * 0.10).sum())
    except ValueError:
        st.info("Carat numeric ન હોવાથી 2%/5%/10% MO count 0 બતાવ્યો છે.")

    summary_df = pd.DataFrame([{
        "TOTAL STONE": total_stone,
        "FAST STONE": fast_stone,
        "FAST AUTO PRICE": fast_auto_price,
        "2% MO": mo_2,
        "5% MO": mo_5,
        "10% MO": mo_10,
    }])

    st.subheader("Summary")
    st.table(summary_df)

    if total_stone > 0:
        show_cols = [c for c in ["cert", "shape", "carat", "col", "clarity", price_col, "auto_price"] if c and c in matched.columns]
        st.subheader("Matched Stones")
        st.dataframe(matched[show_cols], use_container_width=True)

        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            summary_df.to_excel(writer, sheet_name="Summary", index=False)
            matched[show_cols].to_excel(writer, sheet_name="Matched", index=False)
        st.download_button(
            "Download Excel Result (.xlsx)",
            data=buf.getvalue(),
            file_name="diamond_mo_result.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
