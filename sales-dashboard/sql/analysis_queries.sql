-- ==============================================================================
-- Retail Sales Intelligence Platform: Advanced SQL Analytics Portfolio
-- 16 Comprehensive Queries: CTEs, Window Functions, Running Totals, YoY & MoM Growth
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- Query 1: Category & Sub-Category Financial Overview
-- Aggregates Revenue, Profit, Volume, and Overall Profit Margin
-- ------------------------------------------------------------------------------
SELECT 
    p.category,
    p.sub_category,
    COUNT(DISTINCT f.order_id) AS total_orders,
    SUM(f.quantity) AS total_units_sold,
    ROUND(SUM(f.net_sales), 2) AS total_revenue,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND((SUM(f.profit) / SUM(f.net_sales)) * 100.0, 2) AS profit_margin_pct,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category, p.sub_category
ORDER BY total_revenue DESC;

-- ------------------------------------------------------------------------------
-- Query 2: Monthly Sales Trend with MoM Growth Rate using LAG()
-- Analyzes monthly performance momentum across all operating years
-- ------------------------------------------------------------------------------
WITH monthly_sales AS (
    SELECT 
        d.year,
        d.month,
        d.month_name,
        ROUND(SUM(f.net_sales), 2) AS monthly_revenue,
        ROUND(SUM(f.profit), 2) AS monthly_profit,
        COUNT(DISTINCT f.order_id) AS order_count
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.month, d.month_name
)
SELECT 
    year,
    month,
    month_name,
    monthly_revenue,
    monthly_profit,
    order_count,
    LAG(monthly_revenue, 1) OVER (ORDER BY year, month) AS prev_month_revenue,
    ROUND(
        ((monthly_revenue - LAG(monthly_revenue, 1) OVER (ORDER BY year, month)) 
         / LAG(monthly_revenue, 1) OVER (ORDER BY year, month)) * 100.0, 
        2
    ) AS mom_revenue_growth_pct
FROM monthly_sales
ORDER BY year, month;

-- ------------------------------------------------------------------------------
-- Query 3: Year-over-Year (YoY) Category Growth Comparison
-- Compares annual revenue performance and growth trajectory by category
-- ------------------------------------------------------------------------------
WITH yearly_cat_sales AS (
    SELECT 
        d.year,
        p.category,
        ROUND(SUM(f.net_sales), 2) AS annual_revenue,
        ROUND(SUM(f.profit), 2) AS annual_profit
    FROM fact_sales f
    JOIN dim_date d    ON f.order_date_key = d.date_key
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY d.year, p.category
)
SELECT 
    curr.category,
    curr.year,
    curr.annual_revenue,
    prev.annual_revenue AS prev_year_revenue,
    ROUND(
        ((curr.annual_revenue - prev.annual_revenue) / prev.annual_revenue) * 100.0,
        2
    ) AS yoy_revenue_growth_pct,
    curr.annual_profit
FROM yearly_cat_sales curr
LEFT JOIN yearly_cat_sales prev 
    ON curr.category = prev.category 
    AND curr.year = prev.year + 1
ORDER BY curr.category, curr.year;

-- ------------------------------------------------------------------------------
-- Query 4: Running Cumulative Revenue by Month Across All Years
-- Uses SUM() OVER (ORDER BY date) window function for cumulative revenue curve
-- ------------------------------------------------------------------------------
WITH monthly_agg AS (
    SELECT 
        d.year,
        d.month,
        printf('%04d-%02d', d.year, d.month) AS year_month,
        ROUND(SUM(f.net_sales), 2) AS monthly_revenue
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.month
)
SELECT 
    year_month,
    monthly_revenue,
    ROUND(SUM(monthly_revenue) OVER (ORDER BY year_month), 2) AS cumulative_running_revenue
FROM monthly_agg
ORDER BY year_month;

-- ------------------------------------------------------------------------------
-- Query 5: Top 10 High-Value Customers by Spend & Frequency
-- Identifies VIP patrons driving top-line revenue
-- ------------------------------------------------------------------------------
SELECT 
    c.customer_id,
    c.customer_name,
    c.segment,
    COUNT(DISTINCT f.order_id) AS total_orders,
    SUM(f.quantity) AS total_items_purchased,
    ROUND(SUM(f.net_sales), 2) AS total_lifetime_spend,
    ROUND(SUM(f.profit), 2) AS total_profit_generated,
    ROUND(AVG(f.net_sales), 2) AS avg_order_item_value,
    MAX(f.order_date) AS last_order_date
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.customer_id, c.customer_name, c.segment
ORDER BY total_lifetime_spend DESC
LIMIT 10;

-- ------------------------------------------------------------------------------
-- Query 6: Customer RFM Baseline Metrics (Recency, Frequency, Monetary)
-- Computes raw RFM components for customer segmentation
-- ------------------------------------------------------------------------------
WITH max_date AS (
    SELECT MAX(order_date) AS anchor_date FROM fact_sales
),
rfm_raw AS (
    SELECT 
        c.customer_id,
        c.customer_name,
        c.segment,
        CAST((julianday(m.anchor_date) - julianday(MAX(f.order_date))) AS INTEGER) AS recency_days,
        COUNT(DISTINCT f.order_id) AS frequency_orders,
        ROUND(SUM(f.net_sales), 2) AS monetary_spend
    FROM fact_sales f
    JOIN dim_customer c ON f.customer_key = c.customer_key
    CROSS JOIN max_date m
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id,
    customer_name,
    segment,
    recency_days,
    frequency_orders,
    monetary_spend,
    ROUND(monetary_spend / frequency_orders, 2) AS avg_basket_size
FROM rfm_raw
ORDER BY monetary_spend DESC;

-- ------------------------------------------------------------------------------
-- Query 7: Regional Performance Ranking via DENSE_RANK()
-- Ranks geographic regions by profitability and sales volume
-- ------------------------------------------------------------------------------
SELECT 
    l.region,
    COUNT(DISTINCT f.order_id) AS order_volume,
    ROUND(SUM(f.net_sales), 2) AS total_revenue,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND((SUM(f.profit) / SUM(f.net_sales)) * 100.0, 2) AS profit_margin_pct,
    DENSE_RANK() OVER (ORDER BY SUM(f.net_sales) DESC) AS revenue_rank,
    DENSE_RANK() OVER (ORDER BY SUM(f.profit) DESC) AS profit_rank
FROM fact_sales f
JOIN dim_location l ON f.location_key = l.location_key
GROUP BY l.region
ORDER BY revenue_rank;

-- ------------------------------------------------------------------------------
-- Query 8: Loss-Making Discount Analysis (Discount Band Elasticity)
-- Demonstrates the destruction of margin when discounts exceed 20%
-- ------------------------------------------------------------------------------
SELECT 
    CASE 
        WHEN f.discount = 0.0 THEN '0% (Full Price)'
        WHEN f.discount <= 0.15 THEN '1% - 15% (Low Discount)'
        WHEN f.discount <= 0.25 THEN '16% - 25% (Moderate)'
        WHEN f.discount <= 0.40 THEN '26% - 40% (Deep Discount)'
        ELSE '41%+ (Heavy Clearance)'
    END AS discount_tier,
    COUNT(*) AS total_line_items,
    ROUND(SUM(f.net_sales), 2) AS total_revenue,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND((SUM(f.profit) / SUM(f.net_sales)) * 100.0, 2) AS profit_margin_pct,
    SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) AS loss_making_transactions_count,
    ROUND(SUM(CASE WHEN f.profit < 0 THEN f.profit ELSE 0 END), 2) AS total_losses_incurred
FROM fact_sales f
GROUP BY discount_tier
ORDER BY MIN(f.discount);

-- ------------------------------------------------------------------------------
-- Query 9: Rolling 3-Month Moving Average of Sales
-- Smooths short-term fluctuations to observe underlying growth trend
-- ------------------------------------------------------------------------------
WITH monthly_rev AS (
    SELECT 
        d.year,
        d.month,
        printf('%04d-%02d', d.year, d.month) AS year_month,
        ROUND(SUM(f.net_sales), 2) AS monthly_revenue
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.month
)
SELECT 
    year_month,
    monthly_revenue,
    ROUND(
        AVG(monthly_revenue) OVER (
            ORDER BY year_month 
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 
        2
    ) AS rolling_3m_avg_revenue
FROM monthly_rev
ORDER BY year_month;

-- ------------------------------------------------------------------------------
-- Query 10: Top Performing Sub-Category in Each Region via ROW_NUMBER()
-- Partitions by geographic territory to find local market leaders
-- ------------------------------------------------------------------------------
WITH regional_subcats AS (
    SELECT 
        l.region,
        p.category,
        p.sub_category,
        ROUND(SUM(f.net_sales), 2) AS region_revenue,
        ROUND(SUM(f.profit), 2) AS region_profit,
        ROW_NUMBER() OVER (
            PARTITION BY l.region 
            ORDER BY SUM(f.net_sales) DESC
        ) AS rank_in_region
    FROM fact_sales f
    JOIN dim_location l ON f.location_key = l.location_key
    JOIN dim_product p  ON f.product_key = p.product_key
    GROUP BY l.region, p.category, p.sub_category
)
SELECT 
    region,
    rank_in_region,
    category,
    sub_category,
    region_revenue,
    region_profit
FROM regional_subcats
WHERE rank_in_region <= 3
ORDER BY region, rank_in_region;

-- ------------------------------------------------------------------------------
-- Query 11: Pareto Principle 80/20 Analysis (Cumulative Revenue Share)
-- Calculates running percentage of revenue across products
-- ------------------------------------------------------------------------------
WITH prod_rev AS (
    SELECT 
        p.product_name,
        p.category,
        ROUND(SUM(f.net_sales), 2) AS prod_revenue
    FROM fact_sales f
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.product_name, p.category
),
total_pool AS (
    SELECT SUM(prod_revenue) AS grand_total_revenue FROM prod_rev
),
ranked_prods AS (
    SELECT 
        pr.product_name,
        pr.category,
        pr.prod_revenue,
        SUM(pr.prod_revenue) OVER (ORDER BY pr.prod_revenue DESC) AS running_prod_revenue,
        tp.grand_total_revenue
    FROM prod_rev pr
    CROSS JOIN total_pool tp
)
SELECT 
    product_name,
    category,
    prod_revenue,
    running_prod_revenue,
    ROUND((running_prod_revenue / grand_total_revenue) * 100.0, 2) AS cumulative_revenue_pct,
    CASE 
        WHEN (running_prod_revenue / grand_total_revenue) <= 0.80 THEN 'Top 80% Core Driver'
        ELSE 'Long Tail 20%'
    END AS pareto_classification
FROM ranked_prods
ORDER BY prod_revenue DESC;

-- ------------------------------------------------------------------------------
-- Query 12: Customer Cohort First-Purchase Acquisition & Retention
-- Groups customers by their initial acquisition month
-- ------------------------------------------------------------------------------
WITH cust_first_purchase AS (
    SELECT 
        customer_key,
        MIN(order_date) AS first_date,
        strftime('%Y-%m', MIN(order_date)) AS cohort_month
    FROM fact_sales
    GROUP BY customer_key
)
SELECT 
    cfp.cohort_month,
    COUNT(DISTINCT cfp.customer_key) AS new_customers_acquired,
    ROUND(SUM(f.net_sales), 2) AS cohort_lifetime_revenue,
    ROUND(AVG(f.net_sales), 2) AS avg_spend_per_transaction
FROM cust_first_purchase cfp
JOIN fact_sales f ON cfp.customer_key = f.customer_key
GROUP BY cfp.cohort_month
ORDER BY cfp.cohort_month;

-- ------------------------------------------------------------------------------
-- Query 13: Customer Segment Economic Contribution & AOV
-- Assesses Consumer vs Corporate vs Home Office value drivers
-- ------------------------------------------------------------------------------
SELECT 
    c.segment,
    COUNT(DISTINCT c.customer_key) AS unique_customers,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(SUM(f.net_sales), 2) AS total_revenue,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.net_sales) / COUNT(DISTINCT f.order_id), 2) AS avg_order_value_aov,
    ROUND(SUM(f.net_sales) / COUNT(DISTINCT c.customer_key), 2) AS revenue_per_customer,
    ROUND((SUM(f.profit) / SUM(f.net_sales)) * 100.0, 2) AS segment_profit_margin_pct
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.segment
ORDER BY total_revenue DESC;

-- ------------------------------------------------------------------------------
-- Query 14: State-Level Profitability & Market Penetration
-- Filters for top 15 states by volume and flags margin risks
-- ------------------------------------------------------------------------------
SELECT 
    l.state,
    l.region,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(SUM(f.net_sales), 2) AS state_revenue,
    ROUND(SUM(f.profit), 2) AS state_profit,
    ROUND((SUM(f.profit) / SUM(f.net_sales)) * 100.0, 2) AS state_margin_pct,
    ROUND(AVG(f.discount) * 100.0, 2) AS state_avg_discount
FROM fact_sales f
JOIN dim_location l ON f.location_key = l.location_key
GROUP BY l.state, l.region
ORDER BY state_revenue DESC
LIMIT 15;

-- ------------------------------------------------------------------------------
-- Query 15: Worst 10 Loss-Making Products
-- Uncovers items with severe negative cumulative profit
-- ------------------------------------------------------------------------------
SELECT 
    p.product_name,
    p.category,
    p.sub_category,
    COUNT(*) AS total_sales_events,
    SUM(f.quantity) AS total_units_sold,
    ROUND(SUM(f.net_sales), 2) AS total_revenue,
    ROUND(SUM(f.profit), 2) AS net_profit_or_loss,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_name, p.category, p.sub_category
HAVING net_profit_or_loss < 0
ORDER BY net_profit_or_loss ASC
LIMIT 10;

-- ------------------------------------------------------------------------------
-- Query 16: Quarter-over-Quarter (QoQ) Growth Momentum
-- Measures executive quarter progression across the enterprise
-- ------------------------------------------------------------------------------
WITH quarterly_metrics AS (
    SELECT 
        d.year,
        d.quarter,
        printf('%04d-Q%d', d.year, d.quarter) AS year_quarter,
        ROUND(SUM(f.net_sales), 2) AS quarterly_revenue,
        ROUND(SUM(f.profit), 2) AS quarterly_profit
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.quarter
)
SELECT 
    year_quarter,
    quarterly_revenue,
    quarterly_profit,
    LAG(quarterly_revenue, 1) OVER (ORDER BY year_quarter) AS prev_quarter_revenue,
    ROUND(
        ((quarterly_revenue - LAG(quarterly_revenue, 1) OVER (ORDER BY year_quarter)) 
         / LAG(quarterly_revenue, 1) OVER (ORDER BY year_quarter)) * 100.0,
        2
    ) AS qoq_revenue_growth_pct
FROM quarterly_metrics
ORDER BY year_quarter;
