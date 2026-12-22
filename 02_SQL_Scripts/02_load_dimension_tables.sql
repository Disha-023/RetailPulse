-- RetailPulse | 02 - Load dimension tables from raw source tables
-- Upserts make this script safe to run again after source data changes.

INSERT INTO analytics.dim_product
    (product_id, category, unit_cost_usd, unit_list_price_usd)
SELECT TRIM(product_id), INITCAP(TRIM(category)),
       unit_cost_usd, unit_list_price_usd
FROM raw.products
ON CONFLICT (product_id) DO UPDATE SET
    category = EXCLUDED.category,
    unit_cost_usd = EXCLUDED.unit_cost_usd,
    unit_list_price_usd = EXCLUDED.unit_list_price_usd;

INSERT INTO analytics.dim_store (store_id, region)
SELECT TRIM(store_id), INITCAP(TRIM(region))
FROM raw.stores
ON CONFLICT (store_id) DO UPDATE SET
    region = EXCLUDED.region;

INSERT INTO analytics.dim_date (date, year, month, week_of_year)
SELECT date, year, month, week_of_year
FROM raw.calendar
ON CONFLICT (date) DO UPDATE SET
    year = EXCLUDED.year,
    month = EXCLUDED.month,
    week_of_year = EXCLUDED.week_of_year;

INSERT INTO analytics.dim_promotion
    (promo_id, start_on, end_on, scope, description)
SELECT TRIM(promo_id), start_on, end_on, TRIM(scope), TRIM(description)
FROM raw.promotions
ON CONFLICT (promo_id) DO UPDATE SET
    start_on = EXCLUDED.start_on,
    end_on = EXCLUDED.end_on,
    scope = EXCLUDED.scope,
    description = EXCLUDED.description;
