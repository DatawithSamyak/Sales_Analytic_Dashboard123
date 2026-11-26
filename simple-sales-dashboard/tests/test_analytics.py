"""
tests/test_analytics.py
Comprehensive unit tests verifying loophole-free math and edge cases for analytics.py.
Runnable with Python's built-in unittest or pytest.
"""

from pathlib import Path
import sys
import unittest
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import analytics


def build_sample_df() -> pd.DataFrame:
    rows = []
    dates = pd.date_range("2024-01-01", periods=14, freq="MS")
    for idx, dt in enumerate(dates):
        rows.append({
            "order_id": f"ORD-{idx + 1}-A",
            "order_date": dt.strftime("%Y-%m-%d"),
            "customer_id": f"CUST-{(idx % 4) + 1}",
            "customer_name": f"Customer {(idx % 4) + 1}",
            "segment": "Consumer" if idx % 2 == 0 else "Corporate",
            "category": "Technology",
            "sub_category": "Phones",
            "product": f"Phone Model {(idx % 3) + 1}",
            "region": "West",
            "state": "California",
            "city": "San Jose",
            "quantity": 1,
            "unit_price": 1000.0,
            "discount": 0.0,
            "net_sales": 1000.0 + idx * 50.0,
            "profit": 250.0 + idx * 10.0,
        })
        rows.append({
            "order_id": f"ORD-{idx + 1}-B",
            "order_date": dt.strftime("%Y-%m-%d"),
            "customer_id": f"CUST-{(idx % 4) + 1}",
            "customer_name": f"Customer {(idx % 4) + 1}",
            "segment": "Corporate",
            "category": "Furniture",
            "sub_category": "Chairs",
            "product": "Mesh Chair",
            "region": "East",
            "state": "New York",
            "city": "New York City",
            "quantity": 2,
            "unit_price": 300.0,
            "discount": 0.30,
            "net_sales": 420.0,
            "profit": -60.0,
        })
    # Add an incomplete trailing month (day 2 only)
    rows.append({
        "order_id": "ORD-PARTIAL",
        "order_date": "2025-03-02",
        "customer_id": "CUST-1",
        "customer_name": "Customer 1",
        "segment": "Consumer",
        "category": "Technology",
        "sub_category": "Phones",
        "product": "Phone Model 1",
        "region": "West",
        "state": "California",
        "city": "San Jose",
        "quantity": 1,
        "unit_price": 1000.0,
        "discount": 0.0,
        "net_sales": 1000.0,
        "profit": 250.0,
    })
    return analytics.normalize_sales_dataframe(pd.DataFrame(rows))


class TestSalesAnalyticsSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.df = build_sample_df()

    def test_normalize_percent_discounts_and_cost_profit_fallback(self) -> None:
        raw = pd.DataFrame([{
            "Order ID": "X-1",
            "Order Date": "2025-03-01",
            "Sales": 800.0,
            "Cost": 500.0,
            "Discount": 20.0,  # percentage style 20 -> 0.20
        }])
        norm = analytics.normalize_sales_dataframe(raw)
        self.assertAlmostEqual(float(norm.loc[0, "discount"]), 0.20)
        self.assertAlmostEqual(float(norm.loc[0, "profit"]), 300.0)

    def test_partial_boundary_month_excluded_from_mom_and_forecast(self) -> None:
        monthly = analytics.compute_monthly_trends(self.df)
        self.assertTrue(bool(monthly.iloc[-1]["is_partial"]))
        self.assertTrue(pd.isna(monthly.iloc[-1]["mom_growth_pct"]))

        fc = analytics.compute_forecast_with_validation(monthly, horizon=3)
        self.assertEqual(fc["status"], "success")
        self.assertEqual(fc["last_complete_month"], "2025-02")
        self.assertEqual(fc["forecast"]["year_month"].iloc[0], "2025-03")
        self.assertIn("mape_pct", fc["metrics"])

    def test_forecast_insufficient_months_guard(self) -> None:
        short_df = self.df[self.df["order_date"] < "2024-04-01"]
        monthly = analytics.compute_monthly_trends(short_df)
        fc = analytics.compute_forecast_with_validation(monthly, horizon=3)
        self.assertEqual(fc["status"], "insufficient")

    def test_calendar_kpi_modes(self) -> None:
        k_half = analytics.compute_kpis(self.df, compare_mode="half")
        k_mom = analytics.compute_kpis(self.df, compare_mode="mom")
        k_yoy = analytics.compute_kpis(self.df, compare_mode="yoy")
        self.assertIsNotNone(k_half["deltas"]["revenue_pct"])
        self.assertEqual(k_mom["comparison_label"], "Feb 2025 vs Jan 2025")
        self.assertIn("Need 24 complete months", k_yoy["comparison_note"])

    def test_rfm_never_crashes_on_single_customer_or_single_order(self) -> None:
        single = self.df.head(1).copy()
        res = analytics.compute_customer_rfm(single)
        self.assertEqual(len(res["rfm"]), 1)
        # Single-order customer must get f_score == 1 and cannot be Champions
        self.assertEqual(int(res["rfm"].loc[0, "f_score"]), 1)
        self.assertNotEqual(res["rfm"].loc[0, "rfm_persona"], "Champions")

    def test_pareto_and_discount_by_category(self) -> None:
        stats = analytics.compute_product_and_pareto_stats(self.df)
        self.assertGreater(stats["pareto_count"], 0)
        self.assertLessEqual(stats["pareto_count"], stats["total_products"])
        dbc = stats["discount_by_category"]
        furn_deep = dbc[(dbc["category"] == "Furniture") & (dbc["discount_tier"] == "26% - 40%")]
        self.assertLess(float(furn_deep["margin_pct"].iloc[0]), 0.0)

    def test_simulator_exact_zero_error_baseline_and_discount_cap(self) -> None:
        neutral = analytics.simulate_commercial_scenario(self.df, max_discount_cap_pct=60.0, discount_shift_pts=0.0, price_change_pct=0.0, volume_change_pct=0.0)
        self.assertAlmostEqual(neutral["sim_revenue"], neutral["base_revenue"], places=2)
        self.assertAlmostEqual(neutral["sim_profit"], neutral["base_profit"], places=2)

        capped = analytics.simulate_commercial_scenario(self.df, max_discount_cap_pct=15.0)
        self.assertGreater(capped["sim_profit"], capped["base_profit"])
        self.assertGreater(capped["affected_rows"], 0)

    def test_real_dataset_end_to_end_checks(self) -> None:
        df_real = analytics.load_sales_data(analytics.DEFAULT_DATA_PATH)
        self.assertEqual(len(df_real), 61980)
        self.assertEqual(df_real["category"].nunique(), 5)
        self.assertEqual(df_real["segment"].nunique(), 5)
        self.assertEqual(int(df_real.groupby("customer_id")["segment"].nunique().max()), 1)

        kpis_yoy = analytics.compute_kpis(df_real, compare_mode="yoy")
        self.assertEqual(kpis_yoy["comparison_label"], "Last 12M vs Prior 12M")
        self.assertIsNotNone(kpis_yoy["deltas"]["revenue_pct"])
        monthly = analytics.compute_monthly_trends(df_real)
        fc = analytics.compute_forecast_with_validation(monthly, horizon=3)
        self.assertEqual(fc["status"], "success")
        self.assertLess(fc["metrics"]["mape_pct"], 10.0)

    def test_category_segment_analysis(self) -> None:
        df_real = analytics.load_sales_data(analytics.DEFAULT_DATA_PATH)
        cs = analytics.compute_category_segment_analysis(df_real)
        self.assertEqual(cs["pivot_revenue"].shape, (5, 5))
        self.assertEqual(cs["pivot_margin"].shape, (5, 5))
        self.assertAlmostEqual(float(cs["segments"]["revenue_share_pct"].sum()), 100.0, delta=0.5)
        self.assertFalse(cs["category_monthly"].empty)
        self.assertFalse(cs["segment_monthly"].empty)

    def test_period_presets_and_date_resolution(self) -> None:
        presets = analytics.get_period_presets(self.df)
        self.assertIn("2025", presets)
        self.assertIn("2024", presets)
        s24, e24 = analytics.resolve_date_range(self.df, "2024")
        self.assertEqual(s24.year, 2024)
        self.assertEqual(e24.year, 2024)
        s12, e12 = analytics.resolve_date_range(self.df, "Last 12 Months")
        self.assertLess(s12, e12)


if __name__ == "__main__":
    unittest.main()
