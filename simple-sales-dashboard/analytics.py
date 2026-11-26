"""
analytics.py
Moderate-depth, loophole-free analytics engine for the Sales Analytics Dashboard.
Uses only pandas and numpy (no heavy ML dependencies required).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "sales_data.csv"

US_STATE_CODES: Dict[str, str] = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY",
}

COLUMN_ALIASES: Dict[str, str] = {
    "order id": "order_id",
    "order_id": "order_id",
    "order date": "order_date",
    "order_date": "order_date",
    "customer id": "customer_id",
    "customer_id": "customer_id",
    "customer name": "customer_name",
    "customer_name": "customer_name",
    "segment": "segment",
    "product": "product",
    "product name": "product",
    "product_name": "product",
    "category": "category",
    "sub-category": "sub_category",
    "sub category": "sub_category",
    "sub_category": "sub_category",
    "region": "region",
    "state": "state",
    "city": "city",
    "quantity": "quantity",
    "unit price": "unit_price",
    "unit_price": "unit_price",
    "discount": "discount",
    "sales": "net_sales",
    "net sales": "net_sales",
    "net_sales": "net_sales",
    "cost": "cost",
    "profit": "profit",
}

DISCOUNT_BINS = [-0.01, 0.001, 0.15, 0.25, 0.40, 1.01]
DISCOUNT_LABELS = ["0% (Full Price)", "1% - 15%", "16% - 25%", "26% - 40%", "41%+"]


def safe_margin_pct(profit: float, revenue: float) -> float:
    """Computes profit margin percentage safely without division by zero."""
    return round((profit / revenue) * 100.0, 2) if revenue else 0.0


def normalize_sales_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Standardizes column names, types, discount scales, and derived metrics."""
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    rename_map: Dict[Any, str] = {}
    for col in df.columns:
        key = str(col).strip().lower()
        if key in COLUMN_ALIASES and COLUMN_ALIASES[key] not in rename_map.values():
            rename_map[col] = COLUMN_ALIASES[key]
    df = df.rename(columns=rename_map)

    if "order_date" not in df.columns or "net_sales" not in df.columns:
        raise ValueError("Dataset must include 'order_date' and 'net_sales' (or 'Sales') columns.")

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date"]).copy()
    if df.empty:
        return pd.DataFrame()

    for num_col, default in [("net_sales", 0.0), ("quantity", 1.0), ("discount", 0.0), ("unit_price", 0.0)]:
        if num_col not in df.columns:
            df[num_col] = default
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(default)

    # Normalize percentage-style discounts (e.g. 15 -> 0.15)
    if (df["discount"] > 1.0).any():
        df["discount"] = np.where(df["discount"] > 1.0, df["discount"] / 100.0, df["discount"])
    df["discount"] = df["discount"].clip(0.0, 1.0)

    # Profit derivation fallback if only Cost is provided
    if "profit" not in df.columns:
        if "cost" in df.columns:
            cost_series = pd.to_numeric(df["cost"], errors="coerce").fillna(0.0)
            df["profit"] = (df["net_sales"] - cost_series).round(2)
        else:
            df["profit"] = 0.0
    else:
        df["profit"] = pd.to_numeric(df["profit"], errors="coerce").fillna(0.0)

    if "order_id" not in df.columns:
        df["order_id"] = [f"ORD-{i + 1}" for i in range(len(df))]
    if "customer_id" not in df.columns:
        df["customer_id"] = df["customer_name"] if "customer_name" in df.columns else "CUST-UNKNOWN"
    if "customer_name" not in df.columns:
        df["customer_name"] = df["customer_id"].astype(str)

    for text_col, fallback in [
        ("category", "General"),
        ("sub_category", "General"),
        ("product", "Unnamed Product"),
        ("region", "All Regions"),
        ("state", "Unknown"),
        ("city", "Unknown"),
        ("segment", "Consumer"),
    ]:
        if text_col not in df.columns:
            df[text_col] = fallback
        df[text_col] = df[text_col].fillna(fallback).astype(str).str.strip().replace("", fallback)

    df["profit_margin"] = np.where(df["net_sales"] > 0, df["profit"] / df["net_sales"], 0.0)
    return df.reset_index(drop=True)


def load_sales_data(source: Union[Path, str, Any] = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Loads sales records from a CSV or Excel file path or Streamlit UploadedFile."""
    name = getattr(source, "name", str(source)).lower()
    if name.endswith((".xlsx", ".xls")):
        xl = pd.ExcelFile(source)
        sheet = "SalesData" if "SalesData" in xl.sheet_names else xl.sheet_names[0]
        raw_df = pd.read_excel(xl, sheet_name=sheet)
    else:
        raw_df = pd.read_csv(source)
    return normalize_sales_dataframe(raw_df)


def compute_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregates monthly revenue, profit, orders, margin %, and MoM growth.
    Flags incomplete leading/trailing boundary months and computes MoM strictly on complete months.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    temp = df.copy()
    temp["month_start"] = temp["order_date"].dt.to_period("M").dt.to_timestamp()
    temp["year_month"] = temp["month_start"].dt.strftime("%Y-%m")

    monthly = (
        temp.groupby(["month_start", "year_month"])
        .agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
            min_date=("order_date", "min"),
            max_date=("order_date", "max"),
        )
        .reset_index()
        .sort_values("month_start")
        .reset_index(drop=True)
    )

    days_in_month = monthly["month_start"].dt.days_in_month
    monthly["is_partial"] = False
    if len(monthly) >= 2:
        if int(monthly.loc[0, "min_date"].day) > max(5, int(days_in_month.iloc[0] * 0.25)):
            monthly.loc[0, "is_partial"] = True
        last_idx = len(monthly) - 1
        if int(monthly.loc[last_idx, "max_date"].day) < int(days_in_month.iloc[last_idx] * 0.80):
            monthly.loc[last_idx, "is_partial"] = True

    monthly["margin_pct"] = np.where(
        monthly["revenue"] > 0, (monthly["profit"] / monthly["revenue"] * 100.0).round(1), 0.0
    )

    monthly["mom_growth_pct"] = np.nan
    complete_mask = ~monthly["is_partial"]
    complete_rev = monthly.loc[complete_mask, "revenue"]
    prev_complete = complete_rev.shift(1)
    monthly.loc[complete_mask, "mom_growth_pct"] = np.where(
        prev_complete > 0, ((complete_rev - prev_complete) / prev_complete * 100.0).round(1), np.nan
    )
    return monthly


def _pct_delta(current: float, prior: float) -> Optional[float]:
    if prior == 0:
        return None
    return round(((current - prior) / abs(prior)) * 100.0, 1)


def _summarize_slice(df: pd.DataFrame) -> Dict[str, Any]:
    revenue = float(df["net_sales"].sum())
    profit = float(df["profit"].sum())
    orders = int(df["order_id"].nunique())
    customers = int(df["customer_id"].nunique())
    units = int(df["quantity"].sum())
    margin_pct = safe_margin_pct(profit, revenue)
    aov = round(revenue / orders, 2) if orders > 0 else 0.0
    avg_discount_pct = round(float(df["discount"].mean()) * 100.0, 2) if len(df) > 0 else 0.0
    return {
        "total_revenue": round(revenue, 2),
        "total_profit": round(profit, 2),
        "profit_margin_pct": margin_pct,
        "total_orders": orders,
        "total_customers": customers,
        "average_order_value": aov,
        "total_units": units,
        "avg_discount_pct": avg_discount_pct,
    }


def compute_kpis(df: pd.DataFrame, compare_mode: str = "half") -> Dict[str, Any]:
    """
    Computes executive KPIs and calendar-accurate period deltas.
    compare_mode:
      - 'half': Second calendar half vs first calendar half (equal days).
      - 'mom': Latest complete month vs prior complete month.
      - 'yoy': Trailing 12 complete months vs prior 12 complete months.
    """
    if df is None or df.empty:
        return {
            "total_revenue": 0.0,
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "total_customers": 0,
            "average_order_value": 0.0,
            "total_units": 0,
            "avg_discount_pct": 0.0,
            "deltas": {},
            "comparison_label": "",
            "comparison_note": "No data available.",
        }

    summary = _summarize_slice(df)
    prior_df = pd.DataFrame()
    current_df = pd.DataFrame()
    comparison_label = ""
    comparison_note = ""

    if compare_mode == "half":
        min_d = df["order_date"].min()
        max_d = df["order_date"].max()
        span_days = (max_d - min_d).days
        if span_days >= 1:
            mid_d = min_d + pd.Timedelta(days=span_days / 2.0)
            prior_df = df[df["order_date"] <= mid_d]
            current_df = df[df["order_date"] > mid_d]
            comparison_label = "2nd half vs 1st half (calendar)"
        else:
            comparison_note = "Need at least 2 days of data for half-period comparison."

    elif compare_mode in ("mom", "yoy"):
        monthly = compute_monthly_trends(df)
        complete = monthly[~monthly["is_partial"]].reset_index(drop=True)
        month_col = df["order_date"].dt.to_period("M").dt.to_timestamp()

        if compare_mode == "mom":
            if len(complete) >= 2:
                prev_m = complete["month_start"].iloc[-2]
                curr_m = complete["month_start"].iloc[-1]
                prior_df = df[month_col == prev_m]
                current_df = df[month_col == curr_m]
                comparison_label = f"{curr_m.strftime('%b %Y')} vs {prev_m.strftime('%b %Y')}"
            else:
                comparison_note = "Need at least 2 complete months for MoM comparison."
        else:
            if len(complete) >= 24:
                prior_months = set(complete["month_start"].iloc[-24:-12])
                curr_months = set(complete["month_start"].iloc[-12:])
                prior_df = df[month_col.isin(prior_months)]
                current_df = df[month_col.isin(curr_months)]
                comparison_label = "Last 12M vs Prior 12M"
            else:
                comparison_note = f"Need 24 complete months for trailing YoY comparison (currently {len(complete)})."

    deltas: Dict[str, Optional[float]] = {}
    if not prior_df.empty and not current_df.empty:
        prior_stats = _summarize_slice(prior_df)
        curr_stats = _summarize_slice(current_df)
        deltas = {
            "revenue_pct": _pct_delta(curr_stats["total_revenue"], prior_stats["total_revenue"]),
            "profit_pct": _pct_delta(curr_stats["total_profit"], prior_stats["total_profit"]),
            "margin_pts": round(curr_stats["profit_margin_pct"] - prior_stats["profit_margin_pct"], 1),
            "orders_pct": _pct_delta(curr_stats["total_orders"], prior_stats["total_orders"]),
            "aov_pct": _pct_delta(curr_stats["average_order_value"], prior_stats["average_order_value"]),
            "customers_pct": _pct_delta(curr_stats["total_customers"], prior_stats["total_customers"]),
        }

    summary["deltas"] = deltas
    summary["comparison_label"] = comparison_label
    summary["comparison_note"] = comparison_note
    return summary


def _fit_and_predict_series(series_df: pd.DataFrame, horizon: int) -> Tuple[pd.DataFrame, str]:
    """Fits OLS linear trend (+ multiplicative monthly seasonal factors if >=12 months) and forecasts ahead."""
    y = series_df["revenue"].to_numpy(dtype=float)
    x = np.arange(len(y), dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    trend = intercept + slope * x

    seasonal_factors: Dict[int, float] = {}
    model_name = "Linear Trend"
    if len(series_df) >= 12:
        model_name = "Trend + Seasonal Index"
        tmp = series_df.copy()
        tmp["month_num"] = tmp["month_start"].dt.month
        tmp["ratio"] = np.where(trend > 0, y / trend, 1.0)
        seasonal_factors = tmp.groupby("month_num")["ratio"].mean().to_dict()

    fitted = np.array([
        max((intercept + slope * i) * seasonal_factors.get(int(dt.month), 1.0), 0.0)
        for i, dt in enumerate(series_df["month_start"])
    ])
    resid_std = float(np.std(y - fitted)) if len(y) > 2 else float(np.mean(y) * 0.08)

    last_dt = series_df["month_start"].iloc[-1]
    rows = []
    for step in range(1, horizon + 1):
        fut_dt = last_dt + pd.DateOffset(months=step)
        idx = len(y) - 1 + step
        pred = max((intercept + slope * idx) * seasonal_factors.get(int(fut_dt.month), 1.0), 0.0)
        band = 1.5 * resid_std * np.sqrt(step)
        rows.append({
            "month_start": fut_dt,
            "year_month": fut_dt.strftime("%Y-%m"),
            "forecast": round(pred, 2),
            "lower_bound": round(max(pred - band, 0.0), 2),
            "upper_bound": round(pred + band, 2),
        })
    return pd.DataFrame(rows), model_name


def compute_forecast_with_validation(monthly_df: pd.DataFrame, horizon: int = 3) -> Dict[str, Any]:
    """
    Trains on complete calendar months only, runs 3-month out-of-sample holdout validation
    when >=9 complete months exist, and forecasts forward strictly after the last complete month.
    """
    if monthly_df is None or monthly_df.empty:
        return {"status": "insufficient", "message": "No monthly data available."}

    complete = monthly_df[~monthly_df["is_partial"]].sort_values("month_start").reset_index(drop=True)
    if len(complete) < 6:
        return {
            "status": "insufficient",
            "message": f"Only {len(complete)} complete month(s) selected. Select at least 6 complete months for trend forecasting.",
        }

    metrics: Dict[str, Any] = {}
    if len(complete) >= 9:
        holdout_n = 3
        train_df = complete.iloc[:-holdout_n].copy()
        test_df = complete.iloc[-holdout_n:].copy()
        val_pred_df, _ = _fit_and_predict_series(train_df, horizon=holdout_n)
        y_true = test_df["revenue"].to_numpy(dtype=float)
        y_hat = val_pred_df["forecast"].to_numpy(dtype=float)
        non_zero = y_true != 0
        mape = float(np.mean(np.abs((y_true[non_zero] - y_hat[non_zero]) / y_true[non_zero])) * 100.0) if non_zero.any() else 0.0
        mae = float(np.mean(np.abs(y_true - y_hat)))
        metrics = {"mape_pct": round(mape, 2), "mae": round(mae, 2), "holdout_months": holdout_n}

    forecast_df, model_name = _fit_and_predict_series(complete, horizon=horizon)
    return {
        "status": "success",
        "forecast": forecast_df,
        "metrics": metrics,
        "model_name": model_name,
        "complete_months": len(complete),
        "last_complete_month": complete["year_month"].iloc[-1],
    }


def detect_weekly_anomalies(df: pd.DataFrame, z_threshold: float = 2.0) -> pd.DataFrame:
    """Detects abnormal weekly sales surges or drops using an 8-week rolling Z-score."""
    if df is None or df.empty:
        return pd.DataFrame()

    temp = df.copy()
    ts = (
        temp.set_index("order_date")
        .resample("W")
        .agg(sales=("net_sales", "sum"), orders=("order_id", "nunique"))
        .reset_index()
    )
    if len(ts) >= 3 and temp["order_date"].max().weekday() < 5:
        ts = ts.iloc[:-1].copy()

    if len(ts) < 8:
        ts["is_anomaly"] = False
        ts["anomaly_type"] = "Normal"
        return ts

    rolling_mean = ts["sales"].rolling(window=8, min_periods=4).mean().fillna(ts["sales"].expanding().mean())
    rolling_std = ts["sales"].rolling(window=8, min_periods=4).std().fillna(ts["sales"].expanding().std()).replace(0, 1e-6)
    ts["expected_sales"] = rolling_mean.round(2)
    ts["z_score"] = ((ts["sales"] - rolling_mean) / rolling_std).round(2)
    ts["is_anomaly"] = ts["z_score"].abs() >= z_threshold
    ts["anomaly_type"] = np.where(
        ~ts["is_anomaly"],
        "Normal",
        np.where(ts["z_score"] > 0, "Surge", "Drop"),
    )
    ts["week_str"] = ts["order_date"].dt.strftime("%Y-%m-%d")
    return ts


def compute_product_and_pareto_stats(df: pd.DataFrame, top_n: int = 10) -> Dict[str, Any]:
    """Computes category mix, treemap hierarchy, sub-categories, Pareto 80/20, and discount-by-category matrix."""
    if df is None or df.empty:
        return {
            "categories": pd.DataFrame(),
            "sub_categories": pd.DataFrame(),
            "products": pd.DataFrame(),
            "top_products": pd.DataFrame(),
            "bottom_products": pd.DataFrame(),
            "discount_tiers": pd.DataFrame(),
            "discount_by_category": pd.DataFrame(),
            "pareto_count": 0,
            "pareto_pct": 0.0,
            "total_products": 0,
        }

    cats = (
        df.groupby("category")
        .agg(revenue=("net_sales", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    cats["margin_pct"] = np.where(cats["revenue"] > 0, (cats["profit"] / cats["revenue"] * 100.0).round(1), 0.0)

    subcats = (
        df.groupby(["category", "sub_category"])
        .agg(
            orders=("order_id", "nunique"),
            units=("quantity", "sum"),
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: round(s.mean() * 100.0, 1)),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    subcats["margin_pct"] = np.where(subcats["revenue"] > 0, (subcats["profit"] / subcats["revenue"] * 100.0).round(1), 0.0)

    prods = (
        df.groupby(["category", "sub_category", "product"])
        .agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            units=("quantity", "sum"),
            orders=("order_id", "nunique"),
            avg_discount_pct=("discount", lambda s: round(s.mean() * 100.0, 1)),
        )
        .reset_index()
    )
    prods["margin_pct"] = np.where(prods["revenue"] > 0, (prods["profit"] / prods["revenue"] * 100.0).round(1), 0.0)

    pareto_df = prods.sort_values("revenue", ascending=False).reset_index(drop=True)
    pos_total = float(pareto_df.loc[pareto_df["revenue"] > 0, "revenue"].sum())
    if pos_total > 0:
        pareto_df["cum_revenue_pct"] = (pareto_df["revenue"].clip(lower=0.0).cumsum() / pos_total * 100.0).round(1)
        idx_80 = pareto_df.index[pareto_df["cum_revenue_pct"] >= 80.0]
        pareto_count = int(idx_80[0]) + 1 if len(idx_80) > 0 else len(pareto_df)
    else:
        pareto_df["cum_revenue_pct"] = 0.0
        pareto_count = 0
    pareto_pct = round((pareto_count / len(pareto_df)) * 100.0, 1) if len(pareto_df) > 0 else 0.0

    top_products = prods.sort_values("profit", ascending=False).head(top_n)
    bottom_products = prods.sort_values("profit", ascending=True).head(top_n)

    disc_df = df.copy()
    disc_df["discount_tier"] = pd.cut(disc_df["discount"], bins=DISCOUNT_BINS, labels=DISCOUNT_LABELS)

    discount_tiers = (
        disc_df.groupby("discount_tier", observed=False)
        .agg(
            items=("order_id", "count"),
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            loss_items=("profit", lambda s: int((s < 0).sum())),
        )
        .reset_index()
    )
    discount_tiers["margin_pct"] = np.where(
        discount_tiers["revenue"] > 0, (discount_tiers["profit"] / discount_tiers["revenue"] * 100.0).round(1), 0.0
    )

    discount_by_category = (
        disc_df.groupby(["category", "discount_tier"], observed=False)
        .agg(revenue=("net_sales", "sum"), profit=("profit", "sum"), items=("order_id", "count"))
        .reset_index()
    )
    discount_by_category["margin_pct"] = np.where(
        discount_by_category["revenue"] > 0,
        (discount_by_category["profit"] / discount_by_category["revenue"] * 100.0).round(1),
        np.nan,
    )

    return {
        "categories": cats,
        "sub_categories": subcats,
        "products": pareto_df,
        "top_products": top_products,
        "bottom_products": bottom_products,
        "discount_tiers": discount_tiers,
        "discount_by_category": discount_by_category,
        "pareto_count": pareto_count,
        "pareto_pct": pareto_pct,
        "total_products": len(pareto_df),
    }


def _safe_quintile_rank(series: pd.Series, ascending: bool = True) -> pd.Series:
    """Maps a numeric series into 1..5 scores safely without qcut bin-edge crashes."""
    if series.nunique() <= 1:
        return pd.Series(3, index=series.index, dtype=int)
    pct = series.rank(method="average", ascending=ascending, pct=True)
    return np.clip(np.ceil(pct * 5.0), 1, 5).astype(int)


def compute_customer_rfm(df: pd.DataFrame, top_n: int = 15) -> Dict[str, Any]:
    """
    Computes safe RFM segmentation, repeat purchase rate, at-risk revenue exposure,
    and monthly new-vs-repeat customer revenue trends.
    """
    if df is None or df.empty:
        return {
            "rfm": pd.DataFrame(),
            "rfm_summary": pd.DataFrame(),
            "segments": pd.DataFrame(),
            "new_vs_repeat": pd.DataFrame(),
            "top_customers": pd.DataFrame(),
            "repeat_rate_pct": 0.0,
            "at_risk_revenue": 0.0,
            "at_risk_customers": 0,
        }

    anchor = df["order_date"].max() + pd.Timedelta(days=1)
    rfm = (
        df.groupby("customer_id")
        .agg(
            customer_name=("customer_name", "first"),
            segment=("segment", "first"),
            region=("region", "first"),
            first_order=("order_date", "min"),
            last_order=("order_date", "max"),
            orders=("order_id", "nunique"),
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
        )
        .reset_index()
    )
    rfm["recency_days"] = (anchor - rfm["last_order"]).dt.days
    rfm["revenue"] = rfm["revenue"].round(2)
    rfm["profit"] = rfm["profit"].round(2)
    rfm["aov"] = np.where(rfm["orders"] > 0, (rfm["revenue"] / rfm["orders"]).round(2), 0.0)
    rfm["margin_pct"] = np.where(rfm["revenue"] > 0, (rfm["profit"] / rfm["revenue"] * 100.0).round(1), 0.0)

    rfm["r_score"] = _safe_quintile_rank(rfm["recency_days"], ascending=False)
    multi = rfm["orders"] > 1
    rfm["f_score"] = 1
    if multi.any():
        multi_pct = rfm.loc[multi, "orders"].rank(method="average", ascending=True, pct=True)
        rfm.loc[multi, "f_score"] = np.clip(np.ceil(multi_pct * 4.0) + 1, 2, 5).astype(int)
    rfm["m_score"] = _safe_quintile_rank(rfm["revenue"], ascending=True)

    def _persona(row: pd.Series) -> str:
        r, f, m = int(row["r_score"]), int(row["f_score"]), int(row["m_score"])
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        if r >= 3 and f >= 3:
            return "Loyal"
        if r >= 3 and f <= 2:
            return "Potential"
        if r <= 2 and (f >= 3 or m >= 4):
            return "At Risk"
        return "Hibernating"

    rfm["rfm_persona"] = rfm.apply(_persona, axis=1)

    rfm_summary = (
        rfm.groupby("rfm_persona")
        .agg(
            customers=("customer_id", "count"),
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            avg_orders=("orders", "mean"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    rfm_summary["avg_orders"] = rfm_summary["avg_orders"].round(1)

    segments = (
        df.groupby("segment")
        .agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    segments["aov"] = np.where(segments["orders"] > 0, (segments["revenue"] / segments["orders"]).round(2), 0.0)
    segments["margin_pct"] = np.where(segments["revenue"] > 0, (segments["profit"] / segments["revenue"] * 100.0).round(1), 0.0)

    first_month_map = df.groupby("customer_id")["order_date"].min().dt.to_period("M")
    df_nr = df.copy()
    df_nr["order_month"] = df_nr["order_date"].dt.to_period("M")
    df_nr["customer_type"] = np.where(
        df_nr["order_month"] == df_nr["customer_id"].map(first_month_map),
        "New Customer",
        "Repeat Customer",
    )
    df_nr["year_month"] = df_nr["order_month"].astype(str)
    new_vs_repeat = (
        df_nr.groupby(["year_month", "customer_type"])["net_sales"]
        .sum()
        .reset_index()
        .sort_values("year_month")
    )

    repeat_rate = round(float((rfm["orders"] >= 2).mean() * 100.0), 1) if len(rfm) > 0 else 0.0
    at_risk_df = rfm[rfm["rfm_persona"] == "At Risk"]

    return {
        "rfm": rfm,
        "rfm_summary": rfm_summary,
        "segments": segments,
        "new_vs_repeat": new_vs_repeat,
        "top_customers": rfm.sort_values("revenue", ascending=False).head(top_n),
        "repeat_rate_pct": repeat_rate,
        "at_risk_revenue": round(float(at_risk_df["revenue"].sum()), 2),
        "at_risk_customers": int(len(at_risk_df)),
    }


def compute_geography_stats(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Computes region and state summaries with US state code mapping."""
    if df is None or df.empty:
        return {"regions": pd.DataFrame(), "states": pd.DataFrame()}

    regions = (
        df.groupby("region")
        .agg(revenue=("net_sales", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    regions["margin_pct"] = np.where(regions["revenue"] > 0, (regions["profit"] / regions["revenue"] * 100.0).round(1), 0.0)

    states = (
        df.groupby(["region", "state"])
        .agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            avg_discount_pct=("discount", lambda s: round(s.mean() * 100.0, 1)),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    states["margin_pct"] = np.where(states["revenue"] > 0, (states["profit"] / states["revenue"] * 100.0).round(1), 0.0)
    states["state_code"] = states["state"].map(US_STATE_CODES)
    return {"regions": regions, "states": states}


def simulate_commercial_scenario(
    df: pd.DataFrame,
    max_discount_cap_pct: float = 60.0,
    discount_shift_pts: float = 0.0,
    price_change_pct: float = 0.0,
    volume_change_pct: float = 0.0,
) -> Dict[str, Any]:
    """
    Simulates pricing, discount cap, discount shift, and volume sensitivity using each
    line item's exact implied historical unit cost so neutral inputs yield zero baseline error.
    """
    if df is None or df.empty:
        return {"base_revenue": 0.0, "base_profit": 0.0, "sim_revenue": 0.0, "sim_profit": 0.0, "by_category": pd.DataFrame()}

    base_rev = float(df["net_sales"].sum())
    base_prof = float(df["profit"].sum())
    base_margin = safe_margin_pct(base_prof, base_rev)

    sim_df = df[["category", "quantity", "unit_price", "discount", "net_sales", "profit"]].copy()
    implied_cost = sim_df["net_sales"] - sim_df["profit"]

    vol_mult = max(1.0 + volume_change_pct / 100.0, 0.0)
    price_mult = max(1.0 + price_change_pct / 100.0, 0.0)
    base_disc = sim_df["discount"].to_numpy(dtype=float)
    cap_ratio = max_discount_cap_pct / 100.0
    shifted_disc = np.clip(base_disc + (discount_shift_pts / 100.0), 0.0, 0.90)
    sim_disc = np.minimum(shifted_disc, cap_ratio)

    qty = sim_df["quantity"].to_numpy(dtype=float)
    safe_qty = np.where(qty > 0, qty, 1.0)
    raw_up = sim_df["unit_price"].to_numpy(dtype=float)
    eff_up = np.where(raw_up > 0, raw_up, sim_df["net_sales"].to_numpy(dtype=float) / np.maximum(safe_qty * (1.0 - base_disc), 1e-9))

    unchanged_price_disc = np.isclose(sim_disc, base_disc) & np.isclose(price_mult, 1.0)
    computed_sales = safe_qty * vol_mult * (eff_up * price_mult) * (1.0 - sim_disc)
    sim_df["sim_revenue"] = np.where(unchanged_price_disc, sim_df["net_sales"] * vol_mult, computed_sales)
    sim_df["sim_profit"] = sim_df["sim_revenue"] - (implied_cost * vol_mult)

    sim_rev = float(sim_df["sim_revenue"].sum())
    sim_prof = float(sim_df["sim_profit"].sum())
    sim_margin = safe_margin_pct(sim_prof, sim_rev)

    cat_tbl = (
        sim_df.groupby("category")
        .agg(
            base_revenue=("net_sales", "sum"),
            sim_revenue=("sim_revenue", "sum"),
            base_profit=("profit", "sum"),
            sim_profit=("sim_profit", "sum"),
        )
        .reset_index()
    )
    cat_tbl["profit_delta"] = cat_tbl["sim_profit"] - cat_tbl["base_profit"]
    cat_tbl["sim_margin_pct"] = np.where(
        cat_tbl["sim_revenue"] > 0, (cat_tbl["sim_profit"] / cat_tbl["sim_revenue"] * 100.0).round(1), 0.0
    )

    return {
        "base_revenue": round(base_rev, 2),
        "base_profit": round(base_prof, 2),
        "base_margin_pct": base_margin,
        "sim_revenue": round(sim_rev, 2),
        "sim_profit": round(sim_prof, 2),
        "sim_margin_pct": sim_margin,
        "delta_revenue": round(sim_rev - base_rev, 2),
        "delta_profit": round(sim_prof - base_prof, 2),
        "delta_margin_pts": round(sim_margin - base_margin, 2),
        "affected_rows": int((~np.isclose(sim_disc, base_disc)).sum()),
        "by_category": cat_tbl,
    }


def generate_key_insights(df: pd.DataFrame) -> List[Dict[str, str]]:
    """Produces dynamic, loophole-free executive insights from active filtered data."""
    if df is None or df.empty:
        return []

    insights: List[Dict[str, str]] = []
    total_rev = float(df["net_sales"].sum())

    cats = df.groupby("category").agg(rev=("net_sales", "sum"), prof=("profit", "sum")).reset_index()
    cats["margin"] = np.where(cats["rev"] > 0, cats["prof"] / cats["rev"] * 100.0, 0.0)
    top_rev = cats.sort_values("rev", ascending=False).iloc[0]
    top_margin = cats.sort_values("margin", ascending=False).iloc[0]
    share = (top_rev["rev"] / total_rev * 100.0) if total_rev > 0 else 0.0
    insights.append({
        "level": "info",
        "tag": "Category Mix",
        "title": f"{top_rev['category']} drives {share:.1f}% of revenue; {top_margin['category']} leads margin at {top_margin['margin']:.1f}%",
        "summary": (
            f"{top_rev['category']} generated ${top_rev['rev']:,.2f} in sales, while "
            f"{top_margin['category']} delivered {top_margin['margin']:.1f}% profit margin."
        ),
        "action": f"Bundle high-margin {top_margin['category']} items alongside top-selling {top_rev['category']} orders.",
    })

    deep = df[df["discount"] >= 0.20]
    loss_df = deep[deep["profit"] < 0]
    if not loss_df.empty:
        total_loss = abs(float(loss_df["profit"].sum()))
        worst_cat = loss_df.groupby("category")["profit"].sum().sort_values(ascending=True).index[0]
        worst_cat_loss = abs(float(loss_df[loss_df["category"] == worst_cat]["profit"].sum()))
        worst_share = (worst_cat_loss / total_loss) * 100.0 if total_loss > 0 else 0.0
        insights.append({
            "level": "danger",
            "tag": "Discount Risk",
            "title": f"Discounts >= 20% generated ${total_loss:,.2f} in losses across {len(loss_df):,} items",
            "summary": f"{worst_cat} accounts for {worst_share:.1f}% (${worst_cat_loss:,.2f}) of losses on heavily discounted orders.",
            "action": f"Test a 15%–18% discount cap on {worst_cat} in the Simulator below to quantify margin recovery.",
        })

    regs = df.groupby("region").agg(rev=("net_sales", "sum"), prof=("profit", "sum")).reset_index()
    if len(regs) > 1:
        regs["margin"] = np.where(regs["rev"] > 0, regs["prof"] / regs["rev"] * 100.0, 0.0)
        best_reg = regs.sort_values("rev", ascending=False).iloc[0]
        weak_reg = regs.sort_values("margin", ascending=True).iloc[0]
        insights.append({
            "level": "warning",
            "tag": "Regional Margin",
            "title": f"{best_reg['region']} leads sales (${best_reg['rev']:,.0f}); {weak_reg['region']} trails on margin ({weak_reg['margin']:.1f}%)",
            "summary": f"Across selected regions, {best_reg['region']} brings the highest volume while {weak_reg['region']} has the tightest margin.",
            "action": f"Audit discount approvals and category mix inside {weak_reg['region']}.",
        })

    monthly = compute_monthly_trends(df)
    complete = monthly[~monthly["is_partial"]]
    if len(complete) >= 2:
        cal = complete.groupby(complete["month_start"].dt.month)["revenue"].mean()
        month_names = {
            1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June",
            7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December",
        }
        peak_m = int(cal.idxmax())
        peak_val = float(cal.max())
        avg_val = float(cal.mean())
        lift_pct = ((peak_val - avg_val) / avg_val * 100.0) if avg_val > 0 else 0.0
        insights.append({
            "level": "success",
            "tag": "Seasonality",
            "title": f"{month_names.get(peak_m)} averages +{lift_pct:.1f}% above the typical complete month",
            "summary": f"Average {month_names.get(peak_m)} revenue is ${peak_val:,.2f} vs ${avg_val:,.2f} overall across complete months.",
            "action": f"Plan stock replenishment 4–6 weeks prior to {month_names.get(peak_m)}.",
        })

    rfm_stats = compute_customer_rfm(df)
    if rfm_stats["at_risk_customers"] > 0:
        insights.append({
            "level": "warning",
            "tag": "Retention Risk",
            "title": f"{rfm_stats['at_risk_customers']:,} 'At Risk' high-value customers hold ${rfm_stats['at_risk_revenue']:,.0f} in historical spend",
            "summary": f"Overall repeat customer rate is {rfm_stats['repeat_rate_pct']:.1f}%. Inactive high-spend customers need win-back attention.",
            "action": "Export the 'At Risk' cohort from the Customers & RFM tab for targeted re-engagement.",
        })

    segs = df.groupby("segment").agg(rev=("net_sales", "sum"), orders=("order_id", "nunique"), prof=("profit", "sum")).reset_index()
    if len(segs) > 1:
        segs["aov"] = np.where(segs["orders"] > 0, segs["rev"] / segs["orders"], 0.0)
        segs["margin"] = np.where(segs["rev"] > 0, segs["prof"] / segs["rev"] * 100.0, 0.0)
        top_aov_seg = segs.sort_values("aov", ascending=False).iloc[0]
        top_rev_seg = segs.sort_values("rev", ascending=False).iloc[0]
        insights.append({
            "level": "info",
            "tag": "Segment Performance",
            "title": f"{top_aov_seg['segment']} leads basket size (${top_aov_seg['aov']:,.2f} AOV); {top_rev_seg['segment']} drives top volume",
            "summary": (
                f"{top_rev_seg['segment']} leads total revenue (${top_rev_seg['rev']:,.0f}), while "
                f"{top_aov_seg['segment']} delivers {top_aov_seg['margin']:.1f}% margin per order."
            ),
            "action": f"Tailor volume bundles for {top_aov_seg['segment']} and retention offers for {top_rev_seg['segment']}.",
        })

    return insights


def compute_category_segment_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes Category x Segment cross-tab matrices (Revenue & Margin %),
    segment summary with revenue share & AOV, and monthly category/segment trends.
    """
    if df is None or df.empty:
        return {
            "matrix": pd.DataFrame(),
            "pivot_revenue": pd.DataFrame(),
            "pivot_margin": pd.DataFrame(),
            "segments": pd.DataFrame(),
            "category_monthly": pd.DataFrame(),
            "segment_monthly": pd.DataFrame(),
        }

    matrix = (
        df.groupby(["category", "segment"])
        .agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            units=("quantity", "sum"),
        )
        .reset_index()
    )
    matrix["margin_pct"] = np.where(matrix["revenue"] > 0, (matrix["profit"] / matrix["revenue"] * 100.0).round(1), 0.0)
    matrix["aov"] = np.where(matrix["orders"] > 0, (matrix["revenue"] / matrix["orders"]).round(2), 0.0)

    pivot_revenue = matrix.pivot(index="category", columns="segment", values="revenue").fillna(0.0)
    pivot_margin = matrix.pivot(index="category", columns="segment", values="margin_pct").fillna(0.0)

    total_rev = float(df["net_sales"].sum())
    segments = (
        df.groupby("segment")
        .agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    segments["margin_pct"] = np.where(segments["revenue"] > 0, (segments["profit"] / segments["revenue"] * 100.0).round(1), 0.0)
    segments["aov"] = np.where(segments["orders"] > 0, (segments["revenue"] / segments["orders"]).round(2), 0.0)
    segments["revenue_share_pct"] = np.where(total_rev > 0, (segments["revenue"] / total_rev * 100.0).round(1), 0.0)

    # Monthly trendlines using complete months when available
    monthly_all = compute_monthly_trends(df)
    complete_yms = set(monthly_all.loc[~monthly_all["is_partial"], "year_month"]) if not monthly_all.empty else set()
    temp = df.copy()
    temp["year_month"] = temp["order_date"].dt.to_period("M").astype(str)
    if len(complete_yms) >= 2:
        temp = temp[temp["year_month"].isin(complete_yms)]

    category_monthly = (
        temp.groupby(["year_month", "category"])["net_sales"].sum().reset_index().sort_values("year_month")
    )
    segment_monthly = (
        temp.groupby(["year_month", "segment"])["net_sales"].sum().reset_index().sort_values("year_month")
    )

    return {
        "matrix": matrix.sort_values("revenue", ascending=False),
        "pivot_revenue": pivot_revenue,
        "pivot_margin": pivot_margin,
        "segments": segments,
        "category_monthly": category_monthly,
        "segment_monthly": segment_monthly,
    }


def compute_data_health(df: pd.DataFrame) -> Dict[str, Any]:
    """Summarizes live data completeness, boundary months, and anomaly counts."""
    if df is None or df.empty:
        return {}
    monthly = compute_monthly_trends(df)
    partial_months = monthly.loc[monthly["is_partial"], "year_month"].tolist() if not monthly.empty else []
    return {
        "rows": int(len(df)),
        "unique_orders": int(df["order_id"].nunique()),
        "unique_customers": int(df["customer_id"].nunique()),
        "date_start": df["order_date"].min().strftime("%Y-%m-%d"),
        "date_end": df["order_date"].max().strftime("%Y-%m-%d"),
        "partial_months": partial_months,
        "loss_making_rows": int((df["profit"] < 0).sum()),
        "loss_making_pct": round(float((df["profit"] < 0).mean() * 100.0), 1),
        "avg_discount_pct": round(float(df["discount"].mean() * 100.0), 1),
    }


def get_period_presets(df: pd.DataFrame) -> List[str]:
    """Returns valid timeframe filter presets based on years present in the dataset."""
    if df is None or df.empty:
        return ["All Time"]
    presets = ["All Time", "Last 12 Months", "Last 6 Months"]
    years = sorted(df["order_date"].dt.year.unique().tolist(), reverse=True)
    presets.extend([str(y) for y in years])
    presets.append("Custom Range")
    return presets


def resolve_date_range(df: pd.DataFrame, preset: str) -> Tuple[Any, Any]:
    """Resolves a timeframe preset string into inclusive (start_date, end_date) python date bounds."""
    min_d = df["order_date"].min().date()
    max_d = df["order_date"].max().date()
    if preset == "Last 12 Months":
        start = max(min_d, (pd.Timestamp(max_d).replace(day=1) - pd.DateOffset(months=12)).date())
        return start, max_d
    if preset == "Last 6 Months":
        start = max(min_d, (pd.Timestamp(max_d).replace(day=1) - pd.DateOffset(months=6)).date())
        return start, max_d
    if preset.isdigit():
        yr = int(preset)
        yr_dates = df.loc[df["order_date"].dt.year == yr, "order_date"]
        if not yr_dates.empty:
            return yr_dates.min().date(), yr_dates.max().date()
    return min_d, max_d
