import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# ---------------------------------------
# APP CONFIG
# ---------------------------------------
st.set_page_config(page_title="Dashboard Penjualan & Laba",
                   layout="wide",
                   page_icon="📈")

st.title("📊 Dashboard Analisis Penjualan & Laba")
st.markdown(
    "Aplikasi ini dapat berjalan **tanpa upload file**, karena sudah menggunakan dummy data. "
    "Namun jika ingin mengganti dengan data Excel, kamu bisa upload secara opsional."
)

# ---------------------------------------
# DUMMY DATA GENERATOR
# ---------------------------------------
def generate_dummy_data(seed: int = 42):
    np.random.seed(seed)
    products = ["Produk A", "Produk B", "Produk C", "Produk D", "Produk E"]

    months = pd.date_range(start="2025-01-01", periods=12, freq="MS").strftime('%b')
    rows = []

    base_sales = [435_000_000, 310_000_000, 250_000_000, 150_000_000, 100_000_000]

    margin_dict = {
        'Produk A': 0.29,
        'Produk B': 0.29,
        'Produk C': 0.42,
        'Produk D': 0.27,
        'Produk E': 0.25
    }

    for p, base in zip(products, base_sales):
        monthly = (base / 12) * (1 + np.random.normal(0, 0.08, 12))
        monthly = np.clip(monthly, a_min=1000, a_max=None)

        for m, val in zip(months, monthly):
            revenue = round(val)
            cogs = round(revenue * (1 - margin_dict[p]))
            rows.append({
                "Produk": p,
                "Bulan": m,
                "Pendapatan": revenue,
                "COGS": cogs,
                "Laba Kotor": revenue - cogs
            })

    return pd.DataFrame(rows)

# ---------------------------------------
# OPTIONAL FILE UPLOAD
# ---------------------------------------
uploaded = st.file_uploader(
    "(Opsional) Upload file Excel (kolom wajib: Produk, Bulan, Pendapatan, COGS)",
    type=["xlsx"]
)

if uploaded:
    df = pd.read_excel(uploaded)
    required = {"Produk", "Bulan", "Pendapatan", "COGS"}

    if not required.issubset(df.columns):
        st.error("❌ File Excel harus memiliki kolom: Produk, Bulan, Pendapatan, COGS")
        st.stop()

    df["Laba Kotor"] = df["Pendapatan"] - df["COGS"]
    st.success("✅ File berhasil diproses!")
else:
    df = generate_dummy_data()

# ---------------------------------------
# SIDEBAR FILTERS
# ---------------------------------------
st.sidebar.header("Filter Dashboard")

products = df["Produk"].unique().tolist()
months = df["Bulan"].unique().tolist()

selected_products = st.sidebar.multiselect(
    "Pilih Produk", options=products, default=products
)

selected_months = st.sidebar.multiselect(
    "Pilih Bulan", options=months, default=months
)

show_table = st.sidebar.checkbox("Tampilkan Tabel Detail", value=False)

# Apply filters
filtered = df[
    (df["Produk"].isin(selected_products)) &
    (df["Bulan"].isin(selected_months))
]

# ---------------------------------------
# KPI METRICS
# ---------------------------------------
total_rev = filtered["Pendapatan"].sum()
total_cogs = filtered["COGS"].sum()
total_profit = filtered["Laba Kotor"].sum()

margin = (total_profit / total_rev) if total_rev else 0

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Pendapatan", f"Rp {total_rev:,.0f}")
col2.metric("Total COGS", f"Rp {total_cogs:,.0f}")
col3.metric("Laba Kotor", f"Rp {total_profit:,.0f}")
col4.metric("Margin Laba Kotor", f"{margin*100:.1f}%")

st.markdown("---")

# ---------------------------------------
# CHARTS
# ---------------------------------------
left, right = st.columns([2, 1])

with left:
    st.subheader("📦 Penjualan & Laba per Produk")

    agg = filtered.groupby("Produk", as_index=False).sum()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=agg["Produk"],
        y=agg["Pendapatan"],
        name="Pendapatan",
        text=agg["Pendapatan"],
        textposition="outside"
    ))
    fig.add_trace(go.Bar(
        x=agg["Produk"],
        y=agg["Laba Kotor"],
        name="Laba Kotor",
        text=agg["Laba Kotor"],
        textposition="outside"
    ))

    fig.update_layout(barmode="group", yaxis_title="Rp")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("📈 Tren Penjualan Bulanan")

    monthly = filtered.groupby("Bulan", as_index=False).sum()

    order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    monthly["Sort"] = monthly["Bulan"].apply(lambda x: order.index(x))
    monthly = monthly.sort_values("Sort")

    fig2 = px.line(
        monthly,
        x="Bulan",
        y="Pendapatan",
        markers=True,
        title="Tren Penjualan per Bulan"
    )
    st.plotly_chart(fig2, use_container_width=True)

with right:
    st.subheader("💹 Margin & Profitability")

    agg["Margin"] = agg["Laba Kotor"] / agg["Pendapatan"]
    st.dataframe(
        agg.style.format({
            "Pendapatan": "Rp {:,.0f}",
            "Laba Kotor": "Rp {:,.0f}",
            "Margin": "{:.1%}"
        })
    )

    st.markdown("### 🔍 Insight Otomatis")
    if not agg.empty:
        best = agg.sort_values("Margin", ascending=False).iloc[0]
        st.write(f"• Produk dengan margin terbaik: **{best['Produk']} ({best['Margin']:.1%})**")

# ---------------------------------------
# TABLE TOGGLE
# ---------------------------------------
st.markdown("---")
if show_table:
    st.subheader("📋 Data Lengkap")
    st.dataframe(filtered)

# ---------------------------------------
# DOWNLOAD BUTTON
# ---------------------------------------

def to_excel(df):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    return buffer.getvalue()

st.download_button(
    "📥 Download Data (Excel)",
    data=to_excel(filtered),
    file_name="data_penjualan_laba.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.caption("Aplikasi siap dikembangkan lebih lanjut (forecasting, segmentasi produk, dan lainnya).")
