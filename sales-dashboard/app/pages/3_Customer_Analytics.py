"""
3_Customer_Analytics.py
Customer Analytics & Retention Intelligence Dashboard Page.
Includes RFM segmentation, Customer Lifetime Value (CLV) evaluation,
and monthly cohort retention heatmaps.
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
import rfm

st.set_page_config(page_title="Customer Analytics - Nexus Retail", page_icon="👥", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>BEHAVIORAL INTELLIGENCE</span>", unsafe_allow_html=True)
st.title("Customer Analytics & Retention Intelligence")
st.markdown("Profile customer segments via RFM scoring, evaluate lifetime value proxies, and analyze cohort retention.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# -----------------------------------------------------------------------------
# 1. RFM Computation
# -----------------------------------------------------------------------------
with st.spinner("Computing RFM Segmentation & Cohort Matrices..."):
    rfm_df = rfm.calculate_rfm(filtered_df)

if rfm_df.empty:
    st.warning("Insufficient transactional variance to calculate RFM segments.")
    st.stop()

# Segment Summary Metrics
total_cust = len(rfm_df)
champions = len(rfm_df[rfm_df["customer_segment"] == "Champions"])
loyal = len(rfm_df[rfm_df["customer_segment"] == "Loyal Customers"])
at_risk = len(rfm_df[rfm_df["customer_segment"].isin(["At Risk", "Can't Lose Them"])])
avg_clv = rfm_df["predicted_clv"].mean()

c1, c2, c3, c4 = st.columns(4)
with c1:
    ui_components.render_kpi_card("Total Analyzed Customers", f"{total_cust:,}", subtext="active in filter")
with c2:
    ui_components.render_kpi_card("Champions & VIPs", f"{champions:,}", delta=round(champions/total_cust*100, 1), delta_suffix="% share", subtext="top tier patrons")
with c3:
    ui_components.render_kpi_card("At-Risk High Value", f"{at_risk:,}", delta=-round(at_risk/total_cust*100, 1), delta_suffix="% share", delta_is_higher_better=False, subtext="churn vulnerability")
with c4:
    ui_components.render_kpi_card("Average Predicted CLV", f"${avg_clv:,.2f}", subtext="expected multi-year value")

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 2. RFM Segment Distribution & Scatter
# -----------------------------------------------------------------------------
col_seg_chart, col_rfm_scatter = st.columns([6, 6])

with col_seg_chart:
    st.markdown("#### 🏆 RFM Customer Segment Breakdown")
    seg_summary = rfm_df.groupby("customer_segment").agg(
        customers=("customer_id", "count"),
        total_spend=("monetary", "sum"),
        avg_aov=("avg_order_value", "mean"),
        total_profit=("total_profit", "sum")
    ).reset_index().sort_values("total_spend", ascending=False)
    
    fig_seg = px.bar(
        seg_summary,
        x="total_spend",
        y="customer_segment",
        orientation="h",
        color="customer_segment",
        color_discrete_sequence=["#2563EB", "#14B8A6", "#10B981", "#F59E0B", "#8B5CF6", "#EF4444", "#6B7280"],
        text=seg_summary["customers"].apply(lambda n: f"{n:,} users")
    )
    fig_seg.update_traces(textposition="outside")
    fig_seg_layout = ui_components.get_plotly_layout(height=400, show_legend=False)
    fig_seg_layout["xaxis"]["title"] = "Total Spend ($)"
    fig_seg_layout["xaxis"]["tickprefix"] = "$"
    fig_seg_layout["yaxis"]["title"] = ""
    fig_seg.update_layout(fig_seg_layout)
    st.plotly_chart(fig_seg, use_container_width=True)

with col_rfm_scatter:
    st.markdown("#### 🎯 Recency vs. Monetary Spend Profile")
    st.caption("Lower Recency (days since purchase) + Higher Monetary spend = High-Value Core Drivers.")
    
    fig_scatter = px.scatter(
        rfm_df.sample(min(800, len(rfm_df)), random_state=42),
        x="recency",
        y="monetary",
        color="customer_segment",
        color_discrete_sequence=["#2563EB", "#14B8A6", "#10B981", "#F59E0B", "#8B5CF6", "#EF4444", "#6B7280"],
        size="frequency",
        hover_name="customer_name",
        hover_data={"customer_id": True, "frequency": True, "avg_order_value": ":$,.2f", "predicted_clv": ":$,.2f"},
        opacity=0.8
    )
    fig_scatter_layout = ui_components.get_plotly_layout(height=400)
    fig_scatter_layout["xaxis"]["title"] = "Recency (Days Since Last Order)"
    fig_scatter_layout["yaxis"]["title"] = "Monetary Value ($)"
    fig_scatter_layout["yaxis"]["tickprefix"] = "$"
    fig_scatter.update_layout(fig_scatter_layout)
    st.plotly_chart(fig_scatter, use_container_width=True)

# -----------------------------------------------------------------------------
# 3. Monthly Cohort Retention Heatmap
# -----------------------------------------------------------------------------
st.markdown("#### 📅 Monthly Cohort Retention Heatmap (%)")
st.caption("Percentage of acquired customers in Cohort Month 0 who placed repeat orders across subsequent months.")

cohort_counts, cohort_retention = rfm.compute_cohort_retention_matrix(filtered_df)

if not cohort_retention.empty:
    # Restrict to first 12 tenure offsets for clean readability
    heatmap_matrix = cohort_retention.iloc[:, :12]
    
    fig_heatmap = px.imshow(
        heatmap_matrix,
        labels=dict(x="Months Since First Order (Tenure)", y="Acquisition Cohort", color="Retention %"),
        x=[f"+{c} Mo" for c in heatmap_matrix.columns],
        y=heatmap_matrix.index,
        color_continuous_scale="Blues",
        text_auto=".1f",
        aspect="auto"
    )
    fig_heatmap.update_layout(ui_components.get_plotly_layout(height=450))
    st.plotly_chart(fig_heatmap, use_container_width=True)
else:
    st.info("Insufficient longitudinal data to plot multi-month cohort retention.")

# -----------------------------------------------------------------------------
# 4. Top VIP Customers Table
# -----------------------------------------------------------------------------
st.markdown("#### 🌟 Top 15 High-Value Enterprise Customers")
top_vip = rfm_df.sort_values("monetary", ascending=False).head(15)[[
    "customer_id", "customer_name", "segment", "region", "frequency",
    "monetary", "total_profit", "profit_margin_pct", "recency",
    "customer_segment", "predicted_clv"
]]

st.dataframe(
    top_vip.rename(columns={
        "customer_id": "Cust ID",
        "customer_name": "Customer Name",
        "segment": "Segment",
        "region": "Region",
        "frequency": "Orders",
        "monetary": "Lifetime Spend",
        "total_profit": "Profit",
        "profit_margin_pct": "Margin %",
        "recency": "Days Inactive",
        "customer_segment": "RFM Persona",
        "predicted_clv": "Predicted CLV"
    }).style.format({
        "Lifetime Spend": "${:,.2f}",
        "Profit": "${:,.2f}",
        "Margin %": "{:.1f}%",
        "Predicted CLV": "${:,.2f}"
    }),
    use_container_width=True,
    height=400
)

# Export
st.markdown("---")
ui_components.render_download_section(rfm_df, filename_prefix="customer_rfm_segments")
