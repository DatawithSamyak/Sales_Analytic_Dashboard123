"""
rfm.py
Customer Analytics module for the Retail Sales Intelligence Platform.
Computes:
1. RFM Segmentation (Recency, Frequency, Monetary) with quintile scoring and persona assignment.
2. Customer Lifetime Value (CLV) proxy modeling.
3. Monthly Cohort Retention Matrix (tracking customer repeat rate across tenure months).
"""

from typing import Tuple, Dict, Any, Optional
import pandas as pd
import numpy as np


def calculate_rfm(
    df: pd.DataFrame,
    reference_date: Optional[str] = None
) -> pd.DataFrame:
    """
    Computes RFM metrics and classifies customers into actionable lifecycle segments.

    Parameters:
    - df: Transactional DataFrame with customer_id, order_id, order_date, net_sales, profit.
    - reference_date: Optional anchor date (YYYY-MM-DD). If None, uses max(order_date) + 1 day.

    Returns:
    - DataFrame of customer-level RFM scores, segment classifications, and CLV metrics.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    df_calc = df.copy()
    df_calc["order_dt"] = pd.to_datetime(df_calc["order_date"])

    if reference_date:
        anchor = pd.to_datetime(reference_date)
    else:
        anchor = df_calc["order_dt"].max() + pd.Timedelta(days=1)

    # Customer level aggregation
    rfm = df_calc.groupby("customer_id").agg(
        customer_name=("customer_name", "first"),
        segment=("segment", "first"),
        region=("region", "first"),
        state=("state", "first"),
        city=("city", "first"),
        first_purchase=("order_dt", "min"),
        last_purchase=("order_dt", "max"),
        frequency=("order_id", "nunique"),
        monetary=("net_sales", "sum"),
        total_profit=("profit", "sum")
    ).reset_index()

    # Calculate Recency in days
    rfm["recency"] = (anchor - rfm["last_purchase"]).dt.days
    rfm["tenure_days"] = (anchor - rfm["first_purchase"]).dt.days
    rfm["monetary"] = rfm["monetary"].round(2)
    rfm["total_profit"] = rfm["total_profit"].round(2)
    rfm["avg_order_value"] = (rfm["monetary"] / rfm["frequency"]).round(2)
    rfm["profit_margin_pct"] = np.where(
        rfm["monetary"] > 0, 
        (rfm["total_profit"] / rfm["monetary"] * 100.0).round(2), 
        0.0
    )

    # Assign Quintiles (1 to 5)
    # Recency: lower days is better -> rank descending (score 5 is most recent)
    rfm["r_score"] = pd.qcut(rfm["recency"].rank(method="first", ascending=False), q=5, labels=[1, 2, 3, 4, 5]).astype(int)
    
    # Frequency: higher orders is better -> score 5 is most frequent
    # If distinct frequency values < 5, fall back to rank
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)

    # Monetary: higher spend is better -> score 5 is top spender
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)

    # Composite RFM Score
    rfm["rfm_combined"] = rfm["r_score"].astype(str) + rfm["f_score"].astype(str) + rfm["m_score"].astype(str)

    # Segment Mapping Logic
    def assign_segment(row) -> str:
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        elif r >= 3 and f >= 3:
            return "Loyal Customers"
        elif r >= 3 and f <= 2 and m >= 3:
            return "Potential Loyalists"
        elif r >= 4 and f == 1:
            return "Recent / New"
        elif r == 3 and f <= 2:
            return "Promising"
        elif r == 2 and f >= 3:
            return "At Risk"
        elif r == 1 and f >= 4 and m >= 4:
            return "Can't Lose Them"
        elif r <= 2 and f <= 2 and m >= 3:
            return "Need Attention"
        elif r <= 2 and f <= 2:
            return "Hibernating"
        else:
            return "Lost"

    rfm["customer_segment"] = rfm.apply(assign_segment, axis=1)

    # Customer Lifetime Value (CLV Proxy)
    # Annualized purchase frequency * AOV * historical profit margin * estimated retention duration (2.5 years)
    years_active = np.maximum(rfm["tenure_days"] / 365.25, 0.5)
    annual_freq = rfm["frequency"] / years_active
    retention_factor = np.where(rfm["customer_segment"].isin(["Champions", "Loyal Customers"]), 3.0,
                       np.where(rfm["customer_segment"].isin(["Potential Loyalists", "Promising"]), 2.0, 1.0))
    margin_ratio = np.clip(rfm["profit_margin_pct"] / 100.0, 0.05, 0.50)
    rfm["predicted_clv"] = (annual_freq * rfm["avg_order_value"] * margin_ratio * retention_factor).round(2)

    return rfm


def compute_cohort_retention_matrix(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Builds a monthly customer retention cohort matrix.

    Returns:
    - cohort_counts: Table of active customer counts by cohort and month index.
    - cohort_retention: Percentage retention table where Month 0 is 100%.
    """
    if df is None or df.empty:
        return pd.DataFrame(), pd.DataFrame()

    df_c = df.copy()
    df_c["order_dt"] = pd.to_datetime(df_c["order_date"])
    df_c["order_period"] = df_c["order_dt"].dt.to_period("M")

    # Determine each customer's cohort acquisition month
    cohort_map = df_c.groupby("customer_id")["order_period"].min().to_dict()
    df_c["cohort_period"] = df_c["customer_id"].map(cohort_map)

    # Calculate period distance in months
    df_c["cohort_index"] = (
        (df_c["order_period"].dt.year - df_c["cohort_period"].dt.year) * 12 +
        (df_c["order_period"].dt.month - df_c["cohort_period"].dt.month)
    )

    # Group by cohort and month offset
    cohort_data = df_c.groupby(["cohort_period", "cohort_index"])["customer_id"].nunique().reset_index()
    
    # Pivot to matrix
    cohort_counts = cohort_data.pivot(index="cohort_period", columns="cohort_index", values="customer_id")
    cohort_counts.index = cohort_counts.index.astype(str)

    # Calculate retention percentages relative to Cohort Month 0
    cohort_sizes = cohort_counts.iloc[:, 0]
    cohort_retention = cohort_counts.divide(cohort_sizes, axis=0) * 100.0
    cohort_retention = cohort_retention.round(1)

    return cohort_counts, cohort_retention
