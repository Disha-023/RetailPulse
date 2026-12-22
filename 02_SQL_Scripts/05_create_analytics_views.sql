-- RetailPulse | 05 - Create analytics KPI reconciliation view
--
-- PURPOSE:
--   Defines `analytics.vw_sales_kpis`, referenced by section F of
--   `04_data_quality_checks.sql`.
--
-- EXECUTION ORDER:
--   Run after `01_create_analytics_schema.sql`, `02_load_dimension_tables.sql`,
--   and `03_load_fact_sales.sql`, and BEFORE `04_data_quality_checks.sql`.
--
-- GRAIN & DOUBLE-COUNTING PROTECTION:
--   * `analytics.fact_sales` has grain = one row per transaction item (`line_id`).
--   * All dimension joins below are strict many-to-one joins on primary keys
--     (`dim_product.product_id`, `dim_store.store_id`, `dim_date.date`, and
--     `dim_promotion.promo_id` via LEFT JOIN), guaranteeing zero row fan-out.
--   * Order counts use `COUNT(DISTINCT fs.order_id)` so multi-item orders are
--     never double-counted.
--
-- METRIC DEFINITIONS (completed orders only, USD; matches Python & Power BI):
--   * gross_sales_usd = SUM(quantity * unit_price_usd)
--   * net_sales_usd   = SUM(quantity * unit_price_usd - discount_usd - refund_usd)
--   * net_cogs_usd    = SUM((quantity - returned_qty) * unit_cost_usd)
--   * gross_profit_usd = net_sales_usd - net_cogs_usd
--   * units_sold      = SUM(quantity)  (gross units ordered on completed orders)
--   * net_units       = SUM(quantity - returned_qty)
--   * gross_margin_pct = (gross_profit_usd / net_sales_usd) * 100
--   * average_order_value_usd = net_sales_usd / COUNT(DISTINCT order_id)

CREATE OR REPLACE VIEW analytics.vw_sales_kpis AS
WITH completed_sales AS (
    SELECT
        fs.line_id,
        fs.order_id,
        fs.customer_id,
        fs.product_id,
        fs.store_id,
        dd.date AS order_date,
        fs.promo_id,
        fs.quantity,
        fs.returned_qty,
        (fs.quantity - fs.returned_qty) AS net_qty,
        (fs.quantity * fs.unit_price_usd) AS line_gross_sales_usd,
        fs.discount_usd,
        fs.refund_usd,
        (fs.quantity * fs.unit_price_usd - fs.discount_usd - fs.refund_usd) AS line_net_sales_usd,
        ((fs.quantity - fs.returned_qty) * fs.unit_cost_usd) AS line_net_cogs_usd
    FROM analytics.fact_sales fs
    INNER JOIN analytics.dim_product dp
        ON dp.product_id = fs.product_id
    INNER JOIN analytics.dim_store ds
        ON ds.store_id = fs.store_id
    INNER JOIN analytics.dim_date dd
        ON dd.date = fs.ordered_on
    LEFT JOIN analytics.dim_promotion dpr
        ON dpr.promo_id = fs.promo_id
    WHERE LOWER(TRIM(fs.status)) = 'completed'
),
totals AS (
    SELECT
        COUNT(DISTINCT order_id) AS completed_orders,
        COUNT(line_id) AS line_items,
        COUNT(DISTINCT customer_id) AS unique_customers,
        COUNT(DISTINCT product_id) AS unique_skus,
        MIN(order_date) AS period_start,
        MAX(order_date) AS period_end,
        COALESCE(SUM(quantity), 0) AS units_sold,
        COALESCE(SUM(returned_qty), 0) AS returned_units,
        COALESCE(SUM(net_qty), 0) AS net_units,
        COALESCE(SUM(line_gross_sales_usd), 0::NUMERIC) AS gross_sales_usd,
        COALESCE(SUM(discount_usd), 0::NUMERIC) AS total_discount_usd,
        COALESCE(SUM(refund_usd), 0::NUMERIC) AS total_refund_usd,
        COALESCE(SUM(line_net_sales_usd), 0::NUMERIC) AS net_sales_usd,
        COALESCE(SUM(line_net_cogs_usd), 0::NUMERIC) AS net_cogs_usd,
        COALESCE(SUM(line_net_sales_usd - line_net_cogs_usd), 0::NUMERIC) AS gross_profit_usd
    FROM completed_sales
)
SELECT
    completed_orders,
    line_items,
    unique_customers,
    unique_skus,
    period_start,
    period_end,
    units_sold,
    returned_units,
    net_units,
    ROUND(gross_sales_usd, 2) AS gross_sales_usd,
    ROUND(total_discount_usd, 2) AS total_discount_usd,
    ROUND(total_refund_usd, 2) AS total_refund_usd,
    ROUND(net_sales_usd, 2) AS net_sales_usd,
    ROUND(net_cogs_usd, 2) AS net_cogs_usd,
    ROUND(gross_profit_usd, 2) AS gross_profit_usd,
    ROUND(
        CASE
            WHEN net_sales_usd = 0 THEN NULL
            ELSE (gross_profit_usd / net_sales_usd) * 100
        END,
        2
    ) AS gross_margin_pct,
    ROUND(
        CASE
            WHEN completed_orders = 0 THEN NULL
            ELSE net_sales_usd / completed_orders
        END,
        2
    ) AS average_order_value_usd,
    ROUND(
        CASE
            WHEN units_sold = 0 THEN NULL
            ELSE (returned_units::NUMERIC / units_sold) * 100
        END,
        2
    ) AS return_rate_pct
FROM totals;
