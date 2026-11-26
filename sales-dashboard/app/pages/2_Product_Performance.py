"""
2_Product_Performance.py
Product Performance & Margin Elasticity Dashboard Page.
Explores the product catalog hierarchy via Treemaps, evaluates profit erosion against discount tiers,
and identifies top profit drivers alongside loss-making products.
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

st.set_page_config(page_title="Product Performance - Nexus Retail", page_icon="📦", layout="wide")

filtered_df, active_filters = ui_components.render_sidebar_filters()

if "product" not in filtered_df.columns and "product_name" in filtered_df.columns:
    filtered_df["product"] = filtered_df["product_name"]
if "product_name" not in filtered_df.columns and "product" in filtered_df.columns:
    filtered_df["product_name"] = filtered_df["product"]

st.markdown("<span class='section-badge'>CATALOG INTELLIGENCE</span>", unsafe_allow_html=True)
st.title("Product Performance & Margin Analysis")
st.markdown("Examine product hierarchy contributions, analyze discount margin elasticity, and pinpoint loss-making items.")

if filtered_df.empty:
    ui_components.render_empty_state_message()
    st.stop()

# -----------------------------------------------------------------------------
# 1. Category to Sub-Category Treemap
# -----------------------------------------------------------------------------
st.markdown("#### 🌳 Product Catalog Revenue & Margin Hierarchy")
prod_col = "product" if "product" in filtered_df.columns else "product_name"
treemap_data = filtered_df.groupby(["category", "sub_category", prod_col]).agg(
    revenue=("net_sales", "sum"),
    profit=("profit", "sum")
).reset_index()
if prod_col != "product":
    treemap_data["product"] = treemap_data[prod_col]
treemap_data["margin_pct"] = (treemap_data["profit"] / treemap_data["revenue"] * 100.0).round(1)

fig_treemap = px.treemap(
    treemap_data,
    path=[px.Constant("All Catalog"), "category", "sub_category", "product"],
    values="revenue",
    color="margin_pct",
    color_continuous_scale="RdBu",
    color_continuous_midpoint=15.0,
    hover_data={"revenue": ":$,.2f", "profit": ":$,.2f", "margin_pct": ":.1f%"}
)
fig_treemap.update_layout(ui_components.get_plotly_layout(height=450, show_legend=False))
fig_treemap.update_traces(
    hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.2f}<br>Profit Margin: %{color:.1f}%<extra></extra>"
)
st.plotly_chart(fig_treemap, use_container_width=True)

# -----------------------------------------------------------------------------
# 2. Profit vs Discount Elasticity Scatter Plot
# -----------------------------------------------------------------------------
col_scatter, col_elasticity = st.columns([7, 5])

with col_scatter:
    st.markdown("#### 📉 Profit vs. Discount Elasticity")
    st.caption("Transactions falling below $0 profit (highlighted red zone) represent margin erosion from excessive discounts.")
    
    # Sample 1000 rows if huge for smooth interactive rendering
    scatter_sample = filtered_df.sample(min(1200, len(filtered_df)), random_state=42)
    
    fig_scatter = px.scatter(
        scatter_sample,
        x="discount",
        y="profit",
        color="category",
        color_discrete_map={
            "Technology": "#2563EB",
            "Furniture": "#14B8A6",
            "Office Supplies": "#8B5CF6"
        },
        size="quantity",
        hover_data=["product", "sub_category", "net_sales"],
        opacity=0.75
    )
    # Highlight zero line
    fig_scatter.add_hline(y=0, line_dash="dash", line_color="#EF4444", annotation_text="Breakeven Line ($0 Profit)", annotation_position="bottom right")
    
    layout = ui_components.get_plotly_layout(height=420)
    layout["xaxis"]["title"] = "Discount Rate (0.0 to 0.60)"
    layout["xaxis"]["tickformat"] = ".0%"
    layout["yaxis"]["title"] = "Net Profit ($)"
    layout["yaxis"]["tickprefix"] = "$"
    fig_scatter.update_layout(layout)
    st.plotly_chart(fig_scatter, use_container_width=True)

with col_elasticity:
    st.markdown("#### 🏷️ Discount Band Profitability Matrix")
    st.caption("Average margin breakdown by promotional tier.")
    
    disc_df = filtered_df.copy()
    disc_df["discount_tier"] = pd.cut(
        disc_df["discount"],
        bins=[-0.01, 0.05, 0.15, 0.25, 0.40, 1.0],
        labels=["0% (Full Price)", "6% - 15% (Low)", "16% - 25% (Moderate)", "26% - 40% (Deep)", "41%+ (Clearance)"]
    )
    
    tier_summary = disc_df.groupby("discount_tier", observed=False).agg(
        transactions=("order_id", "count"),
        revenue=("net_sales", "sum"),
        profit=("profit", "sum")
    ).reset_index()
    tier_summary["margin_pct"] = (tier_summary["profit"] / tier_summary["revenue"] * 100.0).round(1)
    
    # Color-coded tier margin bar
    fig_tier_bar = px.bar(
        tier_summary,
        x="discount_tier",
        y="margin_pct",
        color="margin_pct",
        color_continuous_scale=["#EF4444", "#F59E0B", "#10B981"],
        color_continuous_midpoint=10.0,
        text=tier_summary["margin_pct"].apply(lambda m: f"{m:.1f}%")
    )
    fig_tier_bar.update_traces(textposition="outside")
    fig_tier_layout = ui_components.get_plotly_layout(height=380, show_legend=False)
    fig_tier_layout["yaxis"]["title"] = "Profit Margin %"
    fig_tier_layout["xaxis"]["title"] = ""
    fig_tier_bar.update_layout(fig_tier_layout)
    st.plotly_chart(fig_tier_bar, use_container_width=True)

# -----------------------------------------------------------------------------
# 3. Top 10 Best Performers vs Bottom 10 Loss-Makers
# -----------------------------------------------------------------------------
col_top10, col_bot10 = st.columns(2)

prod_totals = filtered_df.groupby([prod_col, "category"]).agg(
    total_sales=("net_sales", "sum"),
    total_profit=("profit", "sum"),
    avg_discount=("discount", "mean"),
    units_sold=("quantity", "sum")
).reset_index()
if prod_col != "product":
    prod_totals["product"] = prod_totals[prod_col]
prod_totals["margin_pct"] = (prod_totals["total_profit"] / prod_totals["total_sales"] * 100.0).round(1)

with col_top10:
    st.markdown("#### 🌟 Top 10 Most Profitable Products")
    top_10 = prod_totals.sort_values("total_profit", ascending=False).head(10)
    fig_t10 = px.bar(
        top_10,
        x="total_profit",
        y="product",
        orientation="h",
        color="category",
        color_discrete_map={
            "Technology": "#2563EB",
            "Furniture": "#14B8A6",
            "Office Supplies": "#8B5CF6"
        },
        category_orders={"product": top_10["product"].tolist()[::-1]}
    )
    fig_t10_layout = ui_components.get_plotly_layout(height=400)
    fig_t10_layout["xaxis"]["title"] = "Total Profit ($)"
    fig_t10_layout["xaxis"]["tickprefix"] = "$"
    fig_t10_layout["yaxis"]["title"] = ""
    fig_t10.update_layout(fig_t10_layout)
    st.plotly_chart(fig_t10, use_container_width=True)

with col_bot10:
    st.markdown("#### ⚠️ Bottom 10 Products (Margin Loss Risks)")
    bot_10 = prod_totals.sort_values("total_profit", ascending=True).head(10)
    fig_b10 = px.bar(
        bot_10,
        x="total_profit",
        y="product",
        orientation="h",
        color="total_profit",
        color_continuous_scale=["#EF4444", "#F59E0B", "#10B981"],
        color_continuous_midpoint=0,
        category_orders={"product": bot_10["product"].tolist()[::-1]}
    )
    fig_b10_layout = ui_components.get_plotly_layout(height=400, show_legend=False)
    fig_b10_layout["xaxis"]["title"] = "Net Profit / Loss ($)"
    fig_b10_layout["xaxis"]["tickprefix"] = "$"
    fig_b10_layout["yaxis"]["title"] = ""
    fig_b10.update_layout(fig_b10_layout)
    st.plotly_chart(fig_b10, use_container_width=True)

# Export
st.markdown("---")
ui_components.render_download_section(prod_totals, filename_prefix="product_performance_summary")
