"""
Home.py
Nexus Retail Sales Intelligence Platform - Main Landing Application.
Provides an executive briefing, system architecture, quick jump navigation,
and high-level project telemetry.
"""

import streamlit as st
import pandas as pd
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

import ui_components
import kpis

st.set_page_config(
    page_title="Nexus Retail Intelligence Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Render unified sidebar filters
filtered_df, filter_meta = ui_components.render_sidebar_filters()

# Title and Welcome Hero
st.markdown("<span class='section-badge'>ENTERPRISE DATA ANALYTICS SUITE</span>", unsafe_allow_html=True)
st.title("Retail Sales Intelligence Platform")
st.markdown(
    """
    **Welcome to the Nexus Retail Intelligence Platform.** This enterprise-grade analytical system 
    transforms over 50,000 raw omni-channel retail transaction records across three full operating years (2023–2025) 
    into actionable strategic intelligence. Built on a Kimball Star Schema SQLite data warehouse with high-speed indexing, 
    the platform integrates advanced descriptive, predictive, and prescriptive analytics.
    """
)

st.markdown("---")

# Quick KPI Telemetry
if not filtered_df.empty:
    kpi_summary = kpis.compute_executive_kpis(filtered_df)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui_components.render_kpi_card("Total Revenue", f"${kpi_summary['total_revenue']:,.2f}")
    with c2:
        ui_components.render_kpi_card("Total Net Profit", f"${kpi_summary['total_profit']:,.2f}")
    with c3:
        ui_components.render_kpi_card("Overall Margin", f"{kpi_summary['profit_margin_pct']:.1f}%")
    with c4:
        ui_components.render_kpi_card("Total Customers", f"{kpi_summary['total_customers']:,}")
else:
    ui_components.render_empty_state_message()

st.markdown("### 🧭 Intelligence Modules Directory")
st.markdown("Navigate using the sidebar or explore the dedicated analytical modules below:")

row1_col1, row1_col2, row1_col3 = st.columns(3)
with row1_col1:
    st.markdown("""
    #### 📊 1. Executive Overview
    Top-line revenue & profit tracking, Period-over-Period (MoM/YoY) momentum, category contributions, and leading products.
    """)
with row1_col2:
    st.markdown("""
    #### 📦 2. Product Performance
    Category-to-product treemap, discount elasticity vs margin erosion scatter plots, and top/bottom product rankings.
    """)
with row1_col3:
    st.markdown("""
    #### 👥 3. Customer Analytics
    RFM behavioral segmentation, Customer Lifetime Value (CLV), and monthly cohort retention heatmaps.
    """)

st.markdown("---")

row2_col1, row2_col2, row2_col3 = st.columns(3)
with row2_col1:
    st.markdown("""
    #### 🗺️ 4. Geographic View
    Interactive US state revenue & profit choropleths, regional volume comparisons, and city-level drill-downs.
    """)
with row2_col2:
    st.markdown("""
    #### 🔮 5. Sales Forecasting
    6-Month Holt-Winters exponential smoothing demand forecast, 95% confidence bounds, and holdout validation (MAPE).
    """)
with row2_col3:
    st.markdown("""
    #### 🛒 6. Market Basket Analysis
    Apriori association rules (Support, Confidence, Lift), cross-sell affinities, and "Frequently Bought Together" bundles.
    """)

st.markdown("---")

row3_col1, row3_col2, row3_col3 = st.columns(3)
with row3_col1:
    st.markdown("""
    #### 💡 7. Insights & Alerts
    Automated rule-based executive insights, statistical sales anomaly detection (Z-score & IQR), and strategic recommendations.
    """)
with row3_col2:
    st.markdown("""
    #### 🎛️ 8. What-If Simulator
    Interactive scenario planner with dynamic sliders for discount, pricing, and volume sensitivity forecasting.
    """)
with row3_col3:
    st.markdown("""
    #### 🛡️ 9. Data Quality & Pipeline
    Data cleaning audit logs, null/duplicate/outlier remediation reports, and Kimball star schema architecture documentation.
    """)

st.markdown("---")
# Download Data Section
st.markdown("### 📥 Filtered Data Export")
ui_components.render_download_section(filtered_df, filename_prefix="retail_sales_executive_extract")
