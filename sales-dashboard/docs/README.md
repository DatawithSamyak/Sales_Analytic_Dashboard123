# Nexus Retail Sales Intelligence Platform 📈

An enterprise-grade, production-ready retail analytics and business intelligence platform built for data analysts and commercial leadership. The platform transforms over 50,000 multi-year omni-channel retail transaction records into high-impact descriptive, diagnostic, predictive, and prescriptive strategic intelligence.

---

## 🌟 Key Features

- **Kimball Dimensional Star Schema (SQLite)**: High-speed relational data warehouse with foreign keys, compound indexes, and pre-computed analytical views supporting sub-second query performance.
- **16 Advanced SQL Portfolio Queries**: Production SQL demonstrating Common Table Expressions (CTEs), window functions (`LAG`, `ROW_NUMBER`, `DENSE_RANK`), cumulative running totals, Year-over-Year (YoY) and Month-over-Month (MoM) growth rates, customer retention cohorts, and Pareto 80/20 analysis.
- **Comprehensive Analytics Engine**:
  - **Executive KPIs**: Top-line revenue, profit, margin, order velocity, Average Order Value (AOV), and customer pool metrics with period-over-period delta comparisons and sparkline trends.
  - **RFM Customer Segmentation**: 5-quintile scoring classifying customers into Champions, Loyal, Potential Loyalists, At Risk, Can't Lose Them, and Lost, accompanied by Customer Lifetime Value (CLV) proxy modeling.
  - **Cohort Retention Matrix**: Longitudinal monthly customer retention tracking from Month 0 to Month 12+.
  - **Predictive Demand Forecasting**: 6-Month forward Holt-Winters Exponential Smoothing model with 95% confidence bands and out-of-sample holdout validation (MAPE, RMSE, MAE).
  - **Market Basket Mining (Apriori)**: Association rule mining with Support, Confidence, Lift, Leverage, and Conviction metrics plus an interactive "Frequently Bought Together" recommendation explorer.
  - **Statistical Anomaly Detection**: Dual-technique (Z-Score and IQR) time-series monitoring flagging demand surges and sales drop-offs.
  - **What-If Commercial Simulator**: Dynamic sliders testing discount thresholds, base price adjustments, and volume elasticity with live baseline vs. simulated waterfall projections.
  - **Automated Narrative Insights & Governance**: Machine-generated executive alert cards identifying discount margin erosion (e.g., Furniture discounts > 20% causing severe losses) and an end-to-end data cleaning audit log.
- **Multipage Streamlit Architecture**:
  - Global sidebar filters (Date range, Region, Category, Customer Segment) persisted across all pages via `st.session_state` with a one-click **Reset All Filters** button.
  - One-click CSV and image export on all pages.
  - Dark/Light mode theme toggle.
  - Graceful empty-filter state handling preventing application crashes.
  - Modern Power BI / Stripe design system with 12px rounded cards, soft drop shadows, and the Inter font family.

---

## 📁 Project Structure

```
sales-dashboard/
├── app/
│   ├── Home.py                      # Main landing page & platform telemetry
│   └── pages/
│       ├── 1_Executive_Overview.py  # KPI cards, dual-axis trendlines, category mix
│       ├── 2_Product_Performance.py # Treemap, profit vs. discount elasticity, rankings
│       ├── 3_Customer_Analytics.py   # RFM personas, CLV modeling, cohort heatmap
│       ├── 4_Geographic_View.py     # US state choropleth, territorial drill-down
│       ├── 5_Sales_Forecasting.py   # Holt-Winters 6-month forecast & holdout MAPE
│       ├── 6_Market_Basket.py       # Apriori association rules & bundle explorer
│       ├── 7_Insights_and_Alerts.py # Rule-based insights & weekly anomaly detection
│       ├── 8_What_If_Simulator.py   # Scenario sensitivity sliders & margin waterfalls
│       └── 9_Data_Quality.py        # Cleaning audit log, profiling & schema inspector
├── assets/
│   ├── logo.svg                     # Vector brand logo
│   └── style.css                    # Modern CSS design system (Inter, rounded cards)
├── data/
│   ├── raw/
│   │   └── raw_retail_sales.csv     # Ingested 50k+ multi-year raw transaction data
│   └── processed/
│       ├── cleaned_retail_sales.csv # Cleaned & normalized transactional dataset
│       ├── cleaning_log.json        # Comprehensive machine audit trail
│       ├── cleaning_log.csv         # Metric-by-metric cleaning summary table
│       └── retail_sales.db          # SQLite Star Schema warehouse
├── docs/
│   ├── README.md                    # Setup, instructions & feature documentation
│   └── REPORT.md                    # Academic-style research & business report
├── notebooks/
│   ├── 01_cleaning.ipynb            # Jupyter notebook documenting data cleansing
│   └── 02_eda.ipynb                 # Jupyter notebook conducting exploratory data analysis
├── sql/
│   ├── schema.sql                   # Star schema DDL with foreign keys & indexes
│   └── analysis_queries.sql         # 16 advanced analytical SQL queries
├── src/
│   ├── basket.py                    # Market basket analysis & recommendation engine
│   ├── data_cleaning.py             # Production data cleaning pipeline
│   ├── db.py                        # Database connection & dimensional ETL loader
│   ├── forecasting.py               # Time-series forecasting & anomaly detection
│   ├── generate_dataset.py          # Realistic synthetic retail dataset generator
│   ├── insights.py                  # Automated executive insights & recommendations
│   ├── kpis.py                      # Executive KPI metrics & MoM/YoY calculations
│   ├── rfm.py                       # RFM segmentation & cohort retention matrices
│   └── ui_components.py             # Shared UI cards, filters, and Plotly templates
├── tests/
│   └── test_analytics.py            # Pytest test suite (12 comprehensive unit tests)
└── requirements.txt                 # Pinned dependencies
```

---

## 🚀 Setup & Execution Guide

### Prerequisites
- Python 3.11 or Python 3.13 installed.
- Recommended OS: Windows, macOS, or Linux.

### 1. Create Virtual Environment & Install Dependencies
Open a terminal in the `sales-dashboard/` root directory:

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (Command Prompt):
.venv\Scripts\activate.bat
# macOS / Linux:
source .venv/bin/activate

# Install required dependencies
pip install -r requirements.txt
```

### 2. Generate Dataset & Run Data Pipeline (Phase 1)
If starting fresh or rebuilding the data pipeline:

```bash
# 1. Generate realistic 50,000-order retail dataset
python src/generate_dataset.py

# 2. Execute production data cleaning pipeline (saves log & cleaned CSV)
python src/data_cleaning.py

# 3. Initialize SQLite database & populate Kimball Star Schema
python src/db.py
```

### 3. Run Automated Unit Tests
Verify that all analytics modules (KPIs, RFM, forecasting, market basket, anomaly detection) pass unit tests:

```bash
pytest tests/ -v
```

### 4. Launch the Streamlit Intelligence Dashboard
Launch the multipage interactive dashboard:

```bash
streamlit run app/Home.py
```

The application will open automatically in your browser at `http://localhost:8501`.

---

## 🖥️ Dashboard Page Highlights & Visualizations

| Page | Key Capabilities | Core Visuals |
|---|---|---|
| **1. Executive Overview** | High-level commercial velocity, period comparisons | 6 Metric Cards, Dual-Axis Revenue/Profit Trend, Category Donut, Top 10 Products Bar |
| **2. Product Performance** | Catalog hierarchy, margin elasticity, loss identification | Interactive Treemap, Profit vs. Discount Scatter (Breakeven line), Top/Bottom 10 Ranking |
| **3. Customer Analytics** | Customer lifecycle segmentation, CLV, retention cohorts | RFM Personas Bar, Recency vs. Monetary Scatter, Monthly Cohort Heatmap, VIP Customers Table |
| **4. Geographic View** | Territorial penetration, state-level margin health | US State Choropleth Map, Regional Revenue/Profit Comparison, City Drill-Down Selector |
| **5. Sales Forecasting** | Predictive revenue demand, statistical risk bounds | 6-Month Holt-Winters Forecast with 95% Confidence Band, Holdout Actual vs. Predicted Bar, MAPE/RMSE/MAE Metrics |
| **6. Market Basket** | Cross-sell affinity mining, bundle recommendations | Support vs. Confidence Scatter (sized by Lift), Association Rules Table, "Frequently Bought Together" Explorer |
| **7. Insights & Alerts** | Automated narrative warnings, statistical anomaly detection | Rule-Based Executive Alert Cards, Weekly Sales Anomaly Chart (Z-Score/IQR flags), Strategic Actions Schedule |
| **8. What-If Simulator** | Commercial sensitivity scenario modeling | Discount Shift, Price Adjustment, and Volume Elasticity Sliders, Baseline vs. Simulated Waterfalls |
| **9. Data Quality** | Data governance, audit trail, dimensional schema profile | Cleaning Action Logs, Pre/Post Row Metrics, Missing Value Health Profile, Star Schema Table Inspector |

---

## 🎨 UI/UX Design System
- **Color Palette**:
  - Primary Deep Blue: `#2563EB`
  - Accent Teal: `#14B8A6`
  - Semantic Positive (Green): `#10B981`
  - Semantic Negative (Red): `#EF4444`
  - Semantic Warning (Amber): `#F59E0B`
  - Neutral Backgrounds: `#F8FAFC` (Light) / `#0F172A` (Dark)
- **Typography**: Inter (Google Fonts), clean hierarchical sizing with high-contrast text tokens.
- **Card Styling**: 12px border radius, subtle drop shadows (`0 4px 6px -1px rgba(0,0,0,0.05)`), generous padding and whitespace.
- **Plotly Integration**: Unified custom template responsive to dark/light theme switching with interactive hover tooltips and formatted currency axes.

---

## 📄 License & Credits
Built for Academic Data Analytics Projects and Enterprise Business Intelligence showcases. Free for educational and analytical deployment.
