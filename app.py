from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Online Retail BI Dashboard", page_icon="📊", layout="wide")

DATA_PATH = Path(__file__).parent / "data" / "online_retail.csv.gz"
MAX_RETURN_RATE = 5.0  # percent; a target we chose


# ---------- 1. Load data (cached) ----------
@st.cache_data
def load_data() -> pd.DataFrame:
    return pd.read_csv(
        DATA_PATH,
        parse_dates=["InvoiceDate"],
        dtype={"InvoiceNo": str, "StockCode": str, "CustomerID": "Int64"},
    )


df = load_data()

# ---------- 2. Sidebar filters ----------
st.sidebar.header("Filters")
min_day = df["InvoiceDate"].min().date()
max_day = df["InvoiceDate"].max().date()
dates = st.sidebar.date_input(
    "Invoice date range",
    value=(pd.Timestamp("2011-09-01").date(), pd.Timestamp("2011-11-30").date()),
    min_value=min_day,
    max_value=max_day,
)
countries = st.sidebar.multiselect("Countries (empty = all)", sorted(df["Country"].unique()))
types = st.sidebar.multiselect(
    "Customer type", ["Registered", "Guest"], default=["Registered", "Guest"]
)
price_bands = {"Under £2": (0, 2), "£2 to £5": (2, 5), "£5 and over": (5, np.inf)}
bands = st.sidebar.multiselect("Unit price", list(price_bands), default=list(price_bands))

if len(dates) != 2:
    st.info("Select an end date to continue.")
    st.stop()
start = pd.Timestamp(dates[0])
end = pd.Timestamp(dates[1]) + pd.Timedelta(days=1)  # include the whole last day

mask = df["CustomerType"].isin(types)
if countries:
    mask &= df["Country"].isin(countries)
price_mask = pd.Series(False, index=df.index)
for band in bands:
    low, high = price_bands[band]
    price_mask |= (df["UnitPrice"] >= low) & (df["UnitPrice"] < high)
base = df[mask & price_mask]

length = end - start
filtered = base[(base["InvoiceDate"] >= start) & (base["InvoiceDate"] < end)]
previous = base[(base["InvoiceDate"] >= start - length) & (base["InvoiceDate"] < start)]

st.title("📊 Online Retail BI Dashboard")
st.caption(
    f"{start:%d %b %Y} to {end - pd.Timedelta(days=1):%d %b %Y} · "
    f"deltas compare with the {length.days} days just before"
)

# ---------- 3. Empty-state guard ----------
sales = filtered[filtered["Quantity"] > 0]
if sales.empty:
    st.warning("No sales match these filters. Widen the date range or add a selection.")
    st.stop()


# ---------- 4. KPI cards ----------
def kpis(data: pd.DataFrame) -> dict:
    sold = data[data["Quantity"] > 0]
    gross = sold["Revenue"].sum()
    returned = -data.loc[data["Quantity"] < 0, "Revenue"].sum()
    orders = sold["InvoiceNo"].nunique()
    return {
        "revenue": gross - returned,
        "orders": orders,
        "aov": gross / orders if orders else 0.0,
        "customers": sold["CustomerID"].nunique(),
        "return_rate": returned / gross * 100 if gross else 0.0,
    }


now, before = kpis(filtered), kpis(previous)
has_prior = start - length >= pd.Timestamp(min_day) and not previous.empty


def delta(key: str):
    if not has_prior or before[key] <= 0:
        return None
    return f"{(now[key] / before[key] - 1) * 100:+.1f}%"


# Show millions in short form so the card is not cut off
if now["revenue"] >= 1_000_000:
    revenue_text = f"£{now['revenue'] / 1_000_000:.2f}M"
else:
    revenue_text = f"£{now['revenue']:,.0f}"

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Net revenue", revenue_text, delta("revenue"))
k2.metric("Orders", f"{now['orders']:,}", delta("orders"))
k3.metric("Avg order value", f"£{now['aov']:,.0f}", delta("aov"))
k4.metric("Registered customers", f"{now['customers']:,}", delta("customers"))
k5.metric(
    "Return rate",
    f"{now['return_rate']:.1f}%",
    f"{now['return_rate'] - MAX_RETURN_RATE:+.1f} pts vs {MAX_RETURN_RATE:.0f}% limit",
    delta_color="inverse",
)

# ---------- 5. Automated insight ----------
country_sales = sales.groupby("Country")["Revenue"].sum()
if now["return_rate"] > MAX_RETURN_RATE:
    worst = filtered[filtered["Quantity"] < 0].groupby("Description")["Revenue"].sum()
    st.warning(
        f"⚠️ Returns are above the limit. Largest source: **{worst.idxmin()}** "
        f"(£{-worst.min():,.0f})."
    )
else:
    st.success("✅ Return rate is within the limit.")
st.info(
    f"🏆 {country_sales.idxmax()} is the top market: "
    f"{country_sales.max() / country_sales.sum():.0%} of gross sales in this selection."
)

# ---------- 6. Charts ----------
tab1, tab2, tab3, tab4 = st.tabs(["Trend", "Comparison", "Relationship", "Drill-down"])

with tab1:
    week = filtered["InvoiceDate"].dt.to_period("W").dt.start_time
    weekly = pd.DataFrame({
        "Revenue": filtered.groupby(week)["Revenue"].sum(),
        "Orders": sales.groupby(week.loc[sales.index])["InvoiceNo"].nunique(),
    }).fillna(0)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=weekly.index, y=weekly["Revenue"], name="Net revenue (£)"),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=weekly.index, y=weekly["Orders"], name="Orders", mode="lines+markers",
                   line=dict(color="#10B981", width=3)),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Net revenue (£)", secondary_y=False)
    fig.update_yaxes(title_text="Orders", showgrid=False, rangemode="tozero", secondary_y=True)
    fig.update_layout(title="Weekly net revenue and orders", hovermode="x unified",
                      legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, width="stretch")
    st.caption("Weeks start on Monday. The first and last week may be incomplete.")

with tab2:
    top = filtered.groupby("Description", as_index=False)["Revenue"].sum().nlargest(15, "Revenue")
    fig = px.bar(top.sort_values("Revenue"), x="Revenue", y="Description", orientation="h",
                 title="Top 15 products by net revenue", height=550)
    st.plotly_chart(fig, width="stretch")

with tab3:
    products = sales.groupby("Description", as_index=False).agg(
        Units=("Quantity", "sum"), Revenue=("Revenue", "sum")
    )
    products["Average price"] = products["Revenue"] / products["Units"]
    fig = px.scatter(
        products, x="Average price", y="Units", size="Revenue", hover_name="Description",
        log_x=True, log_y=True, opacity=0.6,
        trendline="ols" if len(products) > 2 else None,
        trendline_options=dict(log_x=True, log_y=True),
        trendline_color_override="#F59E0B",
        title="Average price vs units sold, per product (log scales)",
    )
    st.plotly_chart(fig, width="stretch")
    st.caption("The line shows an association, not proof that price alone drives volume.")

with tab4:
    tree = sales.groupby(["Country", "Description"], as_index=False)["Revenue"].sum()
    # Keep the 10 biggest products per country so the chart stays readable
    tree = tree.sort_values("Revenue", ascending=False).groupby("Country").head(10)
    fig = px.treemap(tree, path=["Country", "Description"], values="Revenue",
                     title="Top 10 products per country. Click to drill down", height=600)
    st.plotly_chart(fig, width="stretch")

# ---------- 7. Detail rows + CSV download ----------
with st.expander(f"Preview filtered rows (first 500 of {len(filtered):,})"):
    st.dataframe(filtered.head(500), width="stretch", hide_index=True)

st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=lambda: filtered.to_csv(index=False).encode("utf-8"),  # built only on click
    file_name="filtered_sales.csv",
    mime="text/csv",
)
