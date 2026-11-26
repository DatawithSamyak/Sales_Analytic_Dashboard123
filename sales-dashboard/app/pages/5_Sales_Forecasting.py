"""
5_Sales_Forecasting.py
Predictive Demand & Revenue Forecasting Dashboard Page.
Employs Holt-Winters Exponential Smoothing to generate a 6-month forward revenue forecast
with 95% confidence intervals and validates model accuracy on holdout data via MAPE, RMSE, and MAE.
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
import forecasting

st.set_page_config(page_title="Sales Forecasting - Nexus Retail", page_icon="🔮", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>PREDICTIVE INTELLIGENCE</span>", unsafe_allow_html=True)
st.title("Demand & Sales Revenue Forecasting")
st.markdown("Project forward monthly revenue trajectory, evaluate 95% confidence risk bounds, and review holdout validation metrics.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# Interactive Controls
col_ctrl1, col_ctrl2 = st.columns([6, 6])
with col_ctrl1:
    forecast_horizon = st.slider("Forecast Horizon (Months Ahead)", min_value=3, max_value=12, value=6, step=1)
with col_ctrl2:
    holdout_months = st.slider("Holdout Validation Period (Historical Months)", min_value=3, max_value=12, value=6, step=1)

with st.spinner("Executing Exponential Smoothing time series model..."):
    forecast_results = forecasting.train_and_forecast_sales(
        filtered_df,
        forecast_horizon=forecast_horizon,
        holdout_periods=holdout_months
    )

if forecast_results.get("status") == "warning":
    st.warning(forecast_results.get("message"))
    st.stop()
elif forecast_results.get("status") == "error":
    st.error(forecast_results.get("message"))
    st.stop()

metrics = forecast_results["metrics"]
history = forecast_results["history"]
validation = forecast_results["validation"]
forecast = forecast_results["forecast"]

# -----------------------------------------------------------------------------
# 1. Model Accuracy KPI Badges
# -----------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
with c1:
    ui_components.render_kpi_card(
        "Holdout MAPE",
        f"{metrics['mape_pct']:.2f}%",
        subtext="Mean Abs % Error (Target < 15%)"
    )
with c2:
    ui_components.render_kpi_card(
        "Holdout RMSE",
        f"${metrics['rmse']:,.0f}",
        subtext="Root Mean Squared Error"
    )
with c3:
    ui_components.render_kpi_card(
        "Holdout MAE",
        f"${metrics['mae']:,.0f}",
        subtext="Mean Absolute Error"
    )
with c4:
    proj_6m_rev = forecast["forecast"].sum()
    ui_components.render_kpi_card(
        f"Projected {forecast_horizon}M Revenue",
        f"${proj_6m_rev:,.0f}",
        subtext="Cumulative expected sales"
    )

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 2. Main Forecast Chart with Confidence Band Ribbon
# -----------------------------------------------------------------------------
st.markdown("#### 📈 Historical Sales & Forward Forecast with 95% Confidence Band")

fig_forecast = go.Figure()

# Historical actual sales line
fig_forecast.add_trace(go.Scatter(
    x=history["date"],
    y=history["actual_sales"],
    name="Historical Actual Sales",
    mode="lines+markers",
    line=dict(color="#2563EB", width=2.5),
    marker=dict(size=5, color="#1D4ED8"),
    hovertemplate="<b>%{x}</b><br>Actual: $%{y:,.2f}<extra></extra>"
))

# Upper Confidence Bound
fig_forecast.add_trace(go.Scatter(
    x=forecast["date"],
    y=forecast["upper_ci_95"],
    mode="lines",
    line=dict(width=0),
    showlegend=False,
    hoverinfo="skip"
))

# Lower Confidence Bound with filled ribbon
fig_forecast.add_trace(go.Scatter(
    x=forecast["date"],
    y=forecast["lower_ci_95"],
    mode="lines",
    line=dict(width=0),
    fill="tonexty",
    fillcolor="rgba(20, 184, 166, 0.18)",
    name="95% Confidence Ribbon",
    hovertemplate="<b>%{x}</b><br>Lower CI: $%{y:,.2f}<extra></extra>"
))

# Forecast Point Estimate
fig_forecast.add_trace(go.Scatter(
    x=forecast["date"],
    y=forecast["forecast"],
    name=f"{forecast_horizon}-Month Predicted Forecast",
    mode="lines+markers",
    line=dict(color="#14B8A6", width=3, dash="dash"),
    marker=dict(size=7, symbol="diamond", color="#0F766E"),
    hovertemplate="<b>%{x}</b><br>Forecast: $%{y:,.2f}<br>Upper CI: $%{text:,.2f}<extra></extra>",
    text=forecast["upper_ci_95"]
))

layout = ui_components.get_plotly_layout(height=450)
layout["yaxis"]["tickprefix"] = "$"
layout["yaxis"]["title"] = "Monthly Revenue ($)"
layout["xaxis"]["title"] = "Timeline (Month)"
fig_forecast.update_layout(layout)
st.plotly_chart(fig_forecast, use_container_width=True)

# -----------------------------------------------------------------------------
# 3. Holdout Validation Comparison Table & Chart
# -----------------------------------------------------------------------------
col_val_chart, col_val_tbl = st.columns([7, 5])

with col_val_chart:
    st.markdown("#### 🧪 Out-of-Sample Holdout Set Fit")
    st.caption(f"Comparing actual recorded sales vs model predictions during the last {holdout_months} historical validation months.")
    
    fig_val = go.Figure()
    fig_val.add_trace(go.Bar(
        x=validation["date"],
        y=validation["actual"],
        name="Actual Sales",
        marker_color="#2563EB",
        opacity=0.85,
        hovertemplate="<b>%{x}</b><br>Actual: $%{y:,.2f}<extra></extra>"
    ))
    fig_val.add_trace(go.Bar(
        x=validation["date"],
        y=validation["predicted"],
        name="Model Prediction",
        marker_color="#F59E0B",
        opacity=0.85,
        hovertemplate="<b>%{x}</b><br>Predicted: $%{y:,.2f}<extra></extra>"
    ))
    fig_val_layout = ui_components.get_plotly_layout(height=360)
    fig_val_layout["barmode"] = "group"
    fig_val_layout["yaxis"]["tickprefix"] = "$"
    fig_val.update_layout(fig_val_layout)
    st.plotly_chart(fig_val, use_container_width=True)

with col_val_tbl:
    st.markdown("#### 📋 Detailed Forecast Schedule")
    forecast_display = forecast.copy()
    forecast_display["margin_risk_spread"] = (forecast_display["upper_ci_95"] - forecast_display["lower_ci_95"])
    
    st.dataframe(
        forecast_display.rename(columns={
            "date": "Forecast Month",
            "forecast": "Expected Sales",
            "lower_ci_95": "Lower Bound (95%)",
            "upper_ci_95": "Upper Bound (95%)",
            "margin_risk_spread": "Spread"
        }).style.format({
            "Expected Sales": "${:,.2f}",
            "Lower Bound (95%)": "${:,.2f}",
            "Upper Bound (95%)": "${:,.2f}",
            "Spread": "${:,.2f}"
        }),
        use_container_width=True,
        height=360
    )

# Export
st.markdown("---")
ui_components.render_download_section(forecast, filename_prefix="sales_forecast_6m")
