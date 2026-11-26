"""
8_What_If_Simulator.py
Interactive Strategic Scenario Simulator Dashboard Page.
Enables leadership to simulate the financial impact of changes to promotional discount rates,
base retail pricing, and transaction sales volume with live waterfall comparisons.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

import ui_components

st.set_page_config(page_title="What-If Simulator - Nexus Retail", page_icon="🎛️", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>DECISION SUPPORT SIMULATOR</span>", unsafe_allow_html=True)
st.title("Strategic 'What-If' Scenario Simulator")
st.markdown("Stress-test commercial levers: adjust promotional discounting, base pricing, and sales volume elasticity to project bottom-line impact.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# -----------------------------------------------------------------------------
# 1. Interactive Commercial Levers (Sliders)
# -----------------------------------------------------------------------------
st.markdown("#### ⚙️ Commercial Policy Levers")
col_s1, col_s2, col_s3 = st.columns(3)

with col_s1:
    discount_shift = st.slider(
        "Promotional Discount Shift (% pts)",
        min_value=-10.0,
        max_value=10.0,
        value=-3.0,
        step=0.5,
        help="Negative value tightens discounting policy; positive increases promotional clearance."
    )
with col_s2:
    price_change_pct = st.slider(
        "Base Retail Price Adjustment (%)",
        min_value=-15.0,
        max_value=20.0,
        value=2.0,
        step=0.5,
        help="Percentage change applied to catalog unit prices."
    )
with col_s3:
    volume_change_pct = st.slider(
        "Order Volume Sensitivity (%)",
        min_value=-25.0,
        max_value=30.0,
        value=1.5,
        step=0.5,
        help="Expected elastic change in total units ordered."
    )

# -----------------------------------------------------------------------------
# 2. Simulation Execution
# -----------------------------------------------------------------------------
# Baseline calculation
base_revenue = float(filtered_df["net_sales"].sum())
base_profit = float(filtered_df["profit"].sum())
base_margin = (base_profit / base_revenue * 100.0) if base_revenue > 0 else 0.0
base_units = int(filtered_df["quantity"].sum())

# Simulated calculations on current dataset
sim_df = filtered_df.copy()

# Volume scaling
sim_df["sim_qty"] = sim_df["quantity"] * (1.0 + (volume_change_pct / 100.0))
# Unit price scaling
sim_df["sim_price"] = sim_df["unit_price"] * (1.0 + (price_change_pct / 100.0))
# Discount shift (bounded between 0% and 80%)
sim_df["sim_discount"] = np.clip(sim_df["discount"] + (discount_shift / 100.0), 0.0, 0.80)

# Financial computations
sim_df["sim_gross"] = sim_df["sim_qty"] * sim_df["sim_price"]
sim_df["sim_net_sales"] = sim_df["sim_gross"] * (1.0 - sim_df["sim_discount"])

# Standard cost estimation (preserve base cost ratio)
base_cost_ratio = np.where(sim_df["category"] == "Furniture", 0.73, np.where(sim_df["category"] == "Technology", 0.70, 0.50))
sim_df["sim_cost"] = sim_df["sim_qty"] * (sim_df["unit_price"] * base_cost_ratio)

sim_df["sim_profit"] = sim_df["sim_net_sales"] - sim_df["sim_cost"]

sim_revenue = float(sim_df["sim_net_sales"].sum())
sim_profit = float(sim_df["sim_profit"].sum())
sim_margin = (sim_profit / sim_revenue * 100.0) if sim_revenue > 0 else 0.0

# Deltas
delta_revenue = sim_revenue - base_revenue
delta_revenue_pct = (delta_revenue / base_revenue * 100.0) if base_revenue > 0 else 0.0

delta_profit = sim_profit - base_profit
delta_profit_pct = (delta_profit / abs(base_profit) * 100.0) if base_profit != 0 else 0.0

delta_margin_pts = sim_margin - base_margin

# -----------------------------------------------------------------------------
# 3. Projected Financial KPI Cards
# -----------------------------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
c1, c2, c3 = st.columns(3)

with c1:
    ui_components.render_kpi_card(
        "Projected Net Revenue",
        f"${sim_revenue:,.0f}",
        delta=round(delta_revenue_pct, 1),
        subtext=f"${delta_revenue:+,.0f} delta"
    )
with c2:
    ui_components.render_kpi_card(
        "Projected Net Profit",
        f"${sim_profit:,.0f}",
        delta=round(delta_profit_pct, 1),
        subtext=f"${delta_profit:+,.0f} delta"
    )
with c3:
    ui_components.render_kpi_card(
        "Projected Profit Margin",
        f"{sim_margin:.1f}%",
        delta=round(delta_margin_pts, 2),
        delta_suffix=" pts",
        subtext=f"Baseline was {base_margin:.1f}%"
    )

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 4. Baseline vs. Simulated Comparison Charts
# -----------------------------------------------------------------------------
col_waterfall, col_cat_impact = st.columns([6, 6])

with col_waterfall:
    st.markdown("#### 📊 Scenario Financial Impact (Baseline vs. Simulated)")
    
    fig_comp = go.Figure()
    categories = ["Revenue", "Profit"]
    
    fig_comp.add_trace(go.Bar(
        x=categories,
        y=[base_revenue, base_profit],
        name="Baseline Strategy",
        marker_color="#94A3B8",
        opacity=0.85,
        hovertemplate="<b>Baseline %{x}</b>: $%{y:,.2f}<extra></extra>"
    ))
    fig_comp.add_trace(go.Bar(
        x=categories,
        y=[sim_revenue, sim_profit],
        name="Simulated Scenario",
        marker_color="#2563EB" if delta_profit >= 0 else "#EF4444",
        opacity=0.90,
        hovertemplate="<b>Simulated %{x}</b>: $%{y:,.2f}<extra></extra>"
    ))
    
    fig_comp_layout = ui_components.get_plotly_layout(height=380)
    fig_comp_layout["barmode"] = "group"
    fig_comp_layout["yaxis"]["tickprefix"] = "$"
    fig_comp.update_layout(fig_comp_layout)
    st.plotly_chart(fig_comp, use_container_width=True)

with col_cat_impact:
    st.markdown("#### 🏷️ Category-Level Profit Shift")
    cat_base = filtered_df.groupby("category")["profit"].sum()
    cat_sim = sim_df.groupby("category")["sim_profit"].sum()
    
    cat_comp = pd.DataFrame({
        "Baseline Profit": cat_base,
        "Simulated Profit": cat_sim
    }).reset_index()
    cat_comp["Net Gain / Loss"] = cat_comp["Simulated Profit"] - cat_comp["Baseline Profit"]
    
    fig_cat_bar = px.bar(
        cat_comp,
        x="category",
        y="Net Gain / Loss",
        color="Net Gain / Loss",
        color_continuous_scale=["#EF4444", "#10B981"],
        color_continuous_midpoint=0,
        text=cat_comp["Net Gain / Loss"].apply(lambda v: f"${v:+,.0f}")
    )
    fig_cat_bar.update_traces(textposition="outside")
    fig_cat_layout = ui_components.get_plotly_layout(height=380, show_legend=False)
    fig_cat_layout["yaxis"]["tickprefix"] = "$"
    fig_cat_layout["xaxis"]["title"] = ""
    fig_cat_bar.update_layout(fig_cat_layout)
    st.plotly_chart(fig_cat_bar, use_container_width=True)

# -----------------------------------------------------------------------------
# 5. Scenario Summary Table
# -----------------------------------------------------------------------------
st.markdown("#### 📋 Category Sensitivity Schedule")
cat_detailed = filtered_df.groupby("category").agg(
    base_rev=("net_sales", "sum"),
    base_prof=("profit", "sum")
).reset_index()

cat_detailed["sim_rev"] = cat_detailed["category"].map(sim_df.groupby("category")["sim_net_sales"].sum())
cat_detailed["sim_prof"] = cat_detailed["category"].map(sim_df.groupby("category")["sim_profit"].sum())
cat_detailed["rev_shift"] = cat_detailed["sim_rev"] - cat_detailed["base_rev"]
cat_detailed["prof_shift"] = cat_detailed["sim_prof"] - cat_detailed["base_prof"]
cat_detailed["sim_margin"] = (cat_detailed["sim_prof"] / cat_detailed["sim_rev"] * 100.0).round(1).astype(str) + "%"

st.dataframe(
    cat_detailed.rename(columns={
        "category": "Category",
        "base_rev": "Baseline Revenue",
        "sim_rev": "Simulated Revenue",
        "rev_shift": "Revenue Delta",
        "base_prof": "Baseline Profit",
        "sim_prof": "Simulated Profit",
        "prof_shift": "Profit Delta",
        "sim_margin": "Simulated Margin"
    }).style.format({
        "Baseline Revenue": "${:,.2f}",
        "Simulated Revenue": "${:,.2f}",
        "Revenue Delta": "${:+,.2f}",
        "Baseline Profit": "${:,.2f}",
        "Simulated Profit": "${:,.2f}",
        "Profit Delta": "${:+,.2f}"
    }),
    use_container_width=True
)

# Export
st.markdown("---")
ui_components.render_download_section(cat_detailed, filename_prefix="scenario_simulation_results")
