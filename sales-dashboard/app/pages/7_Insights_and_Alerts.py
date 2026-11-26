"""
7_Insights_and_Alerts.py
Automated Insights, Anomaly Detection & Strategic Recommendations Dashboard Page.
Synthesizes descriptive and diagnostic findings into automated executive alerts,
visualizes weekly sales anomalies via Z-Score & IQR, and presents strategic recommendations.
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
import insights
import forecasting

st.set_page_config(page_title="Insights & Alerts - Nexus Retail", page_icon="💡", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>PRESCRIPTIVE INTELLIGENCE</span>", unsafe_allow_html=True)
st.title("Automated Insights, Anomaly Detection & Strategic Actions")
st.markdown("Machine-generated executive risk narratives, statistical demand anomaly tracking, and prioritized business recommendations.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# -----------------------------------------------------------------------------
# 1. Automated Executive Insights Cards
# -----------------------------------------------------------------------------
st.markdown("### 🔔 Automated Narrative Insights")
exec_insights = insights.generate_executive_insights(filtered_df)

if exec_insights:
    for item in exec_insights:
        card_class = f"insight-card insight-card-{item['type']}"
        st.markdown(f"""
        <div class="{card_class}">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:0.75rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:var(--text-muted);">{item['category']}</span>
                <span class="section-badge" style="margin-bottom:0;">ACTIONABLE ALERT</span>
            </div>
            <div style="font-size:1.1rem; font-weight:700; margin: 4px 0 6px 0; color:var(--text-primary);">{item['title']}</div>
            <div style="font-size:0.9rem; color:var(--text-primary); margin-bottom:6px;">{item['summary']}</div>
            <div style="font-size:0.85rem; color:var(--text-muted); margin-bottom:8px;">{item['detail']}</div>
            <div style="font-size:0.85rem; font-weight:600; color:#2563EB; background:rgba(37,99,235,0.06); padding:6px 12px; border-radius:6px; display:inline-block;">
                🎯 Strategic Next Step: {item['action']}
            </div>
        </div>
        """, unsafe_allow_html=True)
else:
    st.info("No critical business alerts triggered under current filters.")

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 2. Statistical Anomaly Detection (Z-Score & IQR)
# -----------------------------------------------------------------------------
st.markdown("### ⚡ Demand Velocity Anomaly Detection (Z-Score & IQR)")
st.caption("Identifies anomalous weekly revenue spikes (promotional surges) or precipitous dips (|Z-Score| >= 2.0).")

anomalies_df = forecasting.detect_sales_anomalies(filtered_df, freq="W", z_threshold=2.0)

if not anomalies_df.empty and "is_anomaly" in anomalies_df.columns:
    anomaly_count = int(anomalies_df["is_anomaly"].sum())
    
    col_anom_metric1, col_anom_metric2, col_anom_metric3 = st.columns(3)
    with col_anom_metric1:
        ui_components.render_kpi_card("Total Monitored Weeks", f"{len(anomalies_df):,}")
    with col_anom_metric2:
        ui_components.render_kpi_card("Anomalies Detected", f"{anomaly_count}", delta=anomaly_count, delta_is_higher_better=False, subtext="outside 2.0 standard deviations")
    with col_anom_metric3:
        normal_rate = (1 - anomaly_count / len(anomalies_df)) * 100.0 if len(anomalies_df) > 0 else 100.0
        ui_components.render_kpi_card("Stability Index", f"{normal_rate:.1f}%", subtext="within expected bounds")

    # Time-series chart with anomaly scatter overlay
    fig_anom = go.Figure()
    
    # Baseline expected rolling mean
    fig_anom.add_trace(go.Scatter(
        x=anomalies_df["date_str"],
        y=anomalies_df["expected_sales"],
        name="Expected Baseline (8W Rolling)",
        mode="lines",
        line=dict(color="#94A3B8", width=2, dash="dot"),
        hovertemplate="<b>%{x}</b><br>Expected: $%{y:,.2f}<extra></extra>"
    ))
    
    # Actual sales line
    fig_anom.add_trace(go.Scatter(
        x=anomalies_df["date_str"],
        y=anomalies_df["sales"],
        name="Weekly Actual Sales",
        mode="lines",
        line=dict(color="#2563EB", width=2.5),
        hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}<extra></extra>"
    ))
    
    # Anomaly points
    flagged = anomalies_df[anomalies_df["is_anomaly"]]
    if not flagged.empty:
        fig_anom.add_trace(go.Scatter(
            x=flagged["date_str"],
            y=flagged["sales"],
            mode="markers",
            name="Detected Anomaly",
            marker=dict(
                color="#EF4444",
                size=10,
                symbol="circle",
                line=dict(color="#FFFFFF", width=2)
            ),
            hovertemplate="<b>ANOMALY DETECTED</b><br>Date: %{x}<br>Sales: $%{y:,.2f}<br>Type: %{text}<extra></extra>",
            text=flagged["anomaly_type"]
        ))
        
    layout = ui_components.get_plotly_layout(height=420)
    layout["yaxis"]["tickprefix"] = "$"
    layout["yaxis"]["title"] = "Weekly Sales ($)"
    fig_anom.update_layout(layout)
    st.plotly_chart(fig_anom, use_container_width=True)
else:
    st.info("Insufficient weekly sequence data to run anomaly detection.")

# -----------------------------------------------------------------------------
# 3. Prioritized Strategic Business Recommendations
# -----------------------------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("### 📋 Executive Strategic Action Plan")
st.markdown("Synthesized multi-horizon recommendations based on empirical discount elasticity, RFM churn signals, and market basket affinities:")

recs = insights.get_strategic_recommendations()

for rec in recs:
    priority_color = "#EF4444" if "P1" in rec["priority"] else ("#F59E0B" if "P2" in rec["priority"] else "#2563EB")
    st.markdown(f"""
    <div class="metric-card" style="border-left: 5px solid {priority_color}; margin-bottom: 12px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
            <span style="font-size:0.75rem; font-weight:700; color:{priority_color}; text-transform:uppercase;">{rec['priority']}</span>
            <span style="font-size:0.8rem; font-weight:600; color:#10B981; background:rgba(16,185,129,0.1); padding:2px 8px; border-radius:4px;">{rec['expected_impact']}</span>
        </div>
        <div style="font-size:1.1rem; font-weight:700; color:var(--text-primary); margin-bottom:6px;">{rec['title']}</div>
        <div style="font-size:0.875rem; color:var(--text-muted); margin-bottom:6px;"><b>Observed Inefficiency:</b> {rec['issue']}</div>
        <div style="font-size:0.875rem; color:var(--text-primary);"><b>Recommended Strategic Action:</b> {rec['recommendation']}</div>
    </div>
    """, unsafe_allow_html=True)

# Export
st.markdown("---")
ui_components.render_download_section(filtered_df, filename_prefix="insights_and_anomalies_data")
