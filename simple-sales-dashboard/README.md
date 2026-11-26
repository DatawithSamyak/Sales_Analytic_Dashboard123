<p align="left">
  <img src="assets/logo.svg" alt="SalesPulse — Retail Sales Analytics" width="320" />
</p>

# SalesPulse — Retail Sales Analytics Dashboard

A clean, practical, portfolio-ready **Sales Analytics Dashboard** built with **Python**, **Pandas**, **NumPy**, **Plotly**, and **Streamlit**. Designed for a Data Analytics workflow—combining descriptive KPIs, Category × Segment analysis, Pareto 80/20 concentration, discount margin analysis, RFM customer segmentation, demand forecasting, anomaly detection, and commercial "What-If" scenario planning.

---

## Key Business Findings (Built-In Dataset: `61,980` Line Items, `2023-01-01` – `2025-10-02`)

- **Top-Line Performance**: Generated `$42,568,248.84` in net revenue and `$7,631,064.83` in net profit (`17.93%` blended margin) across `55,436` orders and `3,499` customers (`$767.88` AOV; `+20.2%` revenue growth in the second calendar half vs. the first).
- **5-Category Mix vs. Margin**:
  - **Technology**: `$24.01M` (`56.4%` share, `17.4%` margin)
  - **Furniture**: `$11.44M` (`26.9%` share, `6.2%` margin — lowest margin due to deep discounting + freight overhead)
  - **Appliances**: `$3.49M` (`8.2%` share, `26.4%` margin)
  - **Software & Services**: `$2.70M` (`6.4%` share, `59.6%` margin — highest margin driver)
  - **Office Supplies**: `$920.5K` (`2.2%` share, `22.1%` margin)
- **5-Segment Value Ladder**: **Consumer** leads volume (`$16.30M`, `38.3%` share, `14.9%` margin), followed by **Corporate** (`$7.74M`, `18.8%` margin), **Small Business** (`$7.15M`, `19.3%` margin), **Enterprise** (`$7.02M`, highest `$861.15` AOV and highest `22.9%` margin), and **Home Office** (`$4.36M`, `17.4%` margin).
- **Discount Erosion & Recovery Opportunity**: Transactions discounted at `>= 20%` caused `$1,296,791.40` in cumulative losses across `8,253` line items. Simulating a `15%` maximum discount cap in the What-If Simulator lifts projected profit by `+$2,314,898.37` and increases overall margin to `22.16%` (at constant volume).
- **Pareto 80/20 Concentration**: `26` out of `67` SKUs (`38.8%` of the catalog) generate `80%` of total revenue (`64` profitable SKUs vs. `3` net loss-making SKUs).
- **Regional, Seasonal & Forecast Performance**: **South** leads revenue (`$11.34M`); **December** averages `+43.6%` above a typical complete month. A pure-NumPy Trend + Seasonal Index model trained on `33` complete months achieves `4.63%` MAPE (`$67,517` MAE) on 3-month holdout validation and projects `$5,834,284` over the next 3 months. `959` `At Risk` customers hold `$13,568,510` in historical spend.

---

## Dashboard Views & Capabilities

- **Top Navbar, Sidebar & Footer**: Branded top navbar (`SalesPulse · Retail Sales Analytics Dashboard`) with live Date Window, Filtered Rows, Source, and Theme telemetry chips; clean left workspace rail with Material-icon navigation across 7 views, a compact **Data Source** popover, and **Light / Dark** toggle; horizontal filter strip (`Timeframe`, `Region`, `Category`, `Segment`, `Compare`, `Reset`); and a balanced workspace footer.
- **1. Overview & Forecast**: Complete vs. partial boundary month separation (`2025-10` excluded from MoM growth and forecast training), Category Mix & Customer Segment Mix summaries, and `+3M` / `+6M` Trend + Seasonal forecast with 3-month holdout accuracy metrics.
- **2. Category & Segment**: Interactive **Category × Segment Heatmap** (switchable between Revenue `$` and Profit Margin `%`), Segment Revenue & Margin bars, monthly Category and Segment multi-line trajectories, and a detailed Category × Segment breakdown table.
- **3. Products & Margins**: 80/20 Pareto KPIs & curve, interactive Catalog Treemap (`Category → Sub-Category → Product`), Discount Margin Erosion grouped by category, Sub-Category matrix, and Top/Bottom 10 profit rankings.
- **4. Customers & RFM**: Safe percentile-rank RFM segmentation (`Champions`, `Loyal`, `Potential`, `At Risk`, `Hibernating`—with single-order buyers constrained to `f_score = 1`), Repeat Purchase Rate, New vs. Repeat monthly revenue, and RFM-filterable Top 15 customers.
- **5. Geography**: US State Choropleth (`Revenue`, `Profit`, or `Margin %`, with automatic bar fallback for non-US uploads), Regional Revenue vs. Profit bars, State Leaderboard, and State → City drill-down.
- **6. Insights & Simulator**: Dynamic data-driven executive alerts, Weekly Sales Anomaly Monitor (`|Z-Score| >= 2.0`), and an **Exact Implied-Cost What-If Simulator** (Max Discount Cap, Discount Shift, Price %, Volume %).
- **7. Data & Export**: Live Data Health summary, instant search across orders/products/customers/cities, and CSV downloads for Filtered Transactions, Product/Pareto Summary, Customer RFM Segments, and Monthly Trends.

---

## Metric & Methodology Reference

| Metric / Method | Definition |
|---|---|
| **Profit Margin (%)** | `SUM(profit) / SUM(net_sales) * 100` |
| **Average Order Value (AOV)** | `SUM(net_sales) / COUNT(DISTINCT order_id)` |
| **Period Deltas** | `Half-Split` (equal calendar-day halves), `Monthly MoM` (latest 2 complete months), `Annual YoY` (last 12 vs. prior 12 complete months) |
| **Partial Month Guard** | Automatically flags incomplete leading/trailing boundary months (e.g., `2025-10` covering only 2 days) and excludes them from MoM % and forecast training |
| **Forecasting** | Linear OLS trend + multiplicative monthly seasonal factors (`>= 12` complete months); requires `>= 6` complete months to run and `>= 9` for 3-month holdout MAPE/MAE |
| **What-If Baseline Cost** | Uses each transaction's exact implied historical unit cost (`net_sales - profit`) so neutral levers guarantee `$0` baseline variance |

---

## Project Structure

```text
simple-sales-dashboard/
├── .streamlit/
│   └── config.toml        # Clean Light-theme defaults
├── assets/
│   ├── icon.svg           # Vector app icon mark (64x64)
│   └── logo.svg           # Full SalesPulse project logo badge
├── app.py                 # Streamlit UI, sidebar navigation, top filter bar & 7 views
├── analytics.py           # Data normalization, KPIs, Category/Segment, Pareto, RFM, forecast & simulator
├── data/
│   └── sales_data.csv     # 61,980 cleaned retail transactions (5 categories, 5 segments)
├── tests/
│   └── test_analytics.py  # 10 unit tests (unittest / pytest compatible)
└── requirements.txt       # Minimal dependencies (pandas, numpy, streamlit, plotly, openpyxl)
```

---

## Quick Start

```powershell
cd simple-sales-dashboard
pip install -r requirements.txt
python -m streamlit run app.py
```

## Run Tests

```powershell
python -m unittest discover -s tests -v
```

---

## Resume / Viva Talking Points

- Built a modular retail BI dashboard in **Python (`Pandas`, `NumPy`, `Plotly`, `Streamlit`)** analyzing `61,980` transactions (`$42.57M` revenue) across `5` categories and `5` customer segments with custom CSV/Excel upload support.
- Implemented **Category × Segment cross-tab heatmaps**, **calendar-equal period splits**, **partial boundary month detection**, **safe quantile-free RFM ranking**, and an **exact implied-cost What-If simulator** backed by `10` automated unit tests.
- Identified `$1.30M` in discount-driven losses (`>= 20%` discount tier), demonstrated `59.6%` margin strength in Software & Services vs. `6.2%` in Furniture, and validated a seasonal demand forecast achieving **`4.63%` 3-month holdout MAPE**.
