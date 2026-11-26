"""
ui_components.py
Shared UI components, theme management, sidebar filters, Plotly chart theming,
and export utilities for the Streamlit multipage application.
"""

from typing import Tuple, Optional, List, Dict, Any
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

import db

ASSETS_DIR = BASE_DIR / "assets"
CSS_PATH = ASSETS_DIR / "style.css"
LOGO_SVG = ASSETS_DIR / "logo.svg"

# Palette definitions
THEME_PALETTES = {
    "Light": {
        "bg": "#F8FAFC",
        "card_bg": "#FFFFFF",
        "card_border": "#E2E8F0",
        "text_primary": "#0F172A",
        "text_muted": "#64748B",
        "sidebar_bg": "#F1F5F9",
        "plotly_template": "plotly_white",
        "grid_color": "#F1F5F9",
        "paper_bg": "rgba(0,0,0,0)",
        "plot_bg": "rgba(0,0,0,0)"
    },
    "Dark": {
        "bg": "#0F172A",
        "card_bg": "#1E293B",
        "card_border": "#334155",
        "text_primary": "#F8FAFC",
        "text_muted": "#94A3B8",
        "sidebar_bg": "#0B1120",
        "plotly_template": "plotly_dark",
        "grid_color": "#334155",
        "paper_bg": "rgba(0,0,0,0)",
        "plot_bg": "rgba(0,0,0,0)"
    }
}

PRIMARY_COLOR = "#2563EB"   # Deep Blue
ACCENT_COLOR = "#14B8A6"    # Accent Teal
SUCCESS_COLOR = "#10B981"   # Semantic Green (positive only)
DANGER_COLOR = "#EF4444"    # Semantic Red (negative only)
WARNING_COLOR = "#F59E0B"   # Warm Amber
PURPLE_COLOR = "#8B5CF6"


@st.cache_data(show_spinner=False)
def load_cached_raw_data() -> pd.DataFrame:
    """Loads and caches entire dimensional sales dataset from SQLite."""
    df = db.load_fact_data()
    if "product_name" in df.columns and "product" not in df.columns:
        df["product"] = df["product_name"]
    return df


def apply_custom_css():
    """Injects custom CSS styles and dynamic color tokens based on chosen theme."""
    # Ensure theme state exists
    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "Light"

    theme = THEME_PALETTES[st.session_state["theme_mode"]]

    css_content = ""
    if CSS_PATH.exists():
        with open(CSS_PATH, "r", encoding="utf-8") as f:
            css_content = f.read()

    theme_vars = f"""
    <style>
    :root {{
        --card-bg: {theme['card_bg']};
        --card-border: {theme['card_border']};
        --text-primary: {theme['text_primary']};
        --text-muted: {theme['text_muted']};
        --sidebar-bg: {theme['sidebar_bg']};
    }}
    body, [data-testid="stAppViewContainer"] {{
        background-color: {theme['bg']} !important;
        color: {theme['text_primary']} !important;
    }}
    {css_content}
    </style>
    """
    st.markdown(theme_vars, unsafe_allow_html=True)


def render_sidebar_filters() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Renders standardized sidebar navigation header, date pickers, categorical multiselects,
    reset filter controls, and theme switch.
    Persists selections across pages via st.session_state.
    """
    apply_custom_css()
    full_df = load_cached_raw_data()
    if "product" not in full_df.columns and "product_name" in full_df.columns:
        full_df["product"] = full_df["product_name"]
    if "product_name" not in full_df.columns and "product" in full_df.columns:
        full_df["product_name"] = full_df["product"]

    if full_df.empty:
        st.sidebar.error("Database table is empty. Please run Phase 1 data pipeline.")
        return pd.DataFrame(), {}

    # Sidebar Header
    if LOGO_SVG.exists():
        with open(LOGO_SVG, "r", encoding="utf-8") as f:
            svg_code = f.read()
        st.sidebar.markdown(f"<div style='margin-bottom:12px;'>{svg_code}</div>", unsafe_allow_html=True)
    else:
        st.sidebar.markdown("### 📊 **NEXUS RETAIL INTELLIGENCE**")

    # Dark / Light Theme Toggle
    st.sidebar.markdown("---")
    theme_choice = st.sidebar.radio(
        "Theme Preference",
        options=["Light", "Dark"],
        index=0 if st.session_state.get("theme_mode", "Light") == "Light" else 1,
        horizontal=True,
        key="theme_toggle_radio"
    )
    if theme_choice != st.session_state.get("theme_mode", "Light"):
        st.session_state["theme_mode"] = theme_choice
        st.rerun()

    st.sidebar.markdown("### 🔍 Global Data Filters")

    # Date range calculations
    min_date = pd.to_datetime(full_df["order_date"].min()).date()
    max_date = pd.to_datetime(full_df["order_date"].max()).date()

    # Initialize session state filter keys if not present
    if "filter_start_date" not in st.session_state:
        st.session_state["filter_start_date"] = min_date
    if "filter_end_date" not in st.session_state:
        st.session_state["filter_end_date"] = max_date
    if "filter_regions" not in st.session_state:
        st.session_state["filter_regions"] = sorted(full_df["region"].unique().tolist())
    if "filter_categories" not in st.session_state:
        st.session_state["filter_categories"] = sorted(full_df["category"].unique().tolist())
    if "filter_segments" not in st.session_state:
        st.session_state["filter_segments"] = sorted(full_df["segment"].unique().tolist())

    # Reset Button
    if st.sidebar.button("🔄 Reset All Filters", use_container_width=True):
        st.session_state["filter_start_date"] = min_date
        st.session_state["filter_end_date"] = max_date
        st.session_state["filter_regions"] = sorted(full_df["region"].unique().tolist())
        st.session_state["filter_categories"] = sorted(full_df["category"].unique().tolist())
        st.session_state["filter_segments"] = sorted(full_df["segment"].unique().tolist())
        st.rerun()

    # 1. Date Range Picker
    date_selection = st.sidebar.date_input(
        "Order Date Range",
        value=(st.session_state["filter_start_date"], st.session_state["filter_end_date"]),
        min_value=min_date,
        max_value=max_date,
        key="sidebar_date_picker"
    )

    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        start_date, end_date = date_selection
        st.session_state["filter_start_date"] = start_date
        st.session_state["filter_end_date"] = end_date
    else:
        start_date = st.session_state["filter_start_date"]
        end_date = st.session_state["filter_end_date"]

    # 2. Region Multiselect
    all_regions = sorted(full_df["region"].unique().tolist())
    sel_regions = st.sidebar.multiselect(
        "Region",
        options=all_regions,
        default=st.session_state["filter_regions"],
        key="sidebar_regions_ms"
    )
    st.session_state["filter_regions"] = sel_regions

    # 3. Category Multiselect
    all_categories = sorted(full_df["category"].unique().tolist())
    sel_categories = st.sidebar.multiselect(
        "Product Category",
        options=all_categories,
        default=st.session_state["filter_categories"],
        key="sidebar_categories_ms"
    )
    st.session_state["filter_categories"] = sel_categories

    # 4. Customer Segment Multiselect
    all_segments = sorted(full_df["segment"].unique().tolist())
    sel_segments = st.sidebar.multiselect(
        "Customer Segment",
        options=all_segments,
        default=st.session_state["filter_segments"],
        key="sidebar_segments_ms"
    )
    st.session_state["filter_segments"] = sel_segments

    # Filter the dataframe
    mask = (
        (pd.to_datetime(full_df["order_date"]).dt.date >= start_date) &
        (pd.to_datetime(full_df["order_date"]).dt.date <= end_date) &
        (full_df["region"].isin(sel_regions)) &
        (full_df["category"].isin(sel_categories)) &
        (full_df["segment"].isin(sel_segments))
    )
    filtered_df = full_df[mask].copy()

    # Record filter state metadata
    active_filters = {
        "start_date": str(start_date),
        "end_date": str(end_date),
        "regions": sel_regions,
        "categories": sel_categories,
        "segments": sel_segments,
        "total_rows": len(filtered_df),
        "unfiltered_rows": len(full_df),
        "retention_pct": round(len(filtered_df) / len(full_df) * 100.0, 1) if len(full_df) > 0 else 0
    }

    # Sidebar Filter Status Badge
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        f"<div style='font-size:0.8rem; color:var(--text-muted);'>"
        f"Filtered Records: <b>{len(filtered_df):,}</b> / {len(full_df):,} ({active_filters['retention_pct']}%)<br>"
        f"Active Timeframe: {start_date} to {end_date}</div>",
        unsafe_allow_html=True
    )

    return filtered_df, active_filters


def render_kpi_card(
    title: str,
    value: str,
    delta: Optional[float] = None,
    delta_suffix: str = "%",
    delta_is_higher_better: bool = True,
    subtext: str = "vs previous period"
):
    """Renders a polished Power BI / Stripe style KPI metric card."""
    delta_html = ""
    if delta is not None:
        is_positive = delta > 0
        is_neutral = delta == 0
        
        if is_neutral:
            color_class = "delta-neutral"
            arrow = "•"
        elif (is_positive and delta_is_higher_better) or (not is_positive and not delta_is_higher_better):
            color_class = "delta-positive"
            arrow = "▲" if is_positive else "▼"
        else:
            color_class = "delta-negative"
            arrow = "▲" if is_positive else "▼"

        sign = "+" if delta > 0 else ""
        delta_html = f'<div class="metric-delta {color_class}"><span>{arrow} {sign}{delta:.1f}{delta_suffix}</span><span style="font-weight:400; color:var(--text-muted); margin-left:4px;">{subtext}</span></div>'

    card_html = f'<div class="metric-card"><div class="metric-title">{title}</div><div class="metric-value">{value}</div>{delta_html}</div>'
    st.markdown(card_html, unsafe_allow_html=True)


def get_plotly_layout(
    height: int = 400,
    title: str = "",
    show_legend: bool = True
) -> Dict[str, Any]:
    """Generates an executive-ready Plotly layout dictionary matching the active theme."""
    theme_name = st.session_state.get("theme_mode", "Light")
    theme = THEME_PALETTES[theme_name]

    return dict(
        title=dict(
            text=f"<b>{title}</b>" if title else "",
            font=dict(family="Inter, sans-serif", size=15, color=theme["text_primary"]),
            x=0.01,
            xanchor="left"
        ),
        height=height,
        template=theme["plotly_template"],
        paper_bgcolor=theme["paper_bg"],
        plot_bgcolor=theme["plot_bg"],
        margin=dict(l=40, r=20, t=50 if title else 25, b=40),
        font=dict(family="Inter, sans-serif", color=theme["text_primary"], size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11)
        ) if show_legend else dict(visible=False),
        xaxis=dict(
            gridcolor=theme["grid_color"],
            linecolor=theme["card_border"],
            zerolinecolor=theme["card_border"]
        ),
        yaxis=dict(
            gridcolor=theme["grid_color"],
            linecolor=theme["card_border"],
            zerolinecolor=theme["card_border"]
        ),
        hoverlabel=dict(
            font_family="Inter",
            font_size=12
        )
    )


def render_empty_state_message():
    """Renders a graceful notification when filters return 0 rows."""
    st.warning("⚠️ **No transaction records match the current filter selection.**")
    st.info("💡 **Suggestion**: Try widening the date range, adding more regions or categories in the sidebar, or click **Reset All Filters**.")


def render_download_section(df: pd.DataFrame, filename_prefix: str = "retail_sales_data"):
    """Adds a standard download section for filtered data export."""
    if df is not None and not df.empty:
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"📥 Download Filtered Data as CSV ({len(df):,} records)",
            data=csv_data,
            file_name=f"{filename_prefix}_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )
