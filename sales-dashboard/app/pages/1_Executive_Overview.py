"""
1_Executive_Overview.py
Executive Overview Dashboard Page.
Displays KPI metric cards with delta indicators and sparklines, monthly revenue trends,
category contribution breakdowns, and leading revenue-driving products.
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
import kpis

st.set_page_config(page_title="Executive Overview - Nexus Retail", page_icon="📊", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>EXECUTIVE REPORTING</span>", unsafe_allow_html=True)
st.title("Executive Performance Overview")
st.markdown("High-level summary of financial health, transaction velocity, customer acquisition, and product drivers.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# -----------------------------------------------------------------------------
# 1. KPI Metric Cards with Period Comparison
# -----------------------------------------------------------------------------
# Split dataset to compute comparison deltas (first half vs second half of filtered timeframe)
df_sorted = filtered_df.sort_values("order_date")
midpoint = len(df_sorted) // 2
prior_df = df_sorted.iloc[:midpoint]
current_df = df_sorted.iloc[midpoint:]

kpi_data = kpis.compute_executive_kpis(filtered_df, comparison_df=prior_df)
deltas = kpi_data.get("deltas", {})

c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    ui_components.render_kpi_card(
        "Total Revenue",
        f"${kpi_data['total_revenue']:,.0f}",
        delta=deltas.get("revenue_change_pct"),
        subtext="vs prior period"
    )
with c2:
    ui_components.render_kpi_card(
        "Total Profit",
        f"${kpi_data['total_profit']:,.0f}",
        delta=deltas.get("profit_change_pct"),
        subtext="vs prior period"
    )
with c3:
    ui_components.render_kpi_card(
        "Profit Margin",
        f"{kpi_data['profit_margin_pct']:.1f}%",
        delta=deltas.get("margin_change_pts"),
        delta_suffix=" pts",
        subtext="margin shift"
    )
with c4:
    ui_components.render_kpi_card(
        "Total Orders",
        f"{kpi_data['total_orders']:,}",
        delta=deltas.get("orders_change_pct"),
        subtext="volume change"
    )
with c5:
    ui_components.render_kpi_card(
        "Average Order Value",
        f"${kpi_data['average_order_value']:.2f}",
        delta=deltas.get("aov_change_pct"),
        subtext="basket size"
    )
with c6:
    ui_components.render_kpi_card(
        "Unique Customers",
        f"{kpi_data['total_customers']:,}",
        delta=deltas.get("customers_change_pct"),
        subtext="customer pool"
    )

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 2. Main Visualizations (Row 1: Trendline & Category Mix)
# -----------------------------------------------------------------------------
col_trend, col_cat = st.columns([7, 5])

with col_trend:
    st.markdown("#### 📈 Monthly Revenue & Profit Trajectory")
    monthly_data = kpis.compute_monthly_mom_yoy(filtered_df)
    
    if not monthly_data.empty:
        fig_trend = go.Figure()
        # Revenue Bar
        fig_trend.add_trace(go.Bar(
            x=monthly_data["year_month"],
            y=monthly_data["revenue"],
            name="Net Revenue ($)",
            marker_color="#2563EB",
            opacity=0.85,
            hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>"
        ))
        # Profit Line
        fig_trend.add_trace(go.Scatter(
            x=monthly_data["year_month"],
            y=monthly_data["profit"],
            name="Net Profit ($)",
            mode="lines+markers",
            line=dict(color="#14B8A6", width=3),
            marker=dict(size=6, color="#0F766E"),
            hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>"
        ))
        layout = ui_components.get_plotly_layout(height=380, title="")
        layout["yaxis"]["tickprefix"] = "$"
        fig_trend.update_layout(layout)
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("Insufficient monthly intervals to render time-series trend.")

with col_cat:
    st.markdown("#### 🥧 Category Revenue Contribution")
    cat_summary = filtered_df.groupby("category").agg(
        revenue=("net_sales", "sum"),
        profit=("profit", "sum")
    ).reset_index()
    cat_summary["margin_pct"] = (cat_summary["profit"] / cat_summary["revenue"] * 100.0).round(1)
    
    # Donut chart (strictly <= 4 slices: Technology, Furniture, Office Supplies)
    fig_donut = px.pie(
        cat_summary,
        names="category",
        values="revenue",
        hole=0.55,
        color="category",
        color_discrete_map={
            "Technology": "#2563EB",
            "Furniture": "#14B8A6",
            "Office Supplies": "#8B5CF6"
        }
    )
    fig_donut.update_traces(
        textposition="outside",
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.2f}<br>Share: %{percent}<extra></extra>"
    )
    fig_donut.update_layout(ui_components.get_plotly_layout(height=380, show_legend=False))
    st.plotly_chart(fig_donut, use_container_width=True)

# -----------------------------------------------------------------------------
# 3. Leading Products & Sub-Category Table (Row 2)
# -----------------------------------------------------------------------------
col_top_prods, col_subcat_summary = st.columns([6, 6])

with col_top_prods:
    st.markdown("#### 🏆 Top 10 Revenue Generating Products")
    prod_col = "product" if "product" in filtered_df.columns else "product_name"
    top_prods = filtered_df.groupby([prod_col, "category"]).agg(
        revenue=("net_sales", "sum"),
        quantity_sold=("quantity", "sum"),
        profit=("profit", "sum")
    ).reset_index().sort_values("revenue", ascending=False).head(10)
    if prod_col != "product":
        top_prods["product"] = top_prods[prod_col]
    
    top_prods["margin_pct"] = (top_prods["profit"] / top_prods["revenue"] * 100.0).round(1)
    
    fig_top_bar = px.bar(
        top_prods,
        x="revenue",
        y="product",
        orientation="h",
        color="category",
        color_discrete_map={
            "Technology": "#2563EB",
            "Furniture": "#14B8A6",
            "Office Supplies": "#8B5CF6"
        },
        category_orders={"product": top_prods["product"].tolist()[::-1]}
    )
    fig_top_bar.update_layout(ui_components.get_plotly_layout(height=380))
    fig_top_bar.update_xaxes(title="Revenue ($)", tickprefix="$")
    fig_top_bar.update_yaxes(title="")
    st.plotly_chart(fig_top_bar, use_container_width=True)

with col_subcat_summary:
    st.markdown("#### 📑 Sub-Category Performance Matrix")
    subcat_tbl = filtered_df.groupby(["category", "sub_category"]).agg(
        total_orders=("order_id", "nunique"),
        total_revenue=("net_sales", "sum"),
        total_profit=("profit", "sum"),
        avg_discount=("discount", lambda d: f"{d.mean()*100:.1f}%")
    ).reset_index().sort_values("total_revenue", ascending=False)
    
    subcat_tbl["profit_margin"] = (subcat_tbl["total_profit"] / subcat_tbl["total_revenue"] * 100.0).round(1).astype(str) + "%"
    subcat_tbl["total_revenue"] = subcat_tbl["total_revenue"].apply(lambda v: f"${v:,.2f}")
    subcat_tbl["total_profit"] = subcat_tbl["total_profit"].apply(lambda v: f"${v:,.2f}")
    
    st.dataframe(
        subcat_tbl.rename(columns={
            "category": "Category",
            "sub_category": "Sub-Category",
            "total_orders": "Orders",
            "total_revenue": "Revenue",
            "total_profit": "Profit",
            "avg_discount": "Avg Disc",
            "profit_margin": "Margin"
        }),
        use_container_width=True,
        height=380
    )

# Export Section
st.markdown("---")
ui_components.render_download_section(filtered_df, filename_prefix="executive_overview_export")
