"""
9_Data_Quality.py
Data Governance, Quality Assurance & Schema Profile Dashboard Page.
Displays the end-to-end data cleaning audit log (before vs after), missing value treatment,
deduplication statistics, and Kimball Star Schema data warehouse architecture.
"""

import streamlit as st
import pandas as pd
import json
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

import ui_components
import db

st.set_page_config(page_title="Data Quality - Nexus Retail", page_icon="🛡️", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>DATA ENGINEERING & GOVERNANCE</span>", unsafe_allow_html=True)
st.title("Data Pipeline Audit Log & Dimensional Architecture")
st.markdown("Examine the end-to-end ETL audit trail, data health profiling, and Kimball star schema metadata.")

LOG_JSON_PATH = BASE_DIR / "data" / "processed" / "cleaning_log.json"
LOG_CSV_PATH = BASE_DIR / "data" / "processed" / "cleaning_log.csv"

# -----------------------------------------------------------------------------
# 1. Cleaning Audit Trail
# -----------------------------------------------------------------------------
st.markdown("### 📋 Automated Data Cleaning Pipeline Log")

if LOG_JSON_PATH.exists():
    with open(LOG_JSON_PATH, "r", encoding="utf-8") as f:
        audit_log = json.load(f)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui_components.render_kpi_card("Raw Ingested Records", f"{audit_log['initial_rows']:,}")
    with c2:
        ui_components.render_kpi_card("Duplicates Dropped", f"{audit_log['duplicates_removed']:,}", delta=-audit_log['duplicates_removed'], delta_is_higher_better=False, subtext="exact duplicate orders")
    with c3:
        ui_components.render_kpi_card("Cleaned Fact Records", f"{audit_log['final_rows']:,}")
    with c4:
        ui_components.render_kpi_card("Pipeline Retention Rate", f"{audit_log['retention_rate_pct']:.1f}%", subtext="high data fidelity")

    st.markdown("##### ⚙️ Cleaning Actions & Remediation Steps Executed:")
    for step in audit_log.get("cleaning_actions", []):
        st.markdown(f"- ✅ **Remediation**: {step}")

    if LOG_CSV_PATH.exists():
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("##### 📊 Metric-by-Metric Cleaning Audit Table:")
        log_df = pd.read_csv(LOG_CSV_PATH)
        st.dataframe(log_df, use_container_width=True)
else:
    st.info("No cleaning log file located at data/processed/cleaning_log.json. Please execute Phase 1 data cleaning.")

# -----------------------------------------------------------------------------
# 2. Dataset Profiling & Health Summary
# -----------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 🩺 Transaction Dataset Health Profile")

if not filtered_df.empty:
    col_prof1, col_prof2 = st.columns([6, 6])
    
    with col_prof1:
        st.markdown("##### 📌 Column Attributes & Missing Values Profile")
        profile_data = []
        for col in filtered_df.columns:
            profile_data.append({
                "Column Name": col,
                "Data Type": str(filtered_df[col].dtype),
                "Missing Values": int(filtered_df[col].isnull().sum()),
                "Missing %": f"{filtered_df[col].isnull().sum() / len(filtered_df) * 100:.1f}%",
                "Unique Values": int(filtered_df[col].nunique())
            })
        st.dataframe(pd.DataFrame(profile_data), use_container_width=True, height=350)

    with col_prof2:
        st.markdown("##### 📈 Numeric Descriptive Statistics")
        num_stats = filtered_df[["quantity", "unit_price", "discount", "net_sales", "profit", "profit_margin"]].describe().T
        st.dataframe(
            num_stats.rename(columns={
                "count": "Count", "mean": "Mean", "std": "Std Dev",
                "min": "Min", "25%": "Q1 (25%)", "50%": "Median",
                "75%": "Q3 (75%)", "max": "Max"
            }).style.format({
                "Count": "{:,.0f}", "Mean": "{:,.2f}", "Std Dev": "{:,.2f}",
                "Min": "{:,.2f}", "Q1 (25%)": "{:,.2f}", "Median": "{:,.2f}",
                "Q3 (75%)": "{:,.2f}", "Max": "{:,.2f}"
            }),
            use_container_width=True,
            height=350
        )

# -----------------------------------------------------------------------------
# 3. Kimball Star Schema Architecture
# -----------------------------------------------------------------------------
st.markdown("---")
st.markdown("### 🏛️ Kimball Star Schema Architecture (SQLite Warehouse)")
st.markdown("""
The warehouse employs dimensional modeling optimized for high-throughput OLAP reporting:
- **Central Fact Table**: `fact_sales` (granularity: individual order transaction line items).
- **Surrogate-Key Dimensions**:
  - `dim_date`: calendar dimension with day/month/quarter/weekend attributes.
  - `dim_customer`: customer demographics and behavioral segments.
  - `dim_product`: product catalog hierarchy and unit cost models.
  - `dim_location`: geographic territory hierarchy (City, State, Region).
""")

schema_tables = [
    {"Table Name": "fact_sales", "Type": "Fact Table", "Key Granularity": "sales_id (PK)", "Relationships": "FK to dim_date, dim_customer, dim_product, dim_location"},
    {"Table Name": "dim_date", "Type": "Dimension", "Key Granularity": "date_key (PK)", "Relationships": "Referenced by fact_sales.order_date_key"},
    {"Table Name": "dim_customer", "Type": "Dimension", "Key Granularity": "customer_key (PK)", "Relationships": "Referenced by fact_sales.customer_key"},
    {"Table Name": "dim_product", "Type": "Dimension", "Key Granularity": "product_key (PK)", "Relationships": "Referenced by fact_sales.product_key"},
    {"Table Name": "dim_location", "Type": "Dimension", "Key Granularity": "location_key (PK)", "Relationships": "Referenced by fact_sales.location_key"},
    {"Table Name": "v_sales_details", "Type": "Analytical View", "Key Granularity": "Unified Denormalized View", "Relationships": "Pre-joined view for sub-second dashboard queries"}
]
st.dataframe(pd.DataFrame(schema_tables), use_container_width=True)

# Export
st.markdown("---")
if LOG_CSV_PATH.exists():
    ui_components.render_download_section(pd.read_csv(LOG_CSV_PATH), filename_prefix="data_cleaning_audit_log")
