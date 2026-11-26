"""
6_Market_Basket.py
Market Basket & Cross-Sell Affinities Dashboard Page.
Mines frequent itemsets and association rules using the Apriori algorithm,
visualizes rule strength (Support, Confidence, Lift), and provides an interactive
"Frequently Bought Together" product recommendation explorer.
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
import basket

st.set_page_config(page_title="Market Basket - Nexus Retail", page_icon="🛒", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

st.markdown("<span class='section-badge'>MERCHANDISING INTELLIGENCE</span>", unsafe_allow_html=True)
st.title("Market Basket Analysis & Product Affinity Mining")
st.markdown("Discover item co-purchase patterns, evaluate association rule metrics, and configure bundle cross-sell opportunities.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# -----------------------------------------------------------------------------
# 1. Parameter Threshold Controls
# -----------------------------------------------------------------------------
col_c1, col_c2, col_c3 = st.columns(3)
with col_c1:
    min_support = st.slider("Min Support Threshold (%)", min_value=0.5, max_value=15.0, value=1.0, step=0.5) / 100.0
with col_c2:
    min_confidence = st.slider("Min Confidence Threshold (%)", min_value=5.0, max_value=80.0, value=15.0, step=5.0) / 100.0
with col_c3:
    min_lift = st.slider("Min Lift Multiplier", min_value=1.0, max_value=5.0, value=1.05, step=0.05)

with st.spinner("Extracting frequent itemsets and association rules..."):
    rules_df = basket.generate_market_basket_rules(
        filtered_df,
        item_col="sub_category",
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift
    )

if rules_df.empty:
    st.warning("No association rules satisfied the specified support and confidence thresholds. Try lowering the thresholds above.")
    st.stop()

# Rule KPI Badges
total_rules = len(rules_df)
max_lift = rules_df["lift"].max()
avg_confidence = rules_df["confidence"].mean() * 100.0

c1, c2, c3 = st.columns(3)
with c1:
    ui_components.render_kpi_card("Total Active Rules Discovered", f"{total_rules:,}", subtext="statistically significant")
with c2:
    ui_components.render_kpi_card("Peak Lift Ratio", f"{max_lift:.2f}x", subtext="strongest cross-sell affinity")
with c3:
    ui_components.render_kpi_card("Average Rule Confidence", f"{avg_confidence:.1f}%", subtext="conditional conversion rate")

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 2. Association Rules Scatter Plot & Top Rules Table
# -----------------------------------------------------------------------------
col_scatter, col_top_rules = st.columns([6, 6])

with col_scatter:
    st.markdown("#### 🎯 Support vs. Confidence by Lift Strength")
    st.caption("Top right corner items represent high-frequency, high-probability cross-sell combinations.")
    
    fig_rules = px.scatter(
        rules_df,
        x="support",
        y="confidence",
        size="lift",
        color="lift",
        color_continuous_scale="Viridis",
        hover_name="rule_str",
        hover_data={"support": ":.2%", "confidence": ":.2%", "lift": ":.2f"}
    )
    layout = ui_components.get_plotly_layout(height=400)
    layout["xaxis"]["title"] = "Support (Transaction Prevalence)"
    layout["xaxis"]["tickformat"] = ".1%"
    layout["yaxis"]["title"] = "Confidence (Conditional Probability)"
    layout["yaxis"]["tickformat"] = ".0%"
    fig_rules.update_layout(layout)
    st.plotly_chart(fig_rules, use_container_width=True)

with col_top_rules:
    st.markdown("#### 🏆 Top Cross-Sell Rules by Lift")
    top_rules_view = rules_df[[
        "rule_str", "support", "confidence", "lift"
    ]].head(10)
    
    st.dataframe(
        top_rules_view.rename(columns={
            "rule_str": "Association Rule (If ➔ Then)",
            "support": "Support",
            "confidence": "Confidence",
            "lift": "Lift Ratio"
        }).style.format({
            "Support": "{:.2%}",
            "Confidence": "{:.1%}",
            "Lift Ratio": "{:.2f}x"
        }),
        use_container_width=True,
        height=400
    )

# -----------------------------------------------------------------------------
# 3. Interactive "Frequently Bought Together" Recommendation Explorer
# -----------------------------------------------------------------------------
st.markdown("---")
st.markdown("#### 🔍 'Frequently Bought Together' Bundle Explorer")
st.caption("Select a product sub-category to discover automated complementary bundle recommendations for merchandising campaigns.")

available_items = sorted(rules_df["antecedents_str"].unique().tolist())
selected_item = st.selectbox("Choose a primary sub-category:", options=available_items, index=0)

recommendations = basket.get_frequently_bought_together(rules_df, selected_item, top_n=4)

if recommendations:
    st.markdown(f"##### Recommended Add-Ons for **{selected_item}**:")
    rec_cols = st.columns(len(recommendations))
    for idx, rec in enumerate(recommendations):
        with rec_cols[idx]:
            st.markdown(f"""
            <div class="metric-card" style="border-top: 4px solid #2563EB;">
                <div style="font-size:0.75rem; font-weight:700; color:#2563EB; text-transform:uppercase;">RECOMMENDED ADD-ON</div>
                <div style="font-size:1.15rem; font-weight:700; margin: 6px 0; color:var(--text-primary);">{rec['recommended_item']}</div>
                <div style="font-size:0.85rem; color:var(--text-muted); margin-bottom:8px;">Lift Multiplier: <b>{rec['lift_multiplier']:.2f}x</b></div>
                <div style="font-size:0.85rem; color:var(--text-muted); margin-bottom:8px;">Confidence: <b>{rec['confidence_pct']:.1f}%</b></div>
                <div style="font-size:0.80rem; color:var(--text-muted); background:var(--sidebar-bg); padding:8px; border-radius:6px;">{rec['business_note']}</div>
            </div>
            """, unsafe_allow_html=True)
else:
    st.info(f"No high-affinity add-ons discovered for '{selected_item}' under current threshold settings.")

# Export
st.markdown("---")
ui_components.render_download_section(rules_df, filename_prefix="market_basket_association_rules")
