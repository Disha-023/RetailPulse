-- RetailPulse | 00 - Create raw schema, tables, and CSV ingestion commands
--
-- PURPOSE:
--   Creates the `raw` staging schema matching all six cleaned CSV files inside
--   `01_Raw_Data/` and documents psql `\copy` commands to ingest them.
--
-- EXECUTION ORDER (run from the project root directory using psql):
--   1. 02_SQL_Scripts/00_create_raw_schema_and_load.sql   (creates raw.* & loads CSVs)
--   2. 02_SQL_Scripts/01_create_analytics_schema.sql      (creates analytics.* star schema)
--   3. 02_SQL_Scripts/02_load_dimension_tables.sql        (upserts dim_* tables)
--   4. 02_SQL_Scripts/03_load_fact_sales.sql              (upserts fact_sales)
--   5. 02_SQL_Scripts/05_create_analytics_views.sql       (creates analytics.vw_sales_kpis)
--   6. 02_SQL_Scripts/04_data_quality_checks.sql          (runs reconciliation & DQ checks)
--
-- NOTES:
--   * `\copy` runs client-side in psql and reads paths relative to the directory
--     from which psql is launched (project root recommended).
--   * This script does NOT drop or overwrite existing tables or CSV files.
--   * To reload fresh CSV data into already-populated raw tables, truncate the
--     child table (`raw.transaction_items`) before parent tables manually.
--   * All monetary columns are in USD, matching the source `*_usd` CSV headers.

CREATE SCHEMA IF NOT EXISTS raw;

-- 1. Products (01_Raw_Data/products_clean.csv | 12 rows)
CREATE TABLE IF NOT EXISTS raw.products (
    product_id VARCHAR(20) PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    unit_cost_usd NUMERIC(12,2) NOT NULL CHECK (unit_cost_usd >= 0),
    unit_list_price_usd NUMERIC(12,2) NOT NULL CHECK (unit_list_price_usd >= 0)
);

-- 2. Stores (01_Raw_Data/stores_clean.csv | 2 rows)
CREATE TABLE IF NOT EXISTS raw.stores (
    store_id VARCHAR(20) PRIMARY KEY,
    region VARCHAR(100) NOT NULL
);

-- 3. Calendar (01_Raw_Data/calendar_clean.csv | 672 rows, uniform 28-day months)
CREATE TABLE IF NOT EXISTS raw.calendar (
    date DATE PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    week_of_year INTEGER NOT NULL CHECK (week_of_year BETWEEN 1 AND 53)
);

-- 4. Promotions (01_Raw_Data/promotions_clean.csv | 1 row)
CREATE TABLE IF NOT EXISTS raw.promotions (
    promo_id VARCHAR(20) PRIMARY KEY,
    start_on DATE NOT NULL,
    end_on DATE NOT NULL,
    scope TEXT,
    description TEXT,
    CHECK (end_on >= start_on)
);

-- 5. Transactions / Order Headers (01_Raw_Data/transactions_clean.csv | 192 rows)
CREATE TABLE IF NOT EXISTS raw.transactions (
    order_id VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    ordered_on DATE NOT NULL,
    store_id VARCHAR(20) NOT NULL,
    channel VARCHAR(30) NOT NULL,
    segment VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL,
    CONSTRAINT fk_raw_tx_date FOREIGN KEY (ordered_on)
        REFERENCES raw.calendar(date),
    CONSTRAINT fk_raw_tx_store FOREIGN KEY (store_id)
        REFERENCES raw.stores(store_id)
);

-- 6. Transaction Items / Line Detail (01_Raw_Data/transaction_items_clean.csv | 620 rows)
--    Note: `promo_id` is nullable (592 rows blank in source CSV -> loaded as NULL).
CREATE TABLE IF NOT EXISTS raw.transaction_items (
    line_id VARCHAR(20) PRIMARY KEY,
    order_id VARCHAR(20) NOT NULL,
    product_id VARCHAR(20) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_usd NUMERIC(12,2) NOT NULL CHECK (unit_price_usd >= 0),
    discount_usd NUMERIC(12,2) NOT NULL CHECK (discount_usd >= 0),
    returned_qty INTEGER NOT NULL CHECK (returned_qty >= 0 AND returned_qty <= quantity),
    refund_usd NUMERIC(12,2) NOT NULL CHECK (refund_usd >= 0),
    promo_id VARCHAR(20),
    CONSTRAINT fk_raw_items_order FOREIGN KEY (order_id)
        REFERENCES raw.transactions(order_id),
    CONSTRAINT fk_raw_items_product FOREIGN KEY (product_id)
        REFERENCES raw.products(product_id),
    CONSTRAINT fk_raw_items_promo FOREIGN KEY (promo_id)
        REFERENCES raw.promotions(promo_id)
);

-- ============================================================================
-- CLIENT-SIDE PSQL INGESTION (Recommended — run from project root directory)
-- ============================================================================
-- Dimensions first (required to satisfy foreign keys on transactions/items):
\copy raw.products (product_id, category, unit_cost_usd, unit_list_price_usd) FROM '01_Raw_Data/products_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
\copy raw.stores (store_id, region) FROM '01_Raw_Data/stores_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
\copy raw.calendar (date, year, month, week_of_year) FROM '01_Raw_Data/calendar_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
\copy raw.promotions (promo_id, start_on, end_on, scope, description) FROM '01_Raw_Data/promotions_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');

-- Fact-source tables next:
\copy raw.transactions (order_id, customer_id, ordered_on, store_id, channel, segment, status) FROM '01_Raw_Data/transactions_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
\copy raw.transaction_items (line_id, order_id, product_id, quantity, unit_price_usd, discount_usd, returned_qty, refund_usd, promo_id) FROM '01_Raw_Data/transaction_items_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');

-- ============================================================================
-- OPTIONAL SERVER-SIDE COPY ALTERNATIVE (requires PostgreSQL superuser/role
-- with read access to server path; replace <PROJECT_ROOT> with absolute path)
-- ============================================================================
/*
COPY raw.products FROM '<PROJECT_ROOT>/01_Raw_Data/products_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
COPY raw.stores FROM '<PROJECT_ROOT>/01_Raw_Data/stores_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
COPY raw.calendar FROM '<PROJECT_ROOT>/01_Raw_Data/calendar_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
COPY raw.promotions FROM '<PROJECT_ROOT>/01_Raw_Data/promotions_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
COPY raw.transactions FROM '<PROJECT_ROOT>/01_Raw_Data/transactions_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
COPY raw.transaction_items FROM '<PROJECT_ROOT>/01_Raw_Data/transaction_items_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');
*/
