"""
db.py
Database management and star schema ETL pipeline for the Retail Sales Intelligence Platform.
Builds the dimensional star schema in SQLite, loads cleaned transaction records,
and exposes high-performance querying utilities with optional caching.
"""

import os
import sqlite3
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "retail_sales.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"
CLEANED_DATA_PATH = BASE_DIR / "data" / "processed" / "cleaned_retail_sales.csv"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Creates a connection to the SQLite database with WAL mode and foreign keys enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.row_factory = sqlite3.Row
    return conn


def init_database(schema_path: Path = SCHEMA_PATH, db_path: Path = DB_PATH) -> None:
    """Executes the DDL schema to create tables, indexes, and views."""
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found at: {schema_path}")
    
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.executescript(schema_sql)
        conn.commit()
    logger.info(f"Database schema initialized successfully at: {db_path}")


def populate_star_schema(
    cleaned_csv_path: Path = CLEANED_DATA_PATH,
    db_path: Path = DB_PATH
) -> Dict[str, int]:
    """
    Transforms flat cleaned CSV data into the Kimball Star Schema:
    - dim_date
    - dim_customer
    - dim_product
    - dim_location
    - fact_sales
    """
    if not cleaned_csv_path.exists():
        raise FileNotFoundError(f"Cleaned CSV file not found at: {cleaned_csv_path}")

    logger.info("Starting Star Schema ETL pipeline...")
    df = pd.read_csv(cleaned_csv_path)

    # 1. Populate dim_date
    df["order_date_dt"] = pd.to_datetime(df["order_date"])
    min_date = df["order_date_dt"].min()
    max_date = df["order_date_dt"].max()
    date_range = pd.date_range(start=min_date, end=max_date, freq="D")
    
    date_records = []
    for d in date_range:
        date_records.append({
            "date_key": int(d.strftime("%Y%m%d")),
            "full_date": d.strftime("%Y-%m-%d"),
            "year": int(d.year),
            "quarter": int(d.quarter),
            "quarter_name": f"Q{d.quarter}",
            "month": int(d.month),
            "month_name": d.strftime("%B"),
            "day": int(d.day),
            "day_of_week": int(d.day_of_week),
            "day_name": d.strftime("%A"),
            "is_weekend": 1 if d.day_of_week >= 5 else 0
        })
    df_dim_date = pd.DataFrame(date_records)

    # 2. Populate dim_customer
    df_dim_customer = df[["customer_id", "customer_name", "segment"]].drop_duplicates(subset=["customer_id"]).reset_index(drop=True)

    # 3. Populate dim_product
    df_dim_product = df[["product", "category", "sub_category"]].drop_duplicates(subset=["product"]).reset_index(drop=True)
    df_dim_product = df_dim_product.rename(columns={"product": "product_name"})
    # Compute median unit price for approximate base cost reference
    prod_prices = df.groupby("product")["unit_price"].median().to_dict()
    df_dim_product["cost_price"] = df_dim_product["product_name"].map(lambda p: round(prod_prices.get(p, 10.0) * 0.70, 2))

    # 4. Populate dim_location
    df_dim_location = df[["city", "state", "region"]].drop_duplicates().reset_index(drop=True)
    df_dim_location["country"] = "United States"

    # Insert dimensions and retrieve generated keys
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM fact_sales;")
        cursor.execute("DELETE FROM dim_date;")
        cursor.execute("DELETE FROM dim_customer;")
        cursor.execute("DELETE FROM dim_product;")
        cursor.execute("DELETE FROM dim_location;")
        conn.commit()

        # Insert dim_date
        df_dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        logger.info(f"Loaded {len(df_dim_date)} rows into dim_date")

        # Insert dim_customer
        df_dim_customer.to_sql("dim_customer", conn, if_exists="append", index=False)
        logger.info(f"Loaded {len(df_dim_customer)} rows into dim_customer")

        # Insert dim_product
        df_dim_product.to_sql("dim_product", conn, if_exists="append", index=False)
        logger.info(f"Loaded {len(df_dim_product)} rows into dim_product")

        # Insert dim_location
        df_dim_location.to_sql("dim_location", conn, if_exists="append", index=False)
        logger.info(f"Loaded {len(df_dim_location)} rows into dim_location")

        # Load surrogate key lookup maps
        cust_map = pd.read_sql("SELECT customer_id, customer_key FROM dim_customer", conn).set_index("customer_id")["customer_key"].to_dict()
        prod_map = pd.read_sql("SELECT product_name, product_key FROM dim_product", conn).set_index("product_name")["product_key"].to_dict()
        
        loc_df = pd.read_sql("SELECT location_key, city, state, region FROM dim_location", conn)
        loc_map = loc_df.set_index(["city", "state", "region"])["location_key"].to_dict()

        # 5. Build fact_sales
        df_fact = pd.DataFrame()
        df_fact["order_id"] = df["order_id"]
        df_fact["order_date"] = df["order_date"]
        df_fact["order_date_key"] = df["order_date_dt"].dt.strftime("%Y%m%d").astype(int)
        df_fact["customer_key"] = df["customer_id"].map(cust_map)
        df_fact["product_key"] = df["product"].map(prod_map)
        
        # Map location key
        df_fact["location_key"] = [
            loc_map.get((r.city, r.state, r.region), 1)
            for r in df[["city", "state", "region"]].itertuples()
        ]
        
        df_fact["quantity"] = df["quantity"]
        df_fact["unit_price"] = df["unit_price"]
        df_fact["discount"] = df["discount"]
        df_fact["gross_sales"] = df["gross_sales"]
        df_fact["discount_amount"] = df["discount_amount"]
        df_fact["net_sales"] = df["net_sales"]
        df_fact["profit"] = df["profit"]
        df_fact["profit_margin"] = df["profit_margin"]

        # Insert fact_sales in batches
        df_fact.to_sql("fact_sales", conn, if_exists="append", index=False, chunksize=10000)
        logger.info(f"Loaded {len(df_fact)} rows into fact_sales")

    counts = {
        "dim_date": len(df_dim_date),
        "dim_customer": len(df_dim_customer),
        "dim_product": len(df_dim_product),
        "dim_location": len(df_dim_location),
        "fact_sales": len(df_fact)
    }
    return counts


def run_query(sql: str, params: Optional[List[Any]] = None, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Executes a SQL query against the SQLite database and returns a pandas DataFrame."""
    with get_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def load_fact_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    regions: Optional[List[str]] = None,
    categories: Optional[List[str]] = None,
    segments: Optional[List[str]] = None,
    db_path: Path = DB_PATH
) -> pd.DataFrame:
    """
    Loads filtered transactional dataset from v_sales_details view with high performance.
    """
    query = ["SELECT * FROM v_sales_details WHERE 1=1"]
    params = []

    if start_date:
        query.append("AND order_date >= ?")
        params.append(start_date)
    if end_date:
        query.append("AND order_date <= ?")
        params.append(end_date)
    if regions:
        placeholders = ",".join("?" for _ in regions)
        query.append(f"AND region IN ({placeholders})")
        params.extend(regions)
    if categories:
        placeholders = ",".join("?" for _ in categories)
        query.append(f"AND category IN ({placeholders})")
        params.extend(categories)
    if segments:
        placeholders = ",".join("?" for _ in segments)
        query.append(f"AND segment IN ({placeholders})")
        params.extend(segments)

    sql_stmt = " ".join(query)
    df = run_query(sql_stmt, params=params, db_path=db_path)
    if "product_name" in df.columns and "product" not in df.columns:
        df["product"] = df["product_name"]
    elif "product" in df.columns and "product_name" not in df.columns:
        df["product_name"] = df["product"]
    return df


if __name__ == "__main__":
    init_database()
    counts = populate_star_schema()
    print("ETL Completed successfully! Record counts:", counts)
