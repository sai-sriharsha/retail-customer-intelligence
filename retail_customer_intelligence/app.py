from pathlib import Path
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
DB = DATA / "retail_analytics.db"

st.set_page_config(page_title="Retail Customer Intelligence", page_icon="🛍️", layout="wide")
st.title("🛍️ Retail Sales & Customer Intelligence")
st.caption("An end-to-end analytics project using Python, SQL, customer segmentation and interactive BI.")

if not DB.exists():
    st.warning("Processed data is missing. Run the setup commands in README.md first.")
    st.stop()

@st.cache_data
def load_data():
    with sqlite3.connect(DB) as conn:
        tx = pd.read_sql_query("SELECT * FROM transactions", conn, parse_dates=["InvoiceDate"])
        monthly = pd.read_sql_query("SELECT * FROM monthly_sales", conn)
        products = pd.read_sql_query("SELECT * FROM product_performance", conn)
        countries = pd.read_sql_query("SELECT * FROM country_performance", conn)
    seg_path = DATA / "customer_segments.csv"
    segments = pd.read_csv(seg_path) if seg_path.exists() else pd.read_csv(DATA / "customer_rfm.csv")
    return tx, monthly, products, countries, segments

tx, monthly, products, countries, segments = load_data()
tx["Revenue"] = pd.to_numeric(tx["Revenue"], errors="coerce").fillna(0)
tx["InvoiceDate"] = pd.to_datetime(tx["InvoiceDate"], errors="coerce")
tx["InvoiceMonth"] = tx["InvoiceDate"].dt.to_period("M").astype(str)

st.sidebar.header("Dashboard filters")
country_options = sorted(tx["Country"].dropna().unique().tolist())
selected_countries = st.sidebar.multiselect("Country", country_options, default=country_options[:min(8, len(country_options))])
date_min, date_max = tx["InvoiceDate"].min().date(), tx["InvoiceDate"].max().date()
date_range = st.sidebar.date_input("Invoice date range", value=(date_min, date_max), min_value=date_min, max_value=date_max)
filtered = tx[tx["Country"].isin(selected_countries)]
if isinstance(date_range, tuple) and len(date_range) == 2:
    filtered = filtered[filtered["InvoiceDate"].dt.date.between(date_range[0], date_range[1])]

revenue = filtered["Revenue"].sum()
orders = filtered["InvoiceNo"].nunique()
customers = filtered["CustomerID"].nunique()
aov = revenue / orders if orders else 0
c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", f"£{revenue:,.0f}")
c2.metric("Orders", f"{orders:,}")
c3.metric("Customers", f"{customers:,}")
c4.metric("Average order value", f"£{aov:,.2f}")

tab1, tab2, tab3 = st.tabs(["Sales overview", "Products & geography", "Customer intelligence"])
with tab1:
    st.subheader("Revenue trend")
    trend = (filtered.assign(Month=filtered["InvoiceDate"].dt.to_period("M").astype(str))
             .groupby("Month", as_index=False).agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique")))
    if not trend.empty:
        st.plotly_chart(px.line(trend, x="Month", y="Revenue", markers=True, title="Monthly revenue"), use_container_width=True)
        st.plotly_chart(px.bar(trend, x="Month", y="Orders", title="Monthly orders"), use_container_width=True)
    else:
        st.info("No transactions match the selected filters.")

with tab2:
    left, right = st.columns(2)
    prod = (filtered.groupby("Description", as_index=False)["Revenue"].sum()
            .sort_values("Revenue", ascending=False).head(10))
    left.plotly_chart(px.bar(prod.sort_values("Revenue"), x="Revenue", y="Description",
                             orientation="h", title="Top 10 products by revenue"), use_container_width=True)
    geo = filtered.groupby("Country", as_index=False)["Revenue"].sum().sort_values("Revenue", ascending=False).head(12)
    right.plotly_chart(px.bar(geo, x="Country", y="Revenue", title="Top countries by revenue"), use_container_width=True)
    st.dataframe(prod, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Customer segments (RFM + K-Means)")
    if "Segment" in segments.columns:
        seg_summary = segments.groupby("Segment", as_index=False).agg(
            Customers=("CustomerID", "count"),
            AvgSpend=("Monetary", "mean"),
            AvgFrequency=("Frequency", "mean"),
            AvgRecency=("Recency", "mean")
        )
        left, right = st.columns(2)
        left.plotly_chart(px.pie(seg_summary, names="Segment", values="Customers", hole=0.45,
                                 title="Customer mix"), use_container_width=True)
        right.plotly_chart(px.bar(seg_summary, x="Segment", y="AvgSpend",
                                  title="Average customer spend by segment"), use_container_width=True)
        st.dataframe(seg_summary.round(2), use_container_width=True, hide_index=True)
    else:
        st.info("Run `python src/segment_customers.py` to generate customer segments.")
    st.caption("Segments are descriptive groups, not guaranteed predictions of future customer behaviour.")

st.divider()
st.subheader("Filtered transaction sample")
st.dataframe(filtered.head(500), use_container_width=True, hide_index=True)
st.download_button("Download filtered transactions as CSV",
                   filtered.to_csv(index=False).encode("utf-8"),
                   file_name="filtered_retail_transactions.csv", mime="text/csv")
st.caption("Dataset: UCI Online Retail. Currency in source data is GBP (£).")
