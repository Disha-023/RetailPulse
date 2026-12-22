-- RetailPulse | 04 - Data quality and reconciliation checks
-- Run after scripts 01, 02 and 03.

-- A. Source and transformed row counts
SELECT 'raw.transactions' AS table_name, COUNT(*) AS row_count FROM raw.transactions
UNION ALL
SELECT 'raw.transaction_items', COUNT(*) FROM raw.transaction_items
UNION ALL
SELECT 'raw.products', COUNT(*) FROM raw.products
UNION ALL
SELECT 'raw.stores', COUNT(*) FROM raw.stores
UNION ALL
SELECT 'raw.calendar', COUNT(*) FROM raw.calendar
UNION ALL
SELECT 'raw.promotions', COUNT(*) FROM raw.promotions
UNION ALL
SELECT 'analytics.dim_product', COUNT(*) FROM analytics.dim_product
UNION ALL
SELECT 'analytics.dim_store', COUNT(*) FROM analytics.dim_store
UNION ALL
SELECT 'analytics.dim_date', COUNT(*) FROM analytics.dim_date
UNION ALL
SELECT 'analytics.dim_promotion', COUNT(*) FROM analytics.dim_promotion
UNION ALL
SELECT 'analytics.fact_sales', COUNT(*) FROM analytics.fact_sales;

-- B. Fact table uniqueness and coverage
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT line_id) AS unique_lines,
    COUNT(DISTINCT order_id) AS unique_orders,
    COUNT(DISTINCT product_id) AS unique_products,
    COUNT(DISTINCT store_id) AS unique_stores
FROM analytics.fact_sales;

-- C. Duplicate-key checks in raw tables (each query should return zero rows)
SELECT order_id, COUNT(*) FROM raw.transactions
GROUP BY order_id HAVING COUNT(*) > 1;

SELECT line_id, COUNT(*) FROM raw.transaction_items
GROUP BY line_id HAVING COUNT(*) > 1;

SELECT product_id, COUNT(*) FROM raw.products
GROUP BY product_id HAVING COUNT(*) > 1;

SELECT store_id, COUNT(*) FROM raw.stores
GROUP BY store_id HAVING COUNT(*) > 1;

SELECT date, COUNT(*) FROM raw.calendar
GROUP BY date HAVING COUNT(*) > 1;

SELECT promo_id, COUNT(*) FROM raw.promotions
GROUP BY promo_id HAVING COUNT(*) > 1;

-- D. Referential-integrity checks (each query should return zero rows)
SELECT ti.order_id
FROM raw.transaction_items ti
LEFT JOIN raw.transactions t ON t.order_id = ti.order_id
WHERE t.order_id IS NULL;

SELECT ti.product_id
FROM raw.transaction_items ti
LEFT JOIN raw.products p ON p.product_id = ti.product_id
WHERE p.product_id IS NULL;

SELECT t.store_id
FROM raw.transactions t
LEFT JOIN raw.stores s ON s.store_id = t.store_id
WHERE s.store_id IS NULL;

SELECT t.ordered_on
FROM raw.transactions t
LEFT JOIN raw.calendar c ON c.date = t.ordered_on
WHERE c.date IS NULL;

SELECT ti.promo_id
FROM raw.transaction_items ti
LEFT JOIN raw.promotions p ON p.promo_id = ti.promo_id
WHERE NULLIF(TRIM(ti.promo_id), '') IS NOT NULL
  AND p.promo_id IS NULL;

-- E. Invalid quantity, returns, discounts, refunds and costs (expect zero)
SELECT
    COUNT(*) FILTER (WHERE quantity <= 0) AS invalid_quantity,
    COUNT(*) FILTER (WHERE returned_qty < 0 OR returned_qty > quantity) AS invalid_returns,
    COUNT(*) FILTER (WHERE discount_usd < 0) AS negative_discount,
    COUNT(*) FILTER (WHERE refund_usd < 0) AS negative_refund,
    COUNT(*) FILTER (WHERE unit_price_usd < 0 OR unit_cost_usd < 0) AS negative_prices_or_costs
FROM analytics.fact_sales;

-- F. KPI reconciliation (completed orders only)
SELECT *
FROM analytics.vw_sales_kpis;
