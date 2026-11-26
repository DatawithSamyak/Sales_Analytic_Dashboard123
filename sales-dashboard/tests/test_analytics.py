"""
test_analytics.py
Pytest unit tests for the Retail Sales Intelligence Platform's analytics modules:
kpis.py, rfm.py, forecasting.py, basket.py, and insights.py.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add src to path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kpis import compute_executive_kpis, compute_monthly_mom_yoy
from rfm import calculate_rfm, compute_cohort_retention_matrix
from forecasting import train_and_forecast_sales, detect_sales_anomalies
from basket import generate_market_basket_rules, get_frequently_bought_together
from insights import generate_executive_insights, get_strategic_recommendations


@pytest.fixture
def sample_sales_data() -> pd.DataFrame:
    """Creates a deterministic synthetic sample dataset for testing."""
    records = []
    base_date = datetime(2024, 1, 1)
    customers = [f"CUST-{i:03d}" for i in range(1, 21)]
    categories = [
        ("Technology", "Phones", "Apple iPhone 15", 999.0, 0.0),
        ("Technology", "Accessories", "Logitech Mouse", 99.0, 0.10),
        ("Furniture", "Chairs", "Ergonomic Chair", 299.0, 0.30),
        ("Office Supplies", "Paper", "Copy Paper Ream", 15.0, 0.0)
    ]
    
    order_id_counter = 1
    for day in range(180): # 6 months
        cur_date = base_date + timedelta(days=day)
        # 3 orders per day
        for _ in range(3):
            order_id = f"TEST-ORD-{order_id_counter}"
            order_id_counter += 1
            cust = customers[order_id_counter % len(customers)]
            prod_info = categories[order_id_counter % len(categories)]
            qty = (order_id_counter % 3) + 1
            price = prod_info[3]
            disc = prod_info[4]
            net = qty * price * (1.0 - disc)
            # Furniture discount causes negative profit
            if prod_info[0] == "Furniture" and disc >= 0.25:
                profit = -45.0 * qty
            else:
                profit = (net * 0.25)
                
            records.append({
                "order_id": order_id,
                "order_date": cur_date.strftime("%Y-%m-%d"),
                "customer_id": cust,
                "customer_name": f"Customer {cust}",
                "segment": "Consumer" if order_id_counter % 2 == 0 else "Corporate",
                "category": prod_info[0],
                "sub_category": prod_info[1],
                "product": prod_info[2],
                "region": "West" if order_id_counter % 2 == 0 else "East",
                "state": "California" if order_id_counter % 2 == 0 else "New York",
                "city": "San Francisco" if order_id_counter % 2 == 0 else "New York City",
                "quantity": qty,
                "unit_price": price,
                "discount": disc,
                "gross_sales": qty * price,
                "discount_amount": qty * price * disc,
                "net_sales": net,
                "profit": profit,
                "profit_margin": profit / net if net > 0 else 0.0
            })
    return pd.DataFrame(records)


# -----------------------------------------------------------------------------
# KPI Tests
# -----------------------------------------------------------------------------
def test_compute_executive_kpis(sample_sales_data):
    kpis = compute_executive_kpis(sample_sales_data)
    
    assert kpis["total_revenue"] > 0
    assert kpis["total_orders"] == sample_sales_data["order_id"].nunique()
    assert kpis["total_customers"] == sample_sales_data["customer_id"].nunique()
    assert kpis["average_order_value"] == pytest.approx(kpis["total_revenue"] / kpis["total_orders"], rel=1e-2)
    assert "sparklines" in kpis
    assert len(kpis["sparklines"]["periods"]) > 0


def test_compute_executive_kpis_empty():
    empty_df = pd.DataFrame()
    kpis = compute_executive_kpis(empty_df)
    assert kpis["total_revenue"] == 0.0
    assert kpis["total_orders"] == 0
    assert kpis["average_order_value"] == 0.0


def test_kpi_deltas(sample_sales_data):
    half_len = len(sample_sales_data) // 2
    period1 = sample_sales_data.iloc[:half_len]
    period2 = sample_sales_data.iloc[half_len:]
    
    kpis = compute_executive_kpis(period2, comparison_df=period1)
    assert "revenue_change_pct" in kpis["deltas"]
    assert "profit_change_pct" in kpis["deltas"]
    assert "orders_change_pct" in kpis["deltas"]


def test_monthly_mom_yoy(sample_sales_data):
    monthly = compute_monthly_mom_yoy(sample_sales_data)
    assert not monthly.empty
    assert "mom_revenue_growth_pct" in monthly.columns
    assert "profit_margin_pct" in monthly.columns


# -----------------------------------------------------------------------------
# RFM Tests
# -----------------------------------------------------------------------------
def test_calculate_rfm(sample_sales_data):
    rfm = calculate_rfm(sample_sales_data)
    
    assert not rfm.empty
    assert len(rfm) == sample_sales_data["customer_id"].nunique()
    assert "recency" in rfm.columns
    assert "frequency" in rfm.columns
    assert "monetary" in rfm.columns
    assert "r_score" in rfm.columns
    assert "f_score" in rfm.columns
    assert "m_score" in rfm.columns
    assert "customer_segment" in rfm.columns
    assert "predicted_clv" in rfm.columns
    
    # Check that scores are strictly within 1 to 5
    assert rfm["r_score"].between(1, 5).all()
    assert rfm["f_score"].between(1, 5).all()
    assert rfm["m_score"].between(1, 5).all()


def test_cohort_retention_matrix(sample_sales_data):
    counts, retention = compute_cohort_retention_matrix(sample_sales_data)
    assert not counts.empty
    assert not retention.empty
    # Month 0 retention should always be 100%
    assert (retention.iloc[:, 0] == 100.0).all()


# -----------------------------------------------------------------------------
# Market Basket Analysis Tests
# -----------------------------------------------------------------------------
def test_market_basket_rules(sample_sales_data):
    # Add multi-item orders
    multi_records = []
    for order_id in ["MULTI-1", "MULTI-2", "MULTI-3", "MULTI-4", "MULTI-5"]:
        multi_records.append({
            "order_id": order_id,
            "order_date": "2024-03-01",
            "customer_id": "CUST-001",
            "sub_category": "Phones",
            "product": "iPhone",
            "quantity": 1,
            "unit_price": 999.0,
            "net_sales": 999.0,
            "profit": 200.0
        })
        multi_records.append({
            "order_id": order_id,
            "order_date": "2024-03-01",
            "customer_id": "CUST-001",
            "sub_category": "Accessories",
            "product": "AirPods",
            "quantity": 1,
            "unit_price": 199.0,
            "net_sales": 199.0,
            "profit": 50.0
        })
    df_combined = pd.concat([sample_sales_data, pd.DataFrame(multi_records)], ignore_index=True)
    
    rules = generate_market_basket_rules(df_combined, item_col="sub_category", min_support=0.01, min_confidence=0.1, min_lift=1.0)
    assert isinstance(rules, pd.DataFrame)


def test_frequently_bought_together():
    mock_rules = pd.DataFrame([{
        "antecedents_str": "Phones",
        "consequents_str": "Accessories",
        "rule_str": "Phones  ➔  Accessories",
        "support": 0.05,
        "confidence": 0.45,
        "lift": 2.5
    }])
    recs = get_frequently_bought_together(mock_rules, "Phones")
    assert len(recs) == 1
    assert recs[0]["recommended_item"] == "Accessories"
    assert recs[0]["lift_multiplier"] == 2.5


# -----------------------------------------------------------------------------
# Anomaly Detection & Forecasting Tests
# -----------------------------------------------------------------------------
def test_detect_sales_anomalies(sample_sales_data):
    anomalies = detect_sales_anomalies(sample_sales_data, freq="W")
    assert not anomalies.empty
    assert "is_anomaly" in anomalies.columns
    assert "anomaly_type" in anomalies.columns
    assert "z_score" in anomalies.columns


def test_train_and_forecast_sales():
    # Generate 24 months of test sales data
    dates = pd.date_range("2023-01-01", periods=24, freq="MS")
    sales = [10000 + i * 500 + (2000 if i % 12 == 11 else 0) for i in range(24)]
    df_ts = pd.DataFrame({"order_date": dates.strftime("%Y-%m-%d"), "net_sales": sales})
    
    result = train_and_forecast_sales(df_ts, forecast_horizon=6, holdout_periods=4)
    assert result["status"] == "success"
    assert len(result["forecast"]) == 6
    assert "mape_pct" in result["metrics"]
    assert (result["forecast"]["lower_ci_95"] <= result["forecast"]["forecast"]).all()
    assert (result["forecast"]["forecast"] <= result["forecast"]["upper_ci_95"]).all()


# -----------------------------------------------------------------------------
# Insights Engine Tests
# -----------------------------------------------------------------------------
def test_generate_executive_insights(sample_sales_data):
    insights = generate_executive_insights(sample_sales_data)
    assert len(insights) > 0
    # Must capture the discount erosion risk
    titles = [i["title"] for i in insights]
    assert any("Discount" in t or "Margin" in t for t in titles)


def test_get_strategic_recommendations():
    recs = get_strategic_recommendations()
    assert len(recs) >= 5
    for r in recs:
        assert "priority" in r
        assert "title" in r
        assert "recommendation" in r
        assert "expected_impact" in r
