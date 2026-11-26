"""
app.py
Clean, SaaS-style Sales Analytics Dashboard built with Streamlit, Pandas, NumPy & Plotly.
Run with: streamlit run app.py
"""

from html import escape as html_escape
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analytics

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ICON_PATH = ASSETS_DIR / "icon.svg"
LOGO_PATH = ASSETS_DIR / "logo.svg"
SAMPLE_UPLOAD_PATH = Path(__file__).resolve().parent / "data" / "sample_upload_sales.csv"

st.set_page_config(
    page_title="SalesPulse | Retail Sales Analytics Dashboard",
    page_icon=str(ICON_PATH) if ICON_PATH.exists() else ":material/monitoring:",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRIMARY = "#2563EB"
TEAL = "#14B8A6"
GREEN = "#10B981"
RED = "#EF4444"
AMBER = "#F59E0B"
PURPLE = "#8B5CF6"
SLATE = "#94A3B8"

CATEGORY_COLORS = {
    "Technology": PRIMARY,
    "Furniture": TEAL,
    "Office Supplies": PURPLE,
    "Appliances": AMBER,
    "Software & Services": "#0EA5E9",
}

SEGMENT_COLORS = {
    "Consumer": PRIMARY,
    "Corporate": TEAL,
    "Small Business": PURPLE,
    "Enterprise": "#0EA5E9",
    "Home Office": AMBER,
}

NAV_ITEMS = [
    {"id": "overview", "label": "Overview & Forecast", "icon": ":material/monitoring:"},
    {"id": "cat_seg", "label": "Category & Segment", "icon": ":material/category:"},
    {"id": "products", "label": "Products & Margins", "icon": ":material/inventory_2:"},
    {"id": "customers", "label": "Customers & RFM", "icon": ":material/group:"},
    {"id": "geography", "label": "Geography", "icon": ":material/public:"},
    {"id": "insights", "label": "Insights & Simulator", "icon": ":material/lightbulb:"},
    {"id": "data", "label": "Data & Export", "icon": ":material/table_chart:"},
]

THEMES: Dict[str, Dict[str, str]] = {
    "Light": {
        "bg": "#F8FAFC",
        "card_bg": "#FFFFFF",
        "border": "#E2E8F0",
        "text": "#0F172A",
        "muted": "#64748B",
        "sidebar": "#F1F5F9",
        "input_bg": "#FFFFFF",
        "table_header": "#F1F5F9",
        "table_stripe": "#F8FAFC",
        "table_hover": "#EFF6FF",
        "accent_text": "#1D4ED8",
        "nav_active": "rgba(37, 99, 235, 0.10)",
        "nav_active_border": "rgba(37, 99, 235, 0.22)",
        "nav_active_text": "#1D4ED8",
        "nav_hover": "rgba(15, 23, 42, 0.05)",
        "grid": "#E2E8F0",
        "template": "plotly_white",
    },
    "Dark": {
        "bg": "#0F172A",
        "card_bg": "#1E293B",
        "border": "#334155",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "sidebar": "#0B1120",
        "input_bg": "#1E293B",
        "table_header": "#0F172A",
        "table_stripe": "#243247",
        "table_hover": "#334155",
        "accent_text": "#60A5FA",
        "nav_active": "rgba(59, 130, 246, 0.20)",
        "nav_active_border": "rgba(59, 130, 246, 0.40)",
        "nav_active_text": "#60A5FA",
        "nav_hover": "rgba(248, 250, 252, 0.07)",
        "grid": "#334155",
        "template": "plotly_dark",
    },
}


@st.cache_data(show_spinner=False)
def get_default_data() -> pd.DataFrame:
    return analytics.load_sales_data(analytics.DEFAULT_DATA_PATH)


def inject_styles(theme_name: str) -> None:
    t = THEMES[theme_name]
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        [data-testid="stHeader"] {{
            background-color: {t['bg']} !important;
            color: {t['text']} !important;
        }}
        [data-testid="stHeader"] *,
        [data-testid="stToolbar"] *,
        [data-testid="stSidebarCollapseButton"] *,
        [data-testid="collapsedControl"] * {{
            color: {t['text']} !important;
            fill: {t['text']} !important;
        }}
        [data-testid="stAppViewContainer"] {{
            background-color: {t['bg']} !important;
            color: {t['text']} !important;
        }}
        [data-testid="stSidebar"] {{
            background-color: {t['sidebar']} !important;
            border-right: 1px solid {t['border']} !important;
            color: {t['text']} !important;
        }}
        /* Headings, widget labels, markdown text in both Light & Dark */
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4,
        [data-testid="stAppViewContainer"] [data-testid="stHeading"] *,
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] *,
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] li,
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
            color: {t['text']} !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] *,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {{
            color: {t['muted']} !important;
        }}
        /* Inputs, Selectboxes, Multiselects, Date Inputs */
        [data-testid="stAppViewContainer"] [data-baseweb="input"],
        [data-testid="stAppViewContainer"] [data-baseweb="input"] > div,
        [data-testid="stAppViewContainer"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="input"],
        [data-testid="stSidebar"] [data-baseweb="select"] > div {{
            background-color: {t['input_bg']} !important;
            color: {t['text']} !important;
            border-color: {t['border']} !important;
        }}
        [data-testid="stAppViewContainer"] [data-baseweb="input"] input,
        [data-testid="stAppViewContainer"] [data-baseweb="select"] input,
        [data-testid="stAppViewContainer"] [data-baseweb="select"] span,
        [data-testid="stAppViewContainer"] [data-baseweb="select"] div {{
            color: {t['text']} !important;
        }}
        [data-testid="stAppViewContainer"] [data-baseweb="select"] svg {{
            fill: {t['muted']} !important;
        }}
        [data-baseweb="tag"] {{
            background-color: {PRIMARY} !important;
            color: #FFFFFF !important;
        }}
        [data-baseweb="tag"] span,
        [data-baseweb="tag"] svg {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}
        /* BaseWeb Portals (Dropdown lists, Date Calendars, Popover Dialogs) */
        [data-baseweb="popover"],
        [data-baseweb="popover"] > div,
        [data-baseweb="menu"],
        [role="listbox"],
        [data-baseweb="calendar"],
        [data-testid="stPopoverBody"] {{
            background-color: {t['card_bg']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
        }}
        [data-baseweb="popover"] *,
        [role="listbox"] *,
        [data-baseweb="calendar"] *,
        [data-testid="stPopoverBody"] * {{
            color: {t['text']} !important;
        }}
        [role="option"]:hover,
        [role="option"][aria-selected="true"] {{
            background-color: {t['nav_active']} !important;
        }}
        /* File uploader inside popover */
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {t['input_bg']} !important;
            border-color: {t['border']} !important;
        }}
        [data-testid="stFileUploaderDropzone"] button {{
            background-color: {t['card_bg']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
        }}
        /* Segmented controls */
        [data-testid="stButtonGroup"] button {{
            background-color: {t['card_bg']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
        }}
        [data-testid="stButtonGroup"] button[aria-checked="true"],
        [data-testid="stButtonGroup"] button[aria-pressed="true"],
        [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {{
            background-color: {PRIMARY} !important;
            color: #FFFFFF !important;
            border-color: {PRIMARY} !important;
        }}
        [data-testid="stButtonGroup"] button[aria-checked="true"] *,
        [data-testid="stButtonGroup"] button[aria-pressed="true"] *,
        [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] * {{
            color: #FFFFFF !important;
        }}
        /* Sliders & Alerts */
        [data-testid="stSlider"] [data-testid="stTickBarMin"],
        [data-testid="stSlider"] [data-testid="stTickBarMax"],
        [data-testid="stSlider"] [data-testid="stThumbValue"] {{
            color: {t['text']} !important;
        }}
        [data-testid="stAlert"] {{
            background-color: {t['card_bg']} !important;
            border: 1px solid {t['border']} !important;
            color: {t['text']} !important;
        }}
        [data-testid="stAlert"] p,
        [data-testid="stAlert"] span,
        [data-testid="stAlert"] strong {{
            color: {t['text']} !important;
        }}
        /* Standard Action Buttons */
        [data-testid="stAppViewContainer"] .stButton > button,
        .stDownloadButton > button,
        [data-testid="stPopover"] > button {{
            background-color: {t['card_bg']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 8px !important;
            white-space: nowrap !important;
        }}
        [data-testid="stAppViewContainer"] .stButton > button *,
        .stDownloadButton > button *,
        [data-testid="stPopover"] > button * {{
            color: {t['text']} !important;
        }}
        /* Professional SaaS sidebar nav links */
        [data-testid="stSidebar"] .stVerticalBlock {{
            gap: 0.35rem;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"],
        [data-testid="stSidebar"] button[kind="tertiary"] {{
            width: 100% !important;
            justify-content: flex-start !important;
            background: transparent !important;
            border: 1px solid transparent !important;
            border-left: 3px solid transparent !important;
            border-radius: 8px !important;
            padding: 0.45rem 0.75rem !important;
            min-height: 2.35rem !important;
            color: {t['muted']} !important;
            font-weight: 500 !important;
            box-shadow: none !important;
            transition: all 0.15s ease !important;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"] *,
        [data-testid="stSidebar"] button[kind="tertiary"] * {{
            color: {t['muted']} !important;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"]:hover,
        [data-testid="stSidebar"] button[kind="tertiary"]:hover {{
            background-color: {t['nav_hover']} !important;
            color: {t['text']} !important;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"]:hover *,
        [data-testid="stSidebar"] button[kind="tertiary"]:hover * {{
            color: {t['text']} !important;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"],
        [data-testid="stSidebar"] button[kind="primary"] {{
            width: 100% !important;
            justify-content: flex-start !important;
            background-color: {t['nav_active']} !important;
            border: 1px solid {t['nav_active_border']} !important;
            border-left: 3px solid {PRIMARY} !important;
            border-radius: 8px !important;
            padding: 0.45rem 0.75rem !important;
            min-height: 2.35rem !important;
            color: {t['nav_active_text']} !important;
            font-weight: 600 !important;
            box-shadow: none !important;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] *,
        [data-testid="stSidebar"] button[kind="primary"] * {{
            color: {t['nav_active_text']} !important;
        }}
        [data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"] p,
        [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] p {{
            font-size: 0.90rem !important;
        }}
        .nav-heading {{
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            color: {t['muted']};
            padding: 6px 4px 2px 4px;
        }}
        .block-container {{
            padding-top: 2.1rem;
            padding-bottom: 1.5rem;
            max-width: 96%;
        }}
        /* Top SaaS Navbar */
        .sp-navbar {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            background-color: {t['card_bg']};
            border: 1px solid {t['border']};
            border-radius: 14px;
            padding: 12px 18px;
            margin-bottom: 14px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }}
        .sp-nav-left {{
            display: flex;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .sp-nav-brand {{
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {t['text']};
            line-height: 1.15;
        }}
        .sp-nav-sub {{
            font-size: 0.74rem;
            color: {t['muted']};
        }}
        .sp-nav-divider {{
            width: 1px;
            height: 24px;
            background-color: {t['border']};
            margin: 0 2px;
        }}
        .sp-view-pill {{
            display: inline-flex;
            align-items: center;
            padding: 4px 11px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            background-color: {t['nav_active']};
            color: {t['accent_text']};
            border: 1px solid {t['nav_active_border']};
        }}
        .sp-nav-right {{
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .sp-chip {{
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 4px 10px;
            border-radius: 8px;
            font-size: 0.75rem;
            font-weight: 500;
            background-color: {t['sidebar']};
            color: {t['muted']};
            border: 1px solid {t['border']};
            white-space: nowrap;
        }}
        .sp-chip b {{
            color: {t['text']};
            font-weight: 600;
        }}
        /* Clean Workspace Footer */
        .sp-footer {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            margin-top: 28px;
            padding: 14px 18px;
            background-color: {t['card_bg']};
            border: 1px solid {t['border']};
            border-radius: 12px;
            font-size: 0.78rem;
            color: {t['muted']};
        }}
        .sp-footer-left {{
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .sp-footer b {{
            color: {t['text']};
        }}
        .brand-box {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 2px 2px 12px 2px;
            border-bottom: 1px solid {t['border']};
            margin-bottom: 8px;
        }}
        .brand-title {{
            font-size: 1.15rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {t['text']};
            line-height: 1.15;
        }}
        .brand-sub {{
            font-size: 0.74rem;
            color: {t['muted']};
        }}
        .kpi-card {{
            background-color: {t['card_bg']};
            border: 1px solid {t['border']};
            border-radius: 12px;
            padding: 15px 18px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
            margin-bottom: 10px;
        }}
        .kpi-title {{
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {t['muted']};
            margin-bottom: 4px;
        }}
        .kpi-value {{
            font-size: clamp(1.12rem, 1.35vw, 1.45rem);
            font-weight: 700;
            color: {t['text']};
            line-height: 1.25;
            white-space: nowrap;
            margin-bottom: 4px;
        }}
        .kpi-delta {{
            font-size: 0.77rem;
            font-weight: 600;
        }}
        .delta-pos {{ color: {GREEN}; }}
        .delta-neg {{ color: {RED}; }}
        .delta-flat {{ color: {t['muted']}; }}
        .insight-box {{
            background-color: {t['card_bg']};
            border: 1px solid {t['border']};
            border-left-width: 5px;
            border-radius: 10px;
            padding: 14px 18px;
            margin-bottom: 12px;
            color: {t['text']};
        }}
        /* Theme-synchronized tables */
        .sp-table-wrap {{
            border: 1px solid {t['border']};
            border-radius: 10px;
            overflow: auto;
            background-color: {t['card_bg']};
            margin-bottom: 10px;
        }}
        .sp-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.84rem;
            color: {t['text']};
        }}
        .sp-table thead th {{
            position: sticky;
            top: 0;
            z-index: 1;
            background-color: {t['table_header']};
            color: {t['muted']};
            font-weight: 600;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            padding: 9px 12px;
            border-bottom: 1px solid {t['border']};
            text-align: left;
            white-space: nowrap;
        }}
        .sp-table tbody td {{
            padding: 8px 12px;
            border-bottom: 1px solid {t['border']};
            color: {t['text']};
            white-space: nowrap;
        }}
        .sp-table tbody tr:nth-child(even) {{
            background-color: {t['table_stripe']};
        }}
        .sp-table tbody tr:hover {{
            background-color: {t['table_hover']};
        }}
        .sp-num {{
            text-align: right !important;
            font-variant-numeric: tabular-nums;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def chart_layout(theme_name: str, height: int = 380, title: str = "", show_legend: bool = True) -> Dict[str, Any]:
    t = THEMES[theme_name]
    return dict(
        title=dict(text=f"<b>{title}</b>" if title else "", font=dict(size=15, color=t["text"]), x=0.01),
        height=height,
        template=t["template"],
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=t["text"], size=12),
        margin=dict(l=36, r=18, t=44 if title else 24, b=36),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=t["text"])
        ) if show_legend else dict(visible=False),
        xaxis=dict(gridcolor=t["grid"], linecolor=t["border"], color=t["text"], tickfont=dict(color=t["muted"]), title_font=dict(color=t["text"])),
        yaxis=dict(gridcolor=t["grid"], linecolor=t["border"], color=t["text"], tickfont=dict(color=t["muted"]), title_font=dict(color=t["text"])),
        hoverlabel=dict(bgcolor=t["card_bg"], bordercolor=t["border"], font=dict(color=t["text"])),
    )


def render_chart(fig: go.Figure, theme_name: Optional[str] = None) -> None:
    t = THEMES[theme_name or st.session_state.get("theme_mode", "Light")]
    fig.update_coloraxes(colorbar=dict(tickfont=dict(color=t["text"]), title=dict(font=dict(color=t["text"]))))
    st.plotly_chart(fig, width="stretch", theme=None)


def render_table(
    df: pd.DataFrame,
    theme_name: str,
    formatters: Optional[Dict[str, Callable[[Any], str]]] = None,
    height: Optional[int] = None,
) -> None:
    """Renders a clean, HTML-escaped, theme-synchronized table that works identically in Light and Dark mode."""
    if df is None or df.empty:
        st.info("No rows to display.")
        return

    fmt_map = formatters or {}
    numeric_cols = {
        c for c in df.columns
        if pd.api.types.is_numeric_dtype(df[c]) or c in fmt_map
    }
    headers = "".join(
        f'<th class="{"sp-num" if col in numeric_cols else ""}">{html_escape(str(col))}</th>'
        for col in df.columns
    )
    rows_html = []
    for _, row in df.iterrows():
        cells = []
        for col in df.columns:
            val = row[col]
            if col in fmt_map and pd.notna(val):
                text = fmt_map[col](val)
            elif pd.isna(val):
                text = "—"
            else:
                text = str(val)
            cls = ' class="sp-num"' if col in numeric_cols else ""
            cells.append(f"<td{cls}>{html_escape(text)}</td>")
        rows_html.append(f"<tr>{''.join(cells)}</tr>")

    max_h = f"max-height:{height}px;" if height else ""
    html = (
        f'<div class="sp-table-wrap" style="{max_h}">'
        f'<table class="sp-table"><thead><tr>{headers}</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_kpi_card(
    title: str,
    value: str,
    delta: Optional[float] = None,
    suffix: str = "%",
    subtext: str = "vs prior period",
    higher_is_better: bool = True,
) -> None:
    delta_html = f'<div class="kpi-delta delta-flat">{subtext}</div>'
    if delta is not None:
        if delta == 0:
            cls, arrow, sign = "delta-flat", "•", ""
        else:
            is_good = (delta > 0 and higher_is_better) or (delta < 0 and not higher_is_better)
            cls = "delta-pos" if is_good else "delta-neg"
            arrow = "▲" if delta > 0 else "▼"
            sign = "+" if delta > 0 else ""
        delta_html = f'<div class="kpi-delta {cls}">{arrow} {sign}{delta:.1f}{suffix} <span style="font-weight:400; opacity:0.78;">{subtext}</span></div>'

    st.markdown(
        f'<div class="kpi-card"><div class="kpi-title">{title}</div><div class="kpi-value">{value}</div>{delta_html}</div>',
        unsafe_allow_html=True,
    )


def render_segmented(label: str, options: list, default: str, key: str, label_visibility: str = "visible") -> str:
    """Wrapper around st.segmented_control that preserves a non-empty active selection."""
    val = st.segmented_control(label, options=options, default=default, key=key, label_visibility=label_visibility)
    return val if val in options else default


def _load_icon_svg(size: int = 34) -> str:
    """Reads assets/icon.svg and scales its width/height cleanly."""
    if ICON_PATH.exists():
        svg = ICON_PATH.read_text(encoding="utf-8")
        return svg.replace('width="64" height="64"', f'width="{size}" height="{size}"')
    return ""


def render_sidebar_nav() -> Tuple[pd.DataFrame, str, str, str]:
    """Renders professional SaaS left navigation rail + compact data source popover + appearance switch."""
    if "theme_mode" not in st.session_state:
        ctx_theme = getattr(getattr(st.context, "theme", None), "type", None)
        st.session_state["theme_mode"] = "Dark" if ctx_theme == "dark" else "Light"
    theme_name = st.session_state["theme_mode"]
    inject_styles(theme_name)

    if "nav_section" not in st.session_state:
        st.session_state["nav_section"] = NAV_ITEMS[0]["id"]

    def _select_nav(nav_id: str) -> None:
        st.session_state["nav_section"] = nav_id

    brand_svg = _load_icon_svg(36)

    with st.sidebar:
        st.markdown(
            f'<div class="brand-box">{brand_svg}'
            '<div><div class="brand-title">SalesPulse</div>'
            '<div class="brand-sub">Retail Sales Analytics</div></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="nav-heading">Workspace</div>', unsafe_allow_html=True)

        current_nav = st.session_state["nav_section"]
        for item in NAV_ITEMS:
            is_active = current_nav == item["id"]
            st.button(
                item["label"],
                icon=item["icon"],
                type="primary" if is_active else "tertiary",
                width="stretch",
                key=f"nav_btn_{item['id']}",
                on_click=_select_nav,
                args=(item["id"],),
            )

        st.markdown("---")
        source_label = "Built-in Retail Dataset"
        with st.popover("Data Source", icon=":material/folder_open:", width="stretch"):
            uploaded = st.file_uploader(
                "Upload your CSV or Excel file",
                type=["csv", "xlsx", "xls"],
                help="Supports standard sales columns (Order Date, Sales/Net Sales, Profit, Category, Region, etc.).",
            )
            if uploaded is not None:
                try:
                    full_df = analytics.load_sales_data(uploaded)
                    source_label = uploaded.name
                    st.success(f"Active: {uploaded.name} ({len(full_df):,} rows)")
                except Exception as exc:
                    st.error(f"Could not read file: {exc}")
                    full_df = get_default_data()
            else:
                full_df = get_default_data()
                d_start = full_df["order_date"].min().strftime("%Y-%m")
                d_end = full_df["order_date"].max().strftime("%Y-%m")
                st.caption(f"Currently using built-in dataset (`{len(full_df):,}` rows, `{d_start}` to `{d_end}`).")

            if SAMPLE_UPLOAD_PATH.exists():
                st.download_button(
                    label="Download Sample Fake CSV (1,500 rows)",
                    icon=":material/download:",
                    data=SAMPLE_UPLOAD_PATH.read_bytes(),
                    file_name="sample_upload_sales.csv",
                    mime="text/csv",
                    width="stretch",
                    key="dl_sample_upload_csv",
                )

        theme_choice = st.segmented_control(
            "Appearance",
            options=["Light", "Dark"],
            default=theme_name,
            width="stretch",
            key="theme_mode_ctrl",
        )
        if theme_choice in ("Light", "Dark") and theme_choice != theme_name:
            st.session_state["theme_mode"] = theme_choice
            st.rerun()

    return full_df, theme_name, st.session_state["nav_section"], source_label


def render_top_filter_bar(full_df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
    """
    Renders a clean horizontal Power-BI style filter strip above the KPIs.
    Multiselects default to empty (= All included) with clean placeholders so there are zero chip stacks.
    """
    if full_df.empty:
        return full_df, "half"

    presets = analytics.get_period_presets(full_df)
    regions = sorted(full_df["region"].unique().tolist())
    categories = sorted(full_df["category"].unique().tolist())
    segments = sorted(full_df["segment"].unique().tolist())
    min_d = full_df["order_date"].min().date()
    max_d = full_df["order_date"].max().date()

    def reset_filters() -> None:
        st.session_state["filter_period"] = "All Time"
        st.session_state["filter_custom_dates"] = (min_d, max_d)
        st.session_state["filter_regions"] = []
        st.session_state["filter_categories"] = []
        st.session_state["filter_segments"] = []
        st.session_state["kpi_compare_mode"] = "half"

    sig = (len(full_df), str(min_d), str(max_d), tuple(regions), tuple(categories), tuple(segments))
    if st.session_state.get("dataset_sig") != sig:
        st.session_state["dataset_sig"] = sig
        reset_filters()

    compare_options = {
        "half": "Half-Split",
        "mom": "Monthly MoM",
        "yoy": "Annual YoY",
    }

    c_per, c_reg, c_cat, c_seg, c_cmp, c_rst = st.columns([1.85, 2.0, 2.35, 2.1, 1.9, 1.35])
    with c_per:
        period = st.selectbox("Timeframe", options=presets, key="filter_period")
    with c_reg:
        sel_reg = st.multiselect("Region", options=regions, placeholder="All Regions", key="filter_regions")
    with c_cat:
        sel_cat = st.multiselect("Category", options=categories, placeholder="All Categories", key="filter_categories")
    with c_seg:
        sel_seg = st.multiselect("Segment", options=segments, placeholder="All Segments", key="filter_segments")
    with c_cmp:
        compare_mode = st.selectbox(
            "Compare",
            options=list(compare_options.keys()),
            format_func=lambda k: compare_options[k],
            key="kpi_compare_mode",
        )
    with c_rst:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", on_click=reset_filters, width="stretch")

    if period == "Custom Range":
        d_val = st.date_input("Custom Date Window", min_value=min_d, max_value=max_d, key="filter_custom_dates")
        if isinstance(d_val, tuple) and len(d_val) == 2:
            start_d, end_d = d_val
        else:
            start_d, end_d = min_d, max_d
    else:
        start_d, end_d = analytics.resolve_date_range(full_df, period)

    eff_reg = sel_reg if sel_reg else regions
    eff_cat = sel_cat if sel_cat else categories
    eff_seg = sel_seg if sel_seg else segments

    mask = (
        (full_df["order_date"].dt.date >= start_d)
        & (full_df["order_date"].dt.date <= end_d)
        & (full_df["region"].isin(eff_reg))
        & (full_df["category"].isin(eff_cat))
        & (full_df["segment"].isin(eff_seg))
    )
    filtered_df = full_df[mask].copy()
    return filtered_df, compare_mode


def render_overview_view(df: pd.DataFrame, theme_name: str) -> None:
    monthly = analytics.compute_monthly_trends(df)
    cat_stats = analytics.compute_product_and_pareto_stats(df)["categories"]

    col_left, col_right = st.columns([7, 5])
    with col_left:
        st.subheader("Monthly Revenue, Profit & Trend Forecast")
        horizon_choice = render_segmented(
            "Trend Projection",
            ["History Only", "+3 Months", "+6 Months"],
            default="History Only",
            key="forecast_horizon_ctrl",
            label_visibility="collapsed",
        )
        horizon = {"History Only": 0, "+3 Months": 3, "+6 Months": 6}[horizon_choice]

        complete_m = monthly[~monthly["is_partial"]]
        partial_m = monthly[monthly["is_partial"]]

        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=complete_m["year_month"],
                y=complete_m["revenue"],
                name="Complete Month Revenue",
                marker_color=PRIMARY,
                opacity=0.85,
                customdata=complete_m["mom_growth_pct"],
                hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<br>MoM: %{customdata:+.1f}%<extra></extra>",
            )
        )
        if not partial_m.empty:
            fig.add_trace(
                go.Bar(
                    x=partial_m["year_month"],
                    y=partial_m["revenue"],
                    name="Partial Boundary Month",
                    marker_color=SLATE,
                    opacity=0.65,
                    hovertemplate="<b>%{x} (Partial Month)</b><br>Revenue: $%{y:,.2f}<extra></extra>",
                )
            )
        fig.add_trace(
            go.Scatter(
                x=complete_m["year_month"],
                y=complete_m["profit"],
                name="Net Profit ($)",
                mode="lines+markers",
                line=dict(color=TEAL, width=3),
                hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
            )
        )

        fc_res: Dict[str, Any] = {}
        if horizon > 0:
            fc_res = analytics.compute_forecast_with_validation(monthly, horizon=horizon)
            if fc_res["status"] == "success":
                fc = fc_res["forecast"]
                fig.add_trace(
                    go.Scatter(x=fc["year_month"], y=fc["upper_bound"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
                )
                fig.add_trace(
                    go.Scatter(
                        x=fc["year_month"],
                        y=fc["lower_bound"],
                        mode="lines",
                        line=dict(width=0),
                        fill="tonexty",
                        fillcolor="rgba(245, 158, 11, 0.16)",
                        name="Projection Band",
                        hoverinfo="skip",
                    )
                )
                fig.add_trace(
                    go.Scatter(
                        x=fc["year_month"],
                        y=fc["forecast"],
                        name=f"{horizon}M Forecast",
                        mode="lines+markers",
                        line=dict(color=AMBER, width=3, dash="dash"),
                        marker=dict(symbol="diamond", size=7),
                        hovertemplate="<b>%{x} (Forecast)</b><br>Projected: $%{y:,.2f}<extra></extra>",
                    )
                )

        layout = chart_layout(theme_name, height=390)
        layout["yaxis"]["tickprefix"] = "$"
        layout["barmode"] = "overlay"
        fig.update_layout(layout)
        render_chart(fig)

        if not partial_m.empty:
            st.caption(f"Note: {', '.join(partial_m['year_month'].tolist())} has incomplete calendar days and is excluded from MoM growth and forecast training.")

        if horizon > 0:
            if fc_res.get("status") == "success":
                m = fc_res.get("metrics", {})
                proj_total = float(fc_res["forecast"]["forecast"].sum())
                if m:
                    st.info(
                        f"**Model**: {fc_res['model_name']} on `{fc_res['complete_months']}` complete months | "
                        f"**{horizon}M Projected Sales**: `${proj_total:,.0f}` | "
                        f"**{m['holdout_months']}M Holdout Accuracy**: MAPE `{m['mape_pct']:.2f}%`, MAE `${m['mae']:,.0f}`"
                    )
                else:
                    st.info(f"**Model**: {fc_res['model_name']} | **{horizon}M Projected Sales**: `${proj_total:,.0f}` (need >= 9 complete months for holdout accuracy).")
            else:
                st.warning(fc_res.get("message", "Unable to compute forecast."))

    with col_right:
        st.subheader("Category Mix")
        fig_donut = px.pie(
            cat_stats,
            names="category",
            values="revenue",
            hole=0.55,
            color="category",
            color_discrete_map=CATEGORY_COLORS,
        )
        fig_donut.update_traces(
            textposition="inside",
            textinfo="label+percent",
            textfont=dict(color="#FFFFFF"),
            hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
        )
        fig_donut.update_layout(chart_layout(theme_name, height=260, show_legend=False))
        render_chart(fig_donut, theme_name)

        render_table(
            cat_stats.rename(columns={"category": "Category", "revenue": "Revenue", "profit": "Profit", "orders": "Orders", "margin_pct": "Margin %"}),
            theme_name,
            formatters={
                "Revenue": lambda v: f"${v:,.0f}",
                "Profit": lambda v: f"${v:,.0f}",
                "Orders": lambda v: f"{int(v):,}",
                "Margin %": lambda v: f"{v:.1f}%",
            },
        )

    st.markdown("---")
    st.subheader("Customer Segment Mix")
    seg_stats = analytics.compute_category_segment_analysis(df)["segments"]
    if not seg_stats.empty:
        c_seg_chart, c_seg_tbl = st.columns([7, 5])
        with c_seg_chart:
            fig_seg = px.bar(
                seg_stats,
                x="segment",
                y=["revenue", "profit"],
                barmode="group",
                color_discrete_sequence=[PRIMARY, TEAL],
            )
            ls = chart_layout(theme_name, height=270)
            ls["yaxis"]["tickprefix"] = "$"
            ls["yaxis"]["title"] = "Amount ($)"
            ls["xaxis"]["title"] = ""
            fig_seg.update_layout(ls)
            render_chart(fig_seg, theme_name)
        with c_seg_tbl:
            render_table(
                seg_stats[["segment", "revenue", "profit", "margin_pct", "aov", "revenue_share_pct"]]
                .rename(columns={"segment": "Segment", "revenue": "Revenue", "profit": "Profit", "margin_pct": "Margin %", "aov": "AOV", "revenue_share_pct": "Share %"}),
                theme_name,
                formatters={
                    "Revenue": lambda v: f"${v:,.0f}",
                    "Profit": lambda v: f"${v:,.0f}",
                    "Margin %": lambda v: f"{v:.1f}%",
                    "AOV": lambda v: f"${v:,.2f}",
                    "Share %": lambda v: f"{v:.1f}%",
                },
            )


def render_category_segment_view(df: pd.DataFrame, theme_name: str) -> None:
    cs = analytics.compute_category_segment_analysis(df)
    cat_stats = analytics.compute_product_and_pareto_stats(df)["categories"]
    seg_stats = cs["segments"]
    matrix = cs["matrix"]

    if cat_stats.empty or seg_stats.empty:
        st.info("Insufficient category/segment data for this filter selection.")
        return

    top_cat = cat_stats.sort_values("revenue", ascending=False).iloc[0]
    best_margin_cat = cat_stats.sort_values("margin_pct", ascending=False).iloc[0]
    top_seg = seg_stats.sort_values("revenue", ascending=False).iloc[0]
    top_aov_seg = seg_stats.sort_values("aov", ascending=False).iloc[0]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Top Revenue Category", str(top_cat["category"]), subtext=f"${top_cat['revenue']:,.0f} ({top_cat['margin_pct']:.1f}% margin)")
    with k2:
        render_kpi_card("Best Margin Category", str(best_margin_cat["category"]), subtext=f"{best_margin_cat['margin_pct']:.1f}% margin (${best_margin_cat['profit']:,.0f})")
    with k3:
        render_kpi_card("Top Revenue Segment", str(top_seg["segment"]), subtext=f"${top_seg['revenue']:,.0f} ({top_seg['revenue_share_pct']:.1f}% share)")
    with k4:
        render_kpi_card("Highest AOV Segment", str(top_aov_seg["segment"]), subtext=f"${top_aov_seg['aov']:,.2f} average order value")

    col_heat, col_seg = st.columns([6, 6])
    with col_heat:
        st.subheader("Category × Segment Matrix")
        heat_metric = render_segmented(
            "Matrix Metric",
            ["Revenue ($)", "Profit Margin (%)"],
            default="Revenue ($)",
            key="cat_seg_heat_metric",
            label_visibility="collapsed",
        )
        piv = cs["pivot_revenue"] if heat_metric == "Revenue ($)" else cs["pivot_margin"]
        fmt = ",.0f" if heat_metric == "Revenue ($)" else ".1f"
        scale = "Blues" if heat_metric == "Revenue ($)" else "RdBu"
        fig_heat = px.imshow(
            piv,
            labels=dict(x="Customer Segment", y="Product Category", color=heat_metric),
            color_continuous_scale=scale,
            text_auto=fmt,
            aspect="auto",
        )
        fig_heat.update_layout(chart_layout(theme_name, height=370, show_legend=False))
        render_chart(fig_heat, theme_name)

    with col_seg:
        st.subheader("Segment Revenue & Margin Comparison")
        seg_labels = seg_stats.apply(
            lambda r: f"${r['revenue']/1e6:.2f}M ({r['margin_pct']:.1f}%)" if r["revenue"] >= 1e6 else f"${r['revenue']:,.0f} ({r['margin_pct']:.1f}%)",
            axis=1,
        )
        fig_seg = px.bar(
            seg_stats,
            x="revenue",
            y="segment",
            orientation="h",
            color="segment",
            color_discrete_map=SEGMENT_COLORS,
            text=seg_labels,
            category_orders={"segment": seg_stats["segment"].tolist()[::-1]},
        )
        fig_seg.update_traces(textposition="outside", cliponaxis=False, textfont=dict(color=THEMES[theme_name]["text"]))
        ls = chart_layout(theme_name, height=405, show_legend=False)
        ls["xaxis"]["title"] = "Net Revenue ($)"
        ls["xaxis"]["tickprefix"] = "$"
        ls["yaxis"]["title"] = ""
        ls["margin"]["r"] = 95
        fig_seg.update_layout(ls)
        render_chart(fig_seg, theme_name)

    col_cm, col_sm = st.columns([6, 6])
    with col_cm:
        st.subheader("Monthly Revenue by Category")
        fig_cm = px.line(
            cs["category_monthly"],
            x="year_month",
            y="net_sales",
            color="category",
            color_discrete_map=CATEGORY_COLORS,
            markers=True,
        )
        lcm = chart_layout(theme_name, height=350)
        lcm["yaxis"]["title"] = "Revenue ($)"
        lcm["yaxis"]["tickprefix"] = "$"
        lcm["xaxis"]["title"] = ""
        fig_cm.update_layout(lcm)
        render_chart(fig_cm, theme_name)

    with col_sm:
        st.subheader("Monthly Revenue by Customer Segment")
        fig_sm = px.line(
            cs["segment_monthly"],
            x="year_month",
            y="net_sales",
            color="segment",
            color_discrete_map=SEGMENT_COLORS,
            markers=True,
        )
        lsm = chart_layout(theme_name, height=350)
        lsm["yaxis"]["title"] = "Revenue ($)"
        lsm["yaxis"]["tickprefix"] = "$"
        lsm["xaxis"]["title"] = ""
        fig_sm.update_layout(lsm)
        render_chart(fig_sm, theme_name)

    st.subheader("Category × Segment Detailed Breakdown")
    render_table(
        matrix.rename(columns={"category": "Category", "segment": "Segment", "revenue": "Revenue", "profit": "Profit", "margin_pct": "Margin %", "orders": "Orders", "units": "Units", "aov": "AOV"}),
        theme_name,
        formatters={
            "Revenue": lambda v: f"${v:,.2f}",
            "Profit": lambda v: f"${v:,.2f}",
            "Margin %": lambda v: f"{v:.1f}%",
            "Orders": lambda v: f"{int(v):,}",
            "Units": lambda v: f"{int(v):,}",
            "AOV": lambda v: f"${v:,.2f}",
        },
        height=340,
    )


def render_products_view(df: pd.DataFrame, theme_name: str) -> None:
    stats = analytics.compute_product_and_pareto_stats(df, top_n=10)
    disc_cat = stats["discount_by_category"]
    subcats = stats["sub_categories"]
    products = stats["products"]
    top_p = stats["top_products"]
    bot_p = stats["bottom_products"]

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("80/20 Pareto Concentration", f"{stats['pareto_count']} / {stats['total_products']} SKUs", subtext=f"{stats['pareto_pct']:.1f}% of catalog drives 80% sales")
    with k2:
        prof_skus = int((products["profit"] > 0).sum()) if not products.empty else 0
        render_kpi_card("Profitable Products", f"{prof_skus} / {stats['total_products']}", subtext="positive net profit")
    with k3:
        loss_skus = int((products["profit"] < 0).sum()) if not products.empty else 0
        render_kpi_card("Loss-Making Products", f"{loss_skus}", subtext="negative cumulative profit")

    col_tree, col_disc = st.columns([6, 6])
    with col_tree:
        st.subheader("Catalog Revenue & Margin Treemap")
        pos_prods = products[products["revenue"] > 0]
        if not pos_prods.empty:
            fig_tree = px.treemap(
                pos_prods,
                path=[px.Constant("All Catalog"), "category", "sub_category", "product"],
                values="revenue",
                color="margin_pct",
                color_continuous_scale="RdBu",
                color_continuous_midpoint=15.0,
            )
            fig_tree.update_traces(hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.2f}<br>Margin: %{color:.1f}%<extra></extra>")
            fig_tree.update_layout(chart_layout(theme_name, height=370, show_legend=False))
            render_chart(fig_tree)
        else:
            st.info("No positive-revenue products available for treemap.")

    with col_disc:
        st.subheader("Discount Margin Erosion by Category")
        fig_disc = px.bar(
            disc_cat,
            x="discount_tier",
            y="margin_pct",
            color="category",
            barmode="group",
            color_discrete_map=CATEGORY_COLORS,
            text=disc_cat["margin_pct"].apply(lambda v: f"{v:.0f}%" if pd.notna(v) else ""),
        )
        fig_disc.add_hline(y=0, line_dash="dash", line_color=RED)
        fig_disc.update_traces(textposition="outside", cliponaxis=False, textfont=dict(color=THEMES[theme_name]["text"]))
        ld = chart_layout(theme_name, height=370)
        ld["xaxis"]["title"] = "Discount Tier"
        ld["yaxis"]["title"] = "Profit Margin (%)"
        fig_disc.update_layout(ld)
        render_chart(fig_disc, theme_name)

    col_pareto, col_sub = st.columns([6, 6])
    with col_pareto:
        st.subheader("Pareto 80/20 Curve (Top 20 Products)")
        p20 = products.head(20)
        fig_par = go.Figure()
        fig_par.add_trace(go.Bar(x=p20["product"], y=p20["revenue"], name="Revenue ($)", marker_color=PRIMARY, opacity=0.85))
        fig_par.add_trace(
            go.Scatter(x=p20["product"], y=p20["cum_revenue_pct"], name="Cumulative %", yaxis="y2", mode="lines+markers", line=dict(color=AMBER, width=2.5))
        )
        t_cur = THEMES[theme_name]
        lp = chart_layout(theme_name, height=360)
        lp["yaxis"]["title"] = "Revenue ($)"
        lp["yaxis"]["tickprefix"] = "$"
        lp["yaxis2"] = dict(
            title="Cumulative %",
            overlaying="y",
            side="right",
            range=[0, 105],
            ticksuffix="%",
            showgrid=False,
            color=t_cur["text"],
            tickfont=dict(color=t_cur["muted"]),
            title_font=dict(color=t_cur["text"]),
        )
        lp["xaxis"]["tickangle"] = -35
        fig_par.update_layout(lp)
        render_chart(fig_par, theme_name)

    with col_sub:
        st.subheader("Sub-Category Performance Matrix")
        render_table(
            subcats.rename(
                columns={"category": "Category", "sub_category": "Sub-Category", "orders": "Orders", "units": "Units", "revenue": "Revenue", "profit": "Profit", "avg_discount_pct": "Avg Disc %", "margin_pct": "Margin %"}
            ),
            theme_name,
            formatters={
                "Orders": lambda v: f"{int(v):,}",
                "Units": lambda v: f"{int(v):,}",
                "Revenue": lambda v: f"${v:,.0f}",
                "Profit": lambda v: f"${v:,.0f}",
                "Avg Disc %": lambda v: f"{v:.1f}%",
                "Margin %": lambda v: f"{v:.1f}%",
            },
            height=360,
        )

    c_top, c_bot = st.columns(2)
    with c_top:
        st.subheader("Top 10 Most Profitable Products")
        fig_t = px.bar(top_p, x="profit", y="product", orientation="h", color="category", color_discrete_map=CATEGORY_COLORS, category_orders={"product": top_p["product"].tolist()[::-1]})
        lt = chart_layout(theme_name, height=370)
        lt["xaxis"]["title"] = "Net Profit ($)"
        lt["xaxis"]["tickprefix"] = "$"
        lt["yaxis"]["title"] = ""
        fig_t.update_layout(lt)
        render_chart(fig_t)

    with c_bot:
        st.subheader("Bottom 10 Products by Profit")
        fig_b = px.bar(bot_p, x="profit", y="product", orientation="h", color="profit", color_continuous_scale=[RED, AMBER, GREEN], color_continuous_midpoint=0.0, category_orders={"product": bot_p["product"].tolist()[::-1]})
        lb = chart_layout(theme_name, height=370, show_legend=False)
        lb["xaxis"]["title"] = "Net Profit / Loss ($)"
        lb["xaxis"]["tickprefix"] = "$"
        lb["yaxis"]["title"] = ""
        fig_b.update_layout(lb)
        fig_b.update_coloraxes(showscale=False)
        render_chart(fig_b)


def render_customers_view(df: pd.DataFrame, theme_name: str) -> None:
    cust_stats = analytics.compute_customer_rfm(df, top_n=15)
    rfm = cust_stats["rfm"]
    rfm_summary = cust_stats["rfm_summary"]
    segments = cust_stats["segments"]
    nr_df = cust_stats["new_vs_repeat"]

    champs = int((rfm["rfm_persona"] == "Champions").sum()) if not rfm.empty else 0
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Unique Customers", f"{len(rfm):,}", subtext="active in selection")
    with k2:
        render_kpi_card("Repeat Purchase Rate", f"{cust_stats['repeat_rate_pct']:.1f}%", subtext="customers with 2+ orders")
    with k3:
        render_kpi_card("Champions (RFM)", f"{champs:,}", subtext="top recent frequent spenders")
    with k4:
        render_kpi_card("At-Risk Revenue Pool", f"${cust_stats['at_risk_revenue']:,.0f}", subtext=f"{cust_stats['at_risk_customers']:,} high-value inactive users")

    col_rfm, col_nr = st.columns([6, 6])
    with col_rfm:
        st.subheader("RFM Behavioral Segments")
        fig_rfm = px.bar(
            rfm_summary,
            x="revenue",
            y="rfm_persona",
            orientation="h",
            color="rfm_persona",
            text=rfm_summary["customers"].apply(lambda n: f"{n:,} customers"),
            category_orders={"rfm_persona": rfm_summary["rfm_persona"].tolist()[::-1]},
        )
        fig_rfm.update_traces(textposition="outside", cliponaxis=False, textfont=dict(color=THEMES[theme_name]["text"]))
        lr = chart_layout(theme_name, height=360, show_legend=False)
        lr["xaxis"]["title"] = "Lifetime Revenue ($)"
        lr["xaxis"]["tickprefix"] = "$"
        lr["yaxis"]["title"] = ""
        lr["margin"]["r"] = 95
        fig_rfm.update_layout(lr)
        render_chart(fig_rfm, theme_name)

    with col_nr:
        st.subheader("New vs. Repeat Customer Revenue")
        fig_nr = px.bar(
            nr_df,
            x="year_month",
            y="net_sales",
            color="customer_type",
            barmode="stack",
            color_discrete_map={"New Customer": TEAL, "Repeat Customer": PRIMARY},
        )
        lnr = chart_layout(theme_name, height=360)
        lnr["yaxis"]["title"] = "Net Sales ($)"
        lnr["yaxis"]["tickprefix"] = "$"
        lnr["xaxis"]["title"] = ""
        fig_nr.update_layout(lnr)
        render_chart(fig_nr, theme_name)

    col_seg, col_cust = st.columns([5, 7])
    with col_seg:
        st.subheader("Customer Segment Summary")
        render_table(
            segments.rename(columns={"segment": "Segment", "revenue": "Revenue", "profit": "Profit", "orders": "Orders", "customers": "Customers", "aov": "AOV", "margin_pct": "Margin %"}),
            theme_name,
            formatters={
                "Revenue": lambda v: f"${v:,.0f}",
                "Profit": lambda v: f"${v:,.0f}",
                "Orders": lambda v: f"{int(v):,}",
                "Customers": lambda v: f"{int(v):,}",
                "AOV": lambda v: f"${v:,.2f}",
                "Margin %": lambda v: f"{v:.1f}%",
            },
        )

    with col_cust:
        st.subheader("Top Customers by RFM Persona")
        persona_opts = ["All"] + sorted(rfm["rfm_persona"].unique().tolist()) if not rfm.empty else ["All"]
        chosen_persona = st.selectbox("Filter by RFM Persona", options=persona_opts, index=0)
        cust_view = rfm if chosen_persona == "All" else rfm[rfm["rfm_persona"] == chosen_persona]
        cust_view = cust_view.sort_values("revenue", ascending=False).head(15)[[
            "customer_id", "customer_name", "segment", "rfm_persona", "orders", "revenue", "profit", "margin_pct", "recency_days"
        ]]
        render_table(
            cust_view.rename(
                columns={"customer_id": "ID", "customer_name": "Name", "segment": "Segment", "rfm_persona": "RFM", "orders": "Orders", "revenue": "Spend", "profit": "Profit", "margin_pct": "Margin %", "recency_days": "Inactive Days"}
            ),
            theme_name,
            formatters={
                "Orders": lambda v: f"{int(v):,}",
                "Spend": lambda v: f"${v:,.2f}",
                "Profit": lambda v: f"${v:,.2f}",
                "Margin %": lambda v: f"{v:.1f}%",
                "Inactive Days": lambda v: f"{int(v):,}",
            },
            height=300,
        )


def render_geography_view(df: pd.DataFrame, theme_name: str) -> None:
    geo = analytics.compute_geography_stats(df)
    regions = geo["regions"]
    states = geo["states"]
    us_states = states.dropna(subset=["state_code"])

    col_map, col_reg = st.columns([7, 5])
    with col_map:
        if not us_states.empty:
            st.subheader("US State Performance Map")
            metric_choice = render_segmented(
                "Map Metric",
                ["Revenue ($)", "Profit ($)", "Profit Margin (%)"],
                default="Revenue ($)",
                key="geo_map_metric",
                label_visibility="collapsed",
            )
            col_key = {"Revenue ($)": "revenue", "Profit ($)": "profit", "Profit Margin (%)": "margin_pct"}[metric_choice]
            scale = {"Revenue ($)": "Blues", "Profit ($)": "Tealgrn", "Profit Margin (%)": "RdBu"}[metric_choice]
            fig_map = px.choropleth(
                us_states,
                locations="state_code",
                locationmode="USA-states",
                scope="usa",
                color=col_key,
                color_continuous_scale=scale,
                hover_name="state",
                hover_data={"state_code": False, "revenue": ":$,.0f", "profit": ":$,.0f", "margin_pct": ":.1f%", "orders": ":,"},
            )
            t_cur = THEMES[theme_name]
            lm = chart_layout(theme_name, height=370, show_legend=False)
            lm["geo"] = dict(
                bgcolor="rgba(0,0,0,0)",
                lakecolor=t_cur["bg"],
                landcolor=t_cur["card_bg"],
                subunitcolor=t_cur["border"],
                scope="usa",
            )
            fig_map.update_layout(lm)
            render_chart(fig_map, theme_name)
        else:
            st.subheader("Top Locations by Revenue")
            fig_st = px.bar(states.head(15), x="state", y="revenue", color="margin_pct", color_continuous_scale="Blues")
            ls = chart_layout(theme_name, height=370, show_legend=False)
            ls["yaxis"]["tickprefix"] = "$"
            fig_st.update_layout(ls)
            render_chart(fig_st, theme_name)

    with col_reg:
        st.subheader("Regional Revenue vs Profit")
        fig_reg = go.Figure()
        fig_reg.add_trace(go.Bar(x=regions["region"], y=regions["revenue"], name="Revenue", marker_color=PRIMARY))
        fig_reg.add_trace(go.Bar(x=regions["region"], y=regions["profit"], name="Profit", marker_color=TEAL))
        lr = chart_layout(theme_name, height=370)
        lr["barmode"] = "group"
        lr["yaxis"]["tickprefix"] = "$"
        fig_reg.update_layout(lr)
        render_chart(fig_reg, theme_name)

    st.markdown("---")
    col_tbl, col_city = st.columns([6, 6])
    with col_tbl:
        st.subheader("State Leaderboard")
        render_table(
            states[["state", "region", "orders", "revenue", "profit", "margin_pct", "avg_discount_pct"]]
            .rename(columns={"state": "State", "region": "Region", "orders": "Orders", "revenue": "Revenue", "profit": "Profit", "margin_pct": "Margin %", "avg_discount_pct": "Avg Disc %"}),
            theme_name,
            formatters={
                "Orders": lambda v: f"{int(v):,}",
                "Revenue": lambda v: f"${v:,.0f}",
                "Profit": lambda v: f"${v:,.0f}",
                "Margin %": lambda v: f"{v:.1f}%",
                "Avg Disc %": lambda v: f"{v:.1f}%",
            },
            height=300,
        )

    with col_city:
        st.subheader("City Drill-Down")
        avail_states = sorted(df["state"].unique().tolist())
        chosen_state = st.selectbox("Select State", options=avail_states, index=0)
        city_df = (
            df[df["state"] == chosen_state]
            .groupby("city")
            .agg(revenue=("net_sales", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
            .reset_index()
            .sort_values("revenue", ascending=False)
        )
        city_df["margin_pct"] = (city_df["profit"] / city_df["revenue"] * 100.0).where(city_df["revenue"] > 0, 0.0).round(1)
        render_table(
            city_df.rename(columns={"city": "City", "revenue": "Revenue", "profit": "Profit", "orders": "Orders", "margin_pct": "Margin %"}),
            theme_name,
            formatters={
                "Revenue": lambda v: f"${v:,.0f}",
                "Profit": lambda v: f"${v:,.0f}",
                "Orders": lambda v: f"{int(v):,}",
                "Margin %": lambda v: f"{v:.1f}%",
            },
            height=240,
        )


def render_insights_and_simulator_view(df: pd.DataFrame, theme_name: str) -> None:
    st.subheader("Automated Business Insights")
    insights = analytics.generate_key_insights(df)
    border_colors = {"danger": RED, "warning": AMBER, "success": GREEN, "info": PRIMARY}
    accent = THEMES[theme_name]["accent_text"]
    for item in insights:
        color = border_colors.get(item["level"], PRIMARY)
        st.markdown(
            f"""
            <div class="insight-box" style="border-left-color: {color};">
                <div style="font-size:0.75rem; font-weight:700; text-transform:uppercase; color:{color}; letter-spacing:0.04em;">{item['tag']}</div>
                <div style="font-size:1.03rem; font-weight:700; margin:4px 0;">{item['title']}</div>
                <div style="font-size:0.88rem; opacity:0.9; margin-bottom:6px;">{item['summary']}</div>
                <div style="font-size:0.84rem; font-weight:600; color:{accent};">Recommended action: {item['action']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.subheader("Weekly Sales Anomaly Monitor (Z-Score >= 2.0)")
    anom_df = analytics.detect_weekly_anomalies(df, z_threshold=2.0)
    if not anom_df.empty and "expected_sales" in anom_df.columns:
        flagged = anom_df[anom_df["is_anomaly"]]
        fig_a = go.Figure()
        fig_a.add_trace(go.Scatter(x=anom_df["week_str"], y=anom_df["expected_sales"], name="8W Rolling Baseline", line=dict(color=SLATE, dash="dot")))
        fig_a.add_trace(go.Scatter(x=anom_df["week_str"], y=anom_df["sales"], name="Weekly Sales", line=dict(color=PRIMARY, width=2.2)))
        if not flagged.empty:
            fig_a.add_trace(
                go.Scatter(
                    x=flagged["week_str"],
                    y=flagged["sales"],
                    mode="markers",
                    name="Anomaly",
                    marker=dict(color=RED, size=9, line=dict(color="#FFFFFF", width=1.5)),
                    text=flagged["anomaly_type"],
                    hovertemplate="<b>%{x} (%{text})</b><br>Sales: $%{y:,.2f}<extra></extra>",
                )
            )
        la = chart_layout(theme_name, height=300)
        la["yaxis"]["tickprefix"] = "$"
        fig_a.update_layout(la)
        render_chart(fig_a)
    else:
        st.info("Need at least 8 complete weeks to compute rolling weekly anomaly detection.")

    st.markdown("---")
    st.subheader("Commercial 'What-If' Simulator (Exact Implied-Cost Baseline)")
    st.caption("Uses each transaction's actual historical unit cost so neutral levers match your baseline down to $0.")

    def _reset_sim() -> None:
        st.session_state["sim_cap"] = 60.0
        st.session_state["sim_shift"] = 0.0
        st.session_state["sim_price"] = 0.0
        st.session_state["sim_vol"] = 0.0

    c_sl1, c_sl2, c_sl3, c_sl4, c_btn = st.columns([3, 3, 3, 3, 1.5])
    with c_sl1:
        cap_pct = st.slider("Max Discount Cap (%)", 10.0, 60.0, 60.0, 2.0, key="sim_cap")
    with c_sl2:
        shift_pts = st.slider("Discount Shift (% pts)", -10.0, 10.0, 0.0, 0.5, key="sim_shift")
    with c_sl3:
        price_pct = st.slider("Base Price Change (%)", -20.0, 20.0, 0.0, 0.5, key="sim_price")
    with c_sl4:
        vol_pct = st.slider("Volume Change (%)", -30.0, 30.0, 0.0, 0.5, key="sim_vol")
    with c_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        st.button("Reset", on_click=_reset_sim, width="stretch")

    sim = analytics.simulate_commercial_scenario(
        df,
        max_discount_cap_pct=cap_pct,
        discount_shift_pts=shift_pts,
        price_change_pct=price_pct,
        volume_change_pct=vol_pct,
    )

    s1, s2, s3 = st.columns(3)
    rev_pct = (sim["delta_revenue"] / sim["base_revenue"] * 100.0) if sim["base_revenue"] else 0.0
    prof_pct = (sim["delta_profit"] / abs(sim["base_profit"]) * 100.0) if sim["base_profit"] else 0.0
    with s1:
        render_kpi_card("Simulated Revenue", f"${sim['sim_revenue']:,.0f}", delta=rev_pct, subtext=f"${sim['delta_revenue']:+,.0f} vs baseline")
    with s2:
        render_kpi_card("Simulated Profit", f"${sim['sim_profit']:,.0f}", delta=prof_pct, subtext=f"${sim['delta_profit']:+,.0f} vs baseline")
    with s3:
        render_kpi_card("Simulated Margin", f"{sim['sim_margin_pct']:.1f}%", delta=sim["delta_margin_pts"], suffix=" pts", subtext=f"baseline {sim['base_margin_pct']:.1f}%")

    cat_tbl = sim["by_category"]
    render_table(
        cat_tbl.rename(
            columns={"category": "Category", "base_revenue": "Baseline Rev", "sim_revenue": "Simulated Rev", "base_profit": "Baseline Profit", "sim_profit": "Simulated Profit", "profit_delta": "Profit Delta", "sim_margin_pct": "Sim Margin %"}
        ),
        theme_name,
        formatters={
            "Baseline Rev": lambda v: f"${v:,.0f}",
            "Simulated Rev": lambda v: f"${v:,.0f}",
            "Baseline Profit": lambda v: f"${v:,.0f}",
            "Simulated Profit": lambda v: f"${v:,.0f}",
            "Profit Delta": lambda v: f"${v:+,.0f}",
            "Sim Margin %": lambda v: f"{v:.1f}%",
        },
    )


def render_data_view(df: pd.DataFrame, theme_name: str) -> None:
    st.subheader("Data Health & Multi-View Export")
    health = analytics.compute_data_health(df)
    h1, h2, h3, h4 = st.columns(4)
    with h1:
        render_kpi_card("Filtered Line Items", f"{health['rows']:,}", subtext=f"{health['unique_orders']:,} unique orders")
    with h2:
        render_kpi_card("Active Date Span", f"{health['date_start']}", subtext=f"through {health['date_end']}")
    with h3:
        render_kpi_card("Loss-Making Lines", f"{health['loss_making_rows']:,}", subtext=f"{health['loss_making_pct']:.1f}% of line items")
    with h4:
        render_kpi_card("Average Discount", f"{health['avg_discount_pct']:.1f}%", subtext="across filtered items")

    if health.get("partial_months"):
        st.info(f"Partial boundary month(s) detected: **{', '.join(health['partial_months'])}** (excluded from MoM % and forecast training).")

    search = st.text_input("Search by Order ID, Product, Customer, or City", placeholder="e.g. iPhone, Los Angeles, ORD-10001")
    view_df = df.copy()
    if search.strip():
        q = search.strip()
        cols = [c for c in ["order_id", "product", "customer_name", "city", "state", "sub_category"] if c in view_df.columns]
        mask = pd.Series(False, index=view_df.index)
        for col in cols:
            mask |= view_df[col].astype(str).str.contains(q, case=False, na=False)
        view_df = view_df[mask]

    st.caption(f"Showing first {min(200, len(view_df)):,} of {len(view_df):,} matching transactions in preview (full {len(view_df):,} rows available for CSV download).")
    display_cols = [c for c in ["order_id", "order_date", "customer_name", "segment", "region", "state", "city", "category", "sub_category", "product", "quantity", "discount", "net_sales", "profit"] if c in view_df.columns]
    preview = view_df[display_cols].head(200).copy()
    preview["order_date"] = preview["order_date"].dt.strftime("%Y-%m-%d")
    render_table(
        preview,
        theme_name,
        formatters={
            "quantity": lambda v: f"{int(v):,}",
            "discount": lambda v: f"{v*100:.0f}%",
            "net_sales": lambda v: f"${v:,.2f}",
            "profit": lambda v: f"${v:,.2f}",
        },
        height=360,
    )

    st.markdown("---")
    export_choice = st.selectbox(
        "Select Export Dataset",
        ["Filtered Transactions", "Product & Pareto Summary", "Customer RFM Segments", "Monthly Trends"],
    )
    if export_choice == "Filtered Transactions":
        export_df, prefix = view_df, "filtered_transactions"
    elif export_choice == "Product & Pareto Summary":
        export_df, prefix = analytics.compute_product_and_pareto_stats(df)["products"], "product_pareto_summary"
    elif export_choice == "Customer RFM Segments":
        export_df, prefix = analytics.compute_customer_rfm(df)["rfm"], "customer_rfm_segments"
    else:
        export_df, prefix = analytics.compute_monthly_trends(df), "monthly_trends"

    st.download_button(
        label=f"Download {export_choice} CSV ({len(export_df):,} rows)",
        icon=":material/download:",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{prefix}_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        width="stretch",
    )


def render_navbar(
    view_title: str,
    theme_name: str,
    source_label: str,
    filtered_df: pd.DataFrame,
    full_df: pd.DataFrame,
) -> str:
    """Builds the HTML string for the top SaaS navigation/status bar."""
    icon_svg = _load_icon_svg(30)
    total_n = len(full_df)
    filt_n = len(filtered_df)
    if not filtered_df.empty:
        d_span = f"{filtered_df['order_date'].min().strftime('%Y-%m-%d')} → {filtered_df['order_date'].max().strftime('%Y-%m-%d')}"
    elif not full_df.empty:
        d_span = f"{full_df['order_date'].min().strftime('%Y-%m-%d')} → {full_df['order_date'].max().strftime('%Y-%m-%d')}"
    else:
        d_span = "No dates"

    return (
        f'<div class="sp-navbar">'
        f'  <div class="sp-nav-left">'
        f'    {icon_svg}'
        f'    <div>'
        f'      <div class="sp-nav-brand">SalesPulse</div>'
        f'      <div class="sp-nav-sub">Retail Sales Analytics Dashboard</div>'
        f'    </div>'
        f'    <div class="sp-nav-divider"></div>'
        f'    <span class="sp-view-pill">{html_escape(view_title)}</span>'
        f'  </div>'
        f'  <div class="sp-nav-right">'
        f'    <span class="sp-chip">Window: <b>{html_escape(d_span)}</b></span>'
        f'    <span class="sp-chip">Rows: <b>{filt_n:,} / {total_n:,}</b></span>'
        f'    <span class="sp-chip">Source: <b>{html_escape(source_label)}</b></span>'
        f'    <span class="sp-chip">Theme: <b>{html_escape(theme_name)}</b></span>'
        f'  </div>'
        f'</div>'
    )


def render_footer(filtered_df: pd.DataFrame) -> None:
    """Renders a balanced, theme-aware workspace footer."""
    mini_svg = _load_icon_svg(18)
    cats = int(filtered_df["category"].nunique()) if not filtered_df.empty else 0
    segs = int(filtered_df["segment"].nunique()) if not filtered_df.empty else 0
    regs = int(filtered_df["region"].nunique()) if not filtered_df.empty else 0
    st.markdown(
        f'<div class="sp-footer">'
        f'  <div class="sp-footer-left">'
        f'    {mini_svg}'
        f'    <span><b>SalesPulse</b> · Retail Sales Analytics Dashboard</span>'
        f'    <span>· Python, Pandas, NumPy, Plotly & Streamlit</span>'
        f'  </div>'
        f'  <div>Active Scope: <b>{cats}</b> Categories · <b>{segs}</b> Segments · <b>{regs}</b> Regions</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    full_df, theme_name, active_view, source_label = render_sidebar_nav()
    nav_lookup = {item["id"]: item["label"] for item in NAV_ITEMS}
    view_title = nav_lookup.get(active_view, "Sales Analytics")

    navbar_slot = st.empty()
    filtered_df, compare_mode = render_top_filter_bar(full_df)
    navbar_slot.markdown(
        render_navbar(view_title, theme_name, source_label, filtered_df, full_df),
        unsafe_allow_html=True,
    )

    with st.sidebar:
        pct = round((len(filtered_df) / len(full_df)) * 100.0, 1) if len(full_df) > 0 else 0.0
        st.caption(f"Showing **{len(filtered_df):,}** / **{len(full_df):,}** records ({pct}%)")

    if filtered_df.empty:
        st.warning("No records match your current filters. Adjust the filters above or click **Reset**.")
        render_footer(filtered_df)
        st.stop()

    kpis = analytics.compute_kpis(filtered_df, compare_mode=compare_mode)
    deltas = kpis.get("deltas", {})
    sub = kpis["comparison_label"] if deltas else (kpis.get("comparison_note") or "comparison unavailable")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card("Total Revenue", f"${kpis['total_revenue']:,.0f}", delta=deltas.get("revenue_pct"), subtext=sub)
    with c2:
        render_kpi_card("Net Profit", f"${kpis['total_profit']:,.0f}", delta=deltas.get("profit_pct"), subtext=sub)
    with c3:
        render_kpi_card("Profit Margin", f"{kpis['profit_margin_pct']:.1f}%", delta=deltas.get("margin_pts"), suffix=" pts", subtext=sub)
    with c4:
        render_kpi_card("Total Orders", f"{kpis['total_orders']:,}", delta=deltas.get("orders_pct"), subtext=sub)
    with c5:
        render_kpi_card("Avg Order Value", f"${kpis['average_order_value']:,.2f}", delta=deltas.get("aov_pct"), subtext=sub)

    if kpis.get("comparison_note"):
        st.caption(f"{kpis['comparison_note']}")

    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

    if active_view == "overview":
        render_overview_view(filtered_df, theme_name)
    elif active_view == "cat_seg":
        render_category_segment_view(filtered_df, theme_name)
    elif active_view == "products":
        render_products_view(filtered_df, theme_name)
    elif active_view == "customers":
        render_customers_view(filtered_df, theme_name)
    elif active_view == "geography":
        render_geography_view(filtered_df, theme_name)
    elif active_view == "insights":
        render_insights_and_simulator_view(filtered_df, theme_name)
    else:
        render_data_view(filtered_df, theme_name)

    render_footer(filtered_df)


if __name__ == "__main__":
    main()
