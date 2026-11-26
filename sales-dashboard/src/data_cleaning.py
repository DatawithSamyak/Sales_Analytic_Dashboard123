"""
data_cleaning.py
Production-grade data cleaning module for the Retail Sales Intelligence Platform.
Cleans raw retail transaction data, tracks rows before/after, treats missing values,
deduplicates rows, trims strings, enforces dtypes, handles outliers, computes
financial metrics, and exports a comprehensive cleaning audit log.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, Tuple
import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "raw_retail_sales.csv"
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
CLEANED_DATA_PATH = PROCESSED_DATA_DIR / "cleaned_retail_sales.csv"
CLEANING_LOG_JSON = PROCESSED_DATA_DIR / "cleaning_log.json"
CLEANING_LOG_CSV = PROCESSED_DATA_DIR / "cleaning_log.csv"


def clean_retail_data(
    input_path: Path = RAW_DATA_PATH,
    output_path: Path = CLEANED_DATA_PATH,
    log_json_path: Path = CLEANING_LOG_JSON,
    log_csv_path: Path = CLEANING_LOG_CSV
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Cleans raw retail transaction dataset and outputs processed data with a full audit log.

    Steps performed:
    1. Assess initial shape, null counts, duplicate counts, and memory usage.
    2. Strip leading/trailing whitespaces from string columns.
    3. Drop duplicate transactions.
    4. Handle missing values (fill missing city via state lookup, discount with 0, reconstruct profit).
    5. Filter out or cap erroneous negative or extreme outlier quantities.
    6. Enforce rigorous schema dtypes (datetime, int, float, string).
    7. Compute standardized financial metrics: gross_sales, discount_amount, net_sales, profit_margin.
    8. Export cleaned dataset and audit logs.
    """
    logger.info(f"Loading raw retail sales data from: {input_path}")
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found at: {input_path}")

    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_path)

    initial_rows = len(df)
    initial_cols = len(df.columns)
    initial_nulls = df.isnull().sum().to_dict()
    initial_duplicates = int(df.duplicated().sum())

    logger.info(f"Initial raw rows: {initial_rows}, cols: {initial_cols}, duplicates: {initial_duplicates}")

    cleaning_steps_performed = []

    # Step 1: Clean string columns (trim whitespace, title case)
    string_cols = ["customer_name", "segment", "category", "sub_category", "product", "region", "state", "city"]
    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            # Replace string representations of null
            df[col] = df[col].replace(["nan", "None", "", "NULL"], np.nan)
    cleaning_steps_performed.append("Trimmed whitespace and normalized string representations across categorical attributes.")

    # Step 2: Remove duplicate rows
    dups_before = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    dups_removed = dups_before - int(df.duplicated().sum())
    cleaning_steps_performed.append(f"Removed {dups_removed} exact duplicate records.")

    # Step 3: Handle missing values
    # City imputation: use most common city for that state, else 'Metropolitan'
    nulls_in_city = int(df["city"].isnull().sum())
    if nulls_in_city > 0:
        state_city_mode = df.dropna(subset=["city"]).groupby("state")["city"].agg(lambda s: s.mode()[0] if not s.mode().empty else "Metro").to_dict()
        df["city"] = df.apply(lambda r: state_city_mode.get(r["state"], "Metro Area") if pd.isnull(r["city"]) else r["city"], axis=1)
        cleaning_steps_performed.append(f"Imputed {nulls_in_city} missing city values using state modal locations.")

    # Discount imputation: missing discount defaults to 0.0
    nulls_in_disc = int(df["discount"].isnull().sum())
    if nulls_in_disc > 0:
        df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0.0)
        cleaning_steps_performed.append(f"Imputed {nulls_in_disc} missing discounts with default 0.0.")
    else:
        df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0.0)

    # Unit price validation
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df = df.dropna(subset=["unit_price"])

    # Quantity validation & Outlier treatment
    # Remove negative return quantities or erroneous 999 values
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    invalid_qty_count = int(((df["quantity"] <= 0) | (df["quantity"] > 50)).sum())
    if invalid_qty_count > 0:
        # Cap or drop: drop negative quantities as non-standard entries, cap high quantities
        df = df[df["quantity"] > 0]
        df.loc[df["quantity"] > 50, "quantity"] = 10
        cleaning_steps_performed.append(f"Handled {invalid_qty_count} quantity anomalies (filtered negatives, capped extreme typos at 10).")

    df["quantity"] = df["quantity"].astype(int)

    # Profit calculation & imputation
    df["profit"] = pd.to_numeric(df["profit"], errors="coerce")
    nulls_in_profit = int(df["profit"].isnull().sum())
    if nulls_in_profit > 0:
        # Reconstruct estimated profit: Assume standard cost ratio of 0.70 of unit price
        estimated_profit = df["quantity"] * df["unit_price"] * (1.0 - df["discount"]) - (df["quantity"] * df["unit_price"] * 0.70)
        df["profit"] = df["profit"].fillna(estimated_profit.round(2))
        cleaning_steps_performed.append(f"Reconstructed {nulls_in_profit} missing profit values based on cost models.")

    # Step 4: Parse & enforce Datetime
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date"])
    df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")

    # Step 5: Compute derived financial metrics
    df["gross_sales"] = (df["quantity"] * df["unit_price"]).round(2)
    df["discount_amount"] = (df["gross_sales"] * df["discount"]).round(2)
    df["net_sales"] = (df["gross_sales"] - df["discount_amount"]).round(2)
    df["profit_margin"] = np.where(df["net_sales"] > 0, (df["profit"] / df["net_sales"]).round(4), 0.0)

    # Clean up customer segment defaults
    df["segment"] = df["segment"].fillna("Consumer")

    final_rows = len(df)
    final_cols = len(df.columns)
    final_nulls = df.isnull().sum().to_dict()

    # Step 6: Assemble Comprehensive Audit Log
    audit_log = {
        "timestamp": pd.Timestamp.now().isoformat(),
        "input_file": str(input_path),
        "output_file": str(output_path),
        "initial_rows": initial_rows,
        "final_rows": final_rows,
        "rows_removed": initial_rows - final_rows,
        "retention_rate_pct": round((final_rows / initial_rows) * 100.0, 2),
        "initial_duplicates": initial_duplicates,
        "duplicates_removed": dups_removed,
        "initial_nulls": {k: int(v) for k, v in initial_nulls.items() if v > 0},
        "final_nulls": {k: int(v) for k, v in final_nulls.items() if v > 0},
        "cleaning_actions": cleaning_steps_performed,
        "financial_summary": {
            "total_net_sales": round(float(df["net_sales"].sum()), 2),
            "total_profit": round(float(df["profit"].sum()), 2),
            "overall_profit_margin_pct": round(float((df["profit"].sum() / df["net_sales"].sum()) * 100.0), 2),
            "total_quantity_sold": int(df["quantity"].sum()),
            "unique_orders": int(df["order_id"].nunique()),
            "unique_customers": int(df["customer_id"].nunique()),
            "date_range_start": str(df["order_date"].min()),
            "date_range_end": str(df["order_date"].max())
        }
    }

    # Save cleaned CSV
    df.to_csv(output_path, index=False)
    logger.info(f"Cleaned dataset saved to: {output_path} ({final_rows} rows)")

    # Save log JSON
    with open(log_json_path, "w", encoding="utf-8") as f:
        json.dump(audit_log, f, indent=4)
    logger.info(f"Audit log saved to: {log_json_path}")

    # Save log CSV for reporting table
    log_rows = [
        {"Metric": "Raw Records Loaded", "Value": initial_rows},
        {"Metric": "Duplicate Records Dropped", "Value": dups_removed},
        {"Metric": "Missing Cities Imputed", "Value": nulls_in_city},
        {"Metric": "Missing Discounts Imputed (to 0.0)", "Value": nulls_in_disc},
        {"Metric": "Missing Profits Reconstructed", "Value": nulls_in_profit},
        {"Metric": "Quantity Anomalies Treated", "Value": invalid_qty_count},
        {"Metric": "Final Cleaned Records", "Value": final_rows},
        {"Metric": "Data Retention Rate", "Value": f"{audit_log['retention_rate_pct']}%"},
        {"Metric": "Total Orders Count", "Value": audit_log["financial_summary"]["unique_orders"]},
        {"Metric": "Total Customer Pool", "Value": audit_log["financial_summary"]["unique_customers"]},
        {"Metric": "Total Cleaned Revenue", "Value": f"${audit_log['financial_summary']['total_net_sales']:,.2f}"},
        {"Metric": "Total Cleaned Profit", "Value": f"${audit_log['financial_summary']['total_profit']:,.2f}"},
        {"Metric": "Overall Margin", "Value": f"{audit_log['financial_summary']['overall_profit_margin_pct']}%"}
    ]
    pd.DataFrame(log_rows).to_csv(log_csv_path, index=False)

    return df, audit_log


if __name__ == "__main__":
    clean_retail_data()
