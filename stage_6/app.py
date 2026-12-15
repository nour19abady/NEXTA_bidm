import sqlite3
from pathlib import Path
from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Olist | Delivery & Customer Experience",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path(__file__).parent / "olist_dw.sqlite"

st.markdown("""
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e8edf3;
        padding: 14px 16px;
        border-radius: 12px;
    }
    div[data-testid="stMetricValue"] {font-size: 1.55rem;}
    .small-note {color: #64748b; font-size: 0.88rem;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data(db_file: str):
    if not Path(db_file).exists():
        raise FileNotFoundError(
            "Database file not found. Put olist_dw.sqlite in the same folder as app.py."
        )

    con = sqlite3.connect(db_file)
    query = """
    SELECT
        f.order_id,
        f.order_item_id,
        f.price,
        f.freight_value,
        f.delivery_days,
        f.delay_days,
        f.is_late,
        f.review_score,
        f.is_bad_review,
        d.date AS purchase_date,
        d.year AS purchase_year,
        d.month AS purchase_month,
        d.month_name AS purchase_month_name,
        d.year_month AS purchase_year_month,
        os.status AS order_status,
        cg.state AS customer_state,
        cg.city AS customer_city,
        p.category_en AS product_category,
        s.seller_id,
        sg.state AS seller_state,
        sg.city AS seller_city
    FROM Fact_OrderItems f
    LEFT JOIN Dim_Date d
        ON f.purchase_date_key = d.date_key
    LEFT JOIN Dim_OrderStatus os
        ON f.status_key = os.status_key
    LEFT JOIN Dim_Customer c
        ON f.customer_key = c.customer_key
    LEFT JOIN Dim_Geography cg
        ON c.geo_key = cg.geo_key
    LEFT JOIN Dim_Product p
        ON f.product_key = p.product_key
    LEFT JOIN Dim_Seller s
        ON f.seller_key = s.seller_key
    LEFT JOIN Dim_Geography sg
        ON s.geo_key = sg.geo_key
    """
    df = pd.read_sql_query(query, con)
    con.close()

    df["purchase_date"] = pd.to_datetime(df["purchase_date"], errors="coerce")
    for col in ["price", "freight_value", "delivery_days", "delay_days",
                "is_late", "review_score", "is_bad_review"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["order_status"] = df["order_status"].fillna("Unknown")
    df["customer_state"] = df["customer_state"].fillna("Unknown")
    df["product_category"] = df["product_category"].fillna("Unknown")
    df["seller_id"] = df["seller_id"].fillna("Unknown")
    df["purchase_year_month"] = df["purchase_year_month"].fillna("Unknown")
    return df

def money(value):
    return f"R$ {value:,.0f}"

def pct(value):
    return f"{value:.1f}%" if pd.notna(value) else "—"

def safe_mean(series):
    return series.mean() if series.notna().any() else float("nan")

st.title("📦 E-Commerce Delivery Performance & Customer Satisfaction")
st.caption("Olist Brazilian E-Commerce | Stage 6 — Interactive Python Dashboard")

try:
    data = load_data(str(DB_PATH))
except Exception as exc:
    st.error(str(exc))
    st.stop()

# Sidebar filters
st.sidebar.header("Dashboard Filters")
min_date = data["purchase_date"].min().date()
max_date = data["purchase_date"].max().date()
date_range = st.sidebar.date_input(
    "Purchase date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

states = sorted(data["customer_state"].dropna().unique().tolist())
categories = sorted(data["product_category"].dropna().unique().tolist())
sellers = sorted(data["seller_id"].dropna().unique().tolist())

selected_states = st.sidebar.multiselect("Customer State", states, default=[])
selected_categories = st.sidebar.multiselect("Product Category", categories, default=[])
selected_sellers = st.sidebar.multiselect("Seller ID", sellers, default=[])

filtered = data[
    data["purchase_date"].dt.date.between(start_date, end_date)
].copy()
if selected_states:
    filtered = filtered[filtered["customer_state"].isin(selected_states)]
if selected_categories:
    filtered = filtered[filtered["product_category"].isin(selected_categories)]
if selected_sellers:
    filtered = filtered[filtered["seller_id"].isin(selected_sellers)]

if filtered.empty:
    st.warning("No records match the selected filters. Please change the filters.")
    st.stop()

# Item-level data is retained for revenue and item/category/seller analyses.
# Order-level data is deduplicated before delivery and review measures.
orders = (
    filtered.sort_values(["order_id", "order_item_id"])
    .groupby("order_id", as_index=False)
    .agg(
        order_status=("order_status", "first"),
        delivery_days=("delivery_days", "first"),
        delay_days=("delay_days", "first"),
        is_late=("is_late", "first"),
        review_score=("review_score", "first"),
        is_bad_review=("is_bad_review", "first"),
        purchase_date=("purchase_date", "first"),
        purchase_year_month=("purchase_year_month", "first"),
        customer_state=("customer_state", "first"),
    )
)

delivered_items = filtered[filtered["order_status"].str.lower() == "delivered"].copy()
delivered_orders = orders[orders["order_status"].str.lower() == "delivered"].copy()
delivered_with_delivery = delivered_orders[delivered_orders["delivery_days"].notna()].copy()
reviewed_orders = delivered_orders[delivered_orders["review_score"].notna()].copy()

total_revenue = delivered_items["price"].sum()
orders_count = filtered["order_id"].nunique()
delivered_count = delivered_orders["order_id"].nunique()
aov = total_revenue / delivered_count if delivered_count else 0
on_time_rate = (
    (delivered_with_delivery["is_late"] == 0).mean() * 100
    if len(delivered_with_delivery) else float("nan")
)
avg_delivery = safe_mean(delivered_with_delivery["delivery_days"])
avg_review = safe_mean(reviewed_orders["review_score"])
bad_review_rate = (
    (reviewed_orders["review_score"] <= 2).mean() * 100
    if len(reviewed_orders) else float("nan")
)

# KPI cards
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Revenue", money(total_revenue), help="Sum of item price for delivered orders.")
k2.metric("Orders", f"{orders_count:,}", help="Distinct orders in the filtered item-level fact table.")
k3.metric("AOV", f"R$ {aov:,.2f}", help="Delivered revenue divided by distinct delivered orders.")
k4.metric("On-time Delivery", pct(on_time_rate), help="Delivered orders with a delivery date that arrived on/before estimate.")

k5, k6, k7 = st.columns(3)
k5.metric("Avg. Delivery Time", f"{avg_delivery:.2f} days" if pd.notna(avg_delivery) else "—")
k6.metric("Avg. Review Score", f"{avg_review:.2f} / 5" if pd.notna(avg_review) else "—")
k7.metric("Bad Review Rate", pct(bad_review_rate), help="Share of delivered orders with a review score of 1 or 2.")

st.markdown('<p class="small-note">Delivery and review KPIs are calculated once per distinct order to avoid duplication from multiple order items. Revenue is calculated from delivered item prices.</p>', unsafe_allow_html=True)
st.divider()

# Charts
left, right = st.columns(2)

with left:
    st.subheader("Monthly Revenue")
    monthly_rev = (
        delivered_items.dropna(subset=["purchase_date"])
        .assign(month=lambda x: x["purchase_date"].dt.to_period("M").astype(str))
        .groupby("month", as_index=False)["price"].sum()
        .sort_values("month")
    )
    if not monthly_rev.empty:
        fig = px.line(monthly_rev, x="month", y="price", markers=True,
                      labels={"month": "Purchase Month", "price": "Revenue (BRL)"},
                      template="plotly_white")
        fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), height=330)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No delivered revenue for this selection.")

with right:
    st.subheader("Delivery Status")
    delivery_counts = pd.DataFrame({
        "Delivery": ["On time", "Late"],
        "Orders": [
            int((delivered_with_delivery["is_late"] == 0).sum()),
            int((delivered_with_delivery["is_late"] == 1).sum()),
        ],
    })
    if delivery_counts["Orders"].sum():
        fig = px.pie(delivery_counts, names="Delivery", values="Orders", hole=0.55,
                     template="plotly_white")
        fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), height=330)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No delivered orders with delivery dates for this selection.")

left, right = st.columns(2)

with left:
    st.subheader("Average Delivery Time by Customer State")
    state_delivery = (
        delivered_with_delivery.dropna(subset=["delivery_days"])
        .groupby("customer_state", as_index=False)["delivery_days"].mean()
        .sort_values("delivery_days", ascending=False)
    )
    if not state_delivery.empty:
        fig = px.bar(state_delivery, x="customer_state", y="delivery_days",
                     labels={"customer_state": "Customer State", "delivery_days": "Average Days"},
                     template="plotly_white")
        fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), height=350)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No delivery-time data for this selection.")

with right:
    st.subheader("Review Score Distribution")
    if not reviewed_orders.empty:
        review_dist = (
            reviewed_orders["review_score"].value_counts()
            .reindex([1, 2, 3, 4, 5], fill_value=0)
            .rename_axis("Review Score").reset_index(name="Orders")
        )
        fig = px.bar(review_dist, x="Review Score", y="Orders",
                     labels={"Review Score": "Review Score (1–5)"},
                     template="plotly_white")
        fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), height=350)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No review data for this selection.")

st.subheader("Late Delivery by Product Category")
category_late = (
    filtered[filtered["order_status"].str.lower() == "delivered"]
    .drop_duplicates("order_id")
    .groupby("product_category", as_index=False)
    .agg(
        orders=("order_id", "nunique"),
        late_orders=("is_late", lambda s: int((s == 1).sum())),
    )
)
category_late["late_rate"] = (
    category_late["late_orders"] / category_late["orders"].replace(0, pd.NA) * 100
)
category_late = category_late.sort_values("late_rate", ascending=False).head(15)
if not category_late.empty:
    fig = px.bar(category_late, x="product_category", y="late_rate",
                 hover_data=["orders", "late_orders"],
                 labels={"product_category": "Product Category", "late_rate": "Late Orders (%)"},
                 template="plotly_white")
    fig.update_layout(margin=dict(l=10, r=10, t=20, b=100), height=420,
                      xaxis_tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No category delivery data for this selection.")

with st.expander("View filtered data summary"):
    st.write(f"**Item rows:** {len(filtered):,}")
    st.write(f"**Distinct orders:** {orders_count:,}")
    st.write(f"**Delivered orders:** {delivered_count:,}")
    st.write(f"**Delivered orders with delivery dates:** {len(delivered_with_delivery):,}")
    st.write(f"**Orders with reviews:** {len(reviewed_orders):,}")
    st.dataframe(
        filtered[["order_id", "purchase_date", "order_status", "customer_state",
                  "product_category", "seller_id", "price", "delivery_days",
                  "is_late", "review_score"]].head(100),
        use_container_width=True,
        hide_index=True,
    )

st.caption("Source: Olist Brazilian E-Commerce Public Dataset | Stage 2 Data Warehouse. "
           "All monetary values are in Brazilian Real (BRL).")
