"""
kpis.py
Executive KPI calculation module for the Retail Sales Intelligence Platform.
Computes core business health metrics: Revenue, Profit, Margin, Order Volume,
AOV, Unique Customers, and period-over-period (MoM, YoY) delta comparisons.
Also generates sparkline time-series trends for dashboard metric cards.
"""

from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np


def compute_executive_kpis(
    df: pd.DataFrame,
    comparison_df: Optional[pd.DataFrame] = None
) -> Dict[str, Any]:
    """
    Computes top-level executive KPIs and optional percentage change against a previous period.

    Parameters:
    - df: Current filtered transactional DataFrame.
    - comparison_df: Optional prior period DataFrame (e.g. prior month or prior year).

    Returns dictionary of KPIs with absolute values, formatted strings, deltas, and sparklines.
    """
    if df is None or df.empty:
        return {
            "total_revenue": 0.0,
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "total_customers": 0,
            "average_order_value": 0.0,
            "total_quantity": 0,
            "avg_discount_pct": 0.0,
            "deltas": {},
            "sparklines": {}
        }

    # Current period metrics
    net_sales = float(df["net_sales"].sum())
    profit = float(df["profit"].sum())
    orders = int(df["order_id"].nunique())
    customers = int(df["customer_id"].nunique())
    quantity = int(df["quantity"].sum())
    avg_discount = float(df["discount"].mean() * 100.0) if "discount" in df.columns else 0.0
    
    margin_pct = (profit / net_sales * 100.0) if net_sales > 0 else 0.0
    aov = (net_sales / orders) if orders > 0 else 0.0

    # Calculate Deltas if comparison_df is provided
    deltas = {}
    if comparison_df is not None and not comparison_df.empty:
        prev_sales = float(comparison_df["net_sales"].sum())
        prev_profit = float(comparison_df["profit"].sum())
        prev_orders = int(comparison_df["order_id"].nunique())
        prev_customers = int(comparison_df["customer_id"].nunique())
        prev_margin = (prev_profit / prev_sales * 100.0) if prev_sales > 0 else 0.0
        prev_aov = (prev_sales / prev_orders) if prev_orders > 0 else 0.0

        deltas["revenue_change_pct"] = round(((net_sales - prev_sales) / prev_sales * 100.0), 2) if prev_sales > 0 else 0.0
        deltas["profit_change_pct"] = round(((profit - prev_profit) / abs(prev_profit) * 100.0), 2) if prev_profit != 0 else 0.0
        deltas["orders_change_pct"] = round(((orders - prev_orders) / prev_orders * 100.0), 2) if prev_orders > 0 else 0.0
        deltas["customers_change_pct"] = round(((customers - prev_customers) / prev_customers * 100.0), 2) if prev_customers > 0 else 0.0
        deltas["margin_change_pts"] = round(margin_pct - prev_margin, 2)
        deltas["aov_change_pct"] = round(((aov - prev_aov) / prev_aov * 100.0), 2) if prev_aov > 0 else 0.0

    # Sparkline Trends (monthly revenue and profit over the selected period)
    sparklines = {}
    if "order_date" in df.columns:
        df_temp = df.copy()
        df_temp["period"] = pd.to_datetime(df_temp["order_date"]).dt.to_period("M").astype(str)
        monthly_trend = df_temp.groupby("period").agg(
            revenue=("net_sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique")
        ).reset_index()
        sparklines["periods"] = monthly_trend["period"].tolist()
        sparklines["revenue"] = monthly_trend["revenue"].round(2).tolist()
        sparklines["profit"] = monthly_trend["profit"].round(2).tolist()
        sparklines["orders"] = monthly_trend["orders"].tolist()

    return {
        "total_revenue": round(net_sales, 2),
        "total_profit": round(profit, 2),
        "profit_margin_pct": round(margin_pct, 2),
        "total_orders": orders,
        "total_customers": customers,
        "average_order_value": round(aov, 2),
        "total_quantity": quantity,
        "avg_discount_pct": round(avg_discount, 2),
        "deltas": deltas,
        "sparklines": sparklines
    }


def compute_monthly_mom_yoy(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes a full monthly time series with MoM and YoY growth rates for revenue, profit, and orders.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    df_copy = df.copy()
    df_copy["dt"] = pd.to_datetime(df_copy["order_date"])
    df_copy["year"] = df_copy["dt"].dt.year
    df_copy["month"] = df_copy["dt"].dt.month
    df_copy["year_month"] = df_copy["dt"].dt.strftime("%Y-%m")

    monthly = df_copy.groupby(["year", "month", "year_month"]).agg(
        revenue=("net_sales", "sum"),
        profit=("profit", "sum"),
        orders=("order_id", "nunique"),
        customers=("customer_id", "nunique"),
        quantity=("quantity", "sum")
    ).reset_index().sort_values(["year", "month"])

    monthly["profit_margin_pct"] = (monthly["profit"] / monthly["revenue"] * 100.0).round(2)
    monthly["aov"] = (monthly["revenue"] / monthly["orders"]).round(2)

    # MoM calculations
    monthly["prev_month_revenue"] = monthly["revenue"].shift(1)
    monthly["mom_revenue_growth_pct"] = ((monthly["revenue"] - monthly["prev_month_revenue"]) / monthly["prev_month_revenue"] * 100.0).round(2)

    # YoY calculations (lag 12 months)
    monthly["prev_year_revenue"] = monthly["revenue"].shift(12)
    monthly["yoy_revenue_growth_pct"] = ((monthly["revenue"] - monthly["prev_year_revenue"]) / monthly["prev_year_revenue"] * 100.0).round(2)

    return monthly
