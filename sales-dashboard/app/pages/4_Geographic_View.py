"""
4_Geographic_View.py
Geographic Performance & Territorial Drill-Down Dashboard Page.
Visualizes sales, profit, and margin penetration across US States via Choropleth maps
and supports city-level operational drill-downs.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

import ui_components

st.set_page_config(page_title="Geographic Intelligence - Nexus Retail", page_icon="🗺️", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>TERRITORIAL INTELLIGENCE</span>", unsafe_allow_html=True)
st.title("Geographic Performance & Territorial Drill-Down")
st.markdown("Analyze territorial revenue penetration, state-level profitability margins, and city-level sales velocity.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# State Code Lookup dictionary for US Choropleth map
STATE_CODE_MAP = {
    "California": "CA", "Washington": "WA", "Oregon": "OR", "Arizona": "AZ", "Colorado": "CO",
    "New York": "NY", "Pennsylvania": "PA", "Massachusetts": "MA", "New Jersey": "NJ", "Maryland": "MD",
    "Illinois": "IL", "Texas": "TX", "Michigan": "MI", "Ohio": "OH", "Minnesota": "MN",
    "Florida": "FL", "North Carolina": "NC", "Georgia": "GA", "Tennessee": "TN", "Virginia": "VA"
}

# -----------------------------------------------------------------------------
# 1. State-Level Aggregation & Choropleth Map
# -----------------------------------------------------------------------------
state_summary = filtered_df.groupby(["region", "state"]).agg(
    revenue=("net_sales", "sum"),
    profit=("profit", "sum"),
    orders=("order_id", "nunique"),
    quantity=("quantity", "sum"),
    avg_discount=("discount", "mean")
).reset_index()

state_summary["margin_pct"] = (state_summary["profit"] / state_summary["revenue"] * 100.0).round(1)
state_summary["state_code"] = state_summary["state"].map(STATE_CODE_MAP).fillna(state_summary["state"])

col_map_metric, col_map = st.columns([3, 9])
with col_map_metric:
    st.markdown("#### 🗺️ Map Color Metric")
    map_metric = st.radio(
        "Display metric on US Choropleth:",
        options=["Revenue ($)", "Profit ($)", "Profit Margin (%)"],
        index=0
    )
    metric_col_map = {
        "Revenue ($)": "revenue",
        "Profit ($)": "profit",
        "Profit Margin (%)": "margin_pct"
    }
    color_col = metric_col_map[map_metric]
    color_scale = "Blues" if map_metric == "Revenue ($)" else ("Tealgrn" if map_metric == "Profit ($)" else "RdBu")

with col_map:
    fig_map = px.choropleth(
        state_summary,
        locations="state_code",
        locationmode="USA-states",
        scope="usa",
        color=color_col,
        color_continuous_scale=color_scale,
        hover_name="state",
        hover_data={"state_code": False, "revenue": ":$,.2f", "profit": ":$,.2f", "margin_pct": ":.1f%", "orders": ":,"}
    )
    map_layout = ui_components.get_plotly_layout(height=450, title=f"US State Performance: {map_metric}")
    map_layout["geo"] = dict(
        lakecolor="rgba(0,0,0,0)",
        bgcolor="rgba(0,0,0,0)",
        showlakes=True,
        scope="usa"
    )
    fig_map.update_layout(map_layout)
    st.plotly_chart(fig_map, use_container_width=True)

# -----------------------------------------------------------------------------
# 2. Regional Comparison & State Leaderboard
# -----------------------------------------------------------------------------
col_region_bar, col_state_table = st.columns([5, 7])

with col_region_bar:
    st.markdown("#### 🌐 Regional Revenue & Profit Spread")
    reg_summary = filtered_df.groupby("region").agg(
        revenue=("net_sales", "sum"),
        profit=("profit", "sum")
    ).reset_index().sort_values("revenue", ascending=False)
    reg_summary["margin_pct"] = (reg_summary["profit"] / reg_summary["revenue"] * 100.0).round(1)

    fig_reg = go.Figure()
    fig_reg.add_trace(go.Bar(
        x=reg_summary["region"],
        y=reg_summary["revenue"],
        name="Revenue ($)",
        marker_color="#2563EB",
        hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>"
    ))
    fig_reg.add_trace(go.Bar(
        x=reg_summary["region"],
        y=reg_summary["profit"],
        name="Profit ($)",
        marker_color="#14B8A6",
        hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>"
    ))
    fig_reg_layout = ui_components.get_plotly_layout(height=380)
    fig_reg_layout["barmode"] = "group"
    fig_reg_layout["yaxis"]["tickprefix"] = "$"
    fig_reg.update_layout(fig_reg_layout)
    st.plotly_chart(fig_reg, use_container_width=True)

with col_state_table:
    st.markdown("#### 📊 State Performance Ranking")
    ranked_states = state_summary.sort_values("revenue", ascending=False)
    st.dataframe(
        ranked_states[[
            "state", "region", "revenue", "profit", "margin_pct", "orders", "avg_discount"
        ]].rename(columns={
            "state": "State",
            "region": "Region",
            "revenue": "Revenue",
            "profit": "Profit",
            "margin_pct": "Margin",
            "orders": "Orders",
            "avg_discount": "Avg Discount"
        }).style.format({
            "Revenue": "${:,.2f}",
            "Profit": "${:,.2f}",
            "Margin": "{:.1f}%",
            "Orders": "{:,}",
            "Avg Discount": "{:.1%}"
        }),
        use_container_width=True,
        height=380
    )

# -----------------------------------------------------------------------------
# 3. City-Level Territorial Drill-Down
# -----------------------------------------------------------------------------
st.markdown("---")
st.markdown("#### 🏙️ Local Market Drill-Down by State")

available_states = sorted(filtered_df["state"].unique().tolist())
selected_state = st.selectbox("Select a State to view City-level performance:", options=available_states, index=0)

state_city_df = filtered_df[filtered_df["state"] == selected_state]
city_summary = state_city_df.groupby("city").agg(
    revenue=("net_sales", "sum"),
    profit=("profit", "sum"),
    orders=("order_id", "nunique"),
    customers=("customer_id", "nunique"),
    avg_order_val=("net_sales", lambda s: s.sum() / state_city_df.loc[s.index, "order_id"].nunique())
).reset_index().sort_values("revenue", ascending=False)

city_summary["margin_pct"] = (city_summary["profit"] / city_summary["revenue"] * 100.0).round(1)

col_city_chart, col_city_tbl = st.columns([7, 5])
with col_city_chart:
    fig_city = px.bar(
        city_summary,
        x="city",
        y="revenue",
        color="margin_pct",
        color_continuous_scale="Blues",
        text=city_summary["revenue"].apply(lambda v: f"${v:,.0f}"),
        title=f"Top Cities in {selected_state} by Net Revenue"
    )
    fig_city.update_traces(textposition="outside")
    fig_city_layout = ui_components.get_plotly_layout(height=350, show_legend=False)
    fig_city_layout["yaxis"]["tickprefix"] = "$"
    fig_city.update_layout(fig_city_layout)
    st.plotly_chart(fig_city, use_container_width=True)

with col_city_tbl:
    st.dataframe(
        city_summary.rename(columns={
            "city": "City",
            "revenue": "Revenue",
            "profit": "Profit",
            "margin_pct": "Margin",
            "orders": "Orders",
            "customers": "Customers",
            "avg_order_val": "AOV"
        }).style.format({
            "Revenue": "${:,.2f}",
            "Profit": "${:,.2f}",
            "Margin": "{:.1f}%",
            "Orders": "{:,}",
            "Customers": "{:,}",
            "AOV": "${:,.2f}"
        }),
        use_container_width=True,
        height=350
    )

# Export
st.markdown("---")
ui_components.render_download_section(state_summary, filename_prefix="geographic_performance_summary")
