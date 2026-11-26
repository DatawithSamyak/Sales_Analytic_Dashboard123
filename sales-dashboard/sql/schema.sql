-- ==============================================================================
-- Retail Sales Intelligence Database - Star Schema DDL
-- Database: SQLite 3
-- Schema Design: Kimball Dimensional Modeling (Star Schema)
-- ==============================================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------------------------
-- 1. Dimension: Date (dim_date)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_date (
    date_key        INTEGER PRIMARY KEY, -- e.g. 20230115
    full_date       TEXT NOT NULL UNIQUE, -- YYYY-MM-DD
    year            INTEGER NOT NULL,
    quarter         INTEGER NOT NULL,    -- 1, 2, 3, 4
    quarter_name    TEXT NOT NULL,       -- Q1, Q2, Q3, Q4
    month           INTEGER NOT NULL,    -- 1 - 12
    month_name      TEXT NOT NULL,       -- January, February, etc.
    day             INTEGER NOT NULL,    -- 1 - 31
    day_of_week     INTEGER NOT NULL,    -- 0=Monday, 6=Sunday
    day_name        TEXT NOT NULL,       -- Monday, Tuesday, etc.
    is_weekend      INTEGER NOT NULL     -- 0 = Weekday, 1 = Weekend
);

CREATE INDEX IF NOT EXISTS idx_dim_date_full_date ON dim_date(full_date);
CREATE INDEX IF NOT EXISTS idx_dim_date_year_month ON dim_date(year, month);

-- ------------------------------------------------------------------------------
-- 2. Dimension: Customer (dim_customer)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key    INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id     TEXT NOT NULL UNIQUE,
    customer_name   TEXT NOT NULL,
    segment         TEXT NOT NULL,
    created_at      TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_dim_customer_id ON dim_customer(customer_id);
CREATE INDEX IF NOT EXISTS idx_dim_customer_segment ON dim_customer(segment);

-- ------------------------------------------------------------------------------
-- 3. Dimension: Product (dim_product)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_product (
    product_key     INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name    TEXT NOT NULL UNIQUE,
    category        TEXT NOT NULL,
    sub_category    TEXT NOT NULL,
    cost_price      REAL,
    created_at      TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_dim_product_category ON dim_product(category);
CREATE INDEX IF NOT EXISTS idx_dim_product_sub_category ON dim_product(sub_category);

-- ------------------------------------------------------------------------------
-- 4. Dimension: Location (dim_location)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_location (
    location_key    INTEGER PRIMARY KEY AUTOINCREMENT,
    city            TEXT NOT NULL,
    state           TEXT NOT NULL,
    region          TEXT NOT NULL,
    country         TEXT NOT NULL DEFAULT 'United States',
    UNIQUE(city, state, region)
);

CREATE INDEX IF NOT EXISTS idx_dim_location_region ON dim_location(region);
CREATE INDEX IF NOT EXISTS idx_dim_location_state ON dim_location(state);

-- ------------------------------------------------------------------------------
-- 5. Fact Table: Sales (fact_sales)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fact_sales (
    sales_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        TEXT NOT NULL,
    order_date      TEXT NOT NULL,       -- Denormalized for fast filtering YYYY-MM-DD
    order_date_key  INTEGER NOT NULL,
    customer_key    INTEGER NOT NULL,
    product_key     INTEGER NOT NULL,
    location_key    INTEGER NOT NULL,
    quantity        INTEGER NOT NULL CHECK(quantity > 0),
    unit_price      REAL NOT NULL CHECK(unit_price >= 0),
    discount        REAL NOT NULL DEFAULT 0.0 CHECK(discount >= 0.0 AND discount <= 1.0),
    gross_sales     REAL NOT NULL,
    discount_amount REAL NOT NULL,
    net_sales       REAL NOT NULL,
    profit          REAL NOT NULL,
    profit_margin   REAL NOT NULL,
    FOREIGN KEY (order_date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (customer_key)   REFERENCES dim_customer(customer_key),
    FOREIGN KEY (product_key)    REFERENCES dim_product(product_key),
    FOREIGN KEY (location_key)   REFERENCES dim_location(location_key)
);

-- Fact table performance indexes
CREATE INDEX IF NOT EXISTS idx_fact_sales_order_date ON fact_sales(order_date);
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_key ON fact_sales(order_date_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_customer ON fact_sales(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_product ON fact_sales(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_location ON fact_sales(location_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_order_id ON fact_sales(order_id);

-- ------------------------------------------------------------------------------
-- 6. Analytical Views
-- ------------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_sales_details AS
SELECT 
    f.sales_id,
    f.order_id,
    f.order_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    c.customer_id,
    c.customer_name,
    c.segment,
    p.product_name,
    p.category,
    p.sub_category,
    l.city,
    l.state,
    l.region,
    f.quantity,
    f.unit_price,
    f.discount,
    f.gross_sales,
    f.discount_amount,
    f.net_sales,
    f.profit,
    f.profit_margin
FROM fact_sales f
JOIN dim_date d     ON f.order_date_key = d.date_key
JOIN dim_customer c ON f.customer_key = c.customer_key
JOIN dim_product p  ON f.product_key = p.product_key
JOIN dim_location l ON f.location_key = l.location_key;
