-- RetailPulse | 01 - Create analytics schema and star-schema tables
-- Safe for an existing database: CREATE ... IF NOT EXISTS will not replace existing tables.

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS analytics.dim_product (
    product_id VARCHAR(20) PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    unit_cost_usd NUMERIC(12,2) NOT NULL CHECK (unit_cost_usd >= 0),
    unit_list_price_usd NUMERIC(12,2) NOT NULL CHECK (unit_list_price_usd >= 0)
);

CREATE TABLE IF NOT EXISTS analytics.dim_store (
    store_id VARCHAR(20) PRIMARY KEY,
    region VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_date (
    date DATE PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    week_of_year INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_promotion (
    promo_id VARCHAR(20) PRIMARY KEY,
    start_on DATE NOT NULL,
    end_on DATE NOT NULL,
    scope TEXT,
    description TEXT,
    CHECK (end_on >= start_on)
);

CREATE TABLE IF NOT EXISTS analytics.fact_sales (
    line_id VARCHAR(20) PRIMARY KEY,
    order_id VARCHAR(20) NOT NULL,
    customer_id VARCHAR(20),
    channel VARCHAR(30),
    segment VARCHAR(30),
    status VARCHAR(30) NOT NULL,
    product_id VARCHAR(20) NOT NULL,
    store_id VARCHAR(20) NOT NULL,
    ordered_on DATE NOT NULL,
    promo_id VARCHAR(20),
    quantity INTEGER NOT NULL,
    unit_price_usd NUMERIC(12,2) NOT NULL,
    unit_cost_usd NUMERIC(12,2) NOT NULL,
    discount_usd NUMERIC(12,2) NOT NULL,
    returned_qty INTEGER NOT NULL,
    refund_usd NUMERIC(12,2) NOT NULL,
    CONSTRAINT fk_sales_product FOREIGN KEY (product_id)
        REFERENCES analytics.dim_product(product_id),
    CONSTRAINT fk_sales_store FOREIGN KEY (store_id)
        REFERENCES analytics.dim_store(store_id),
    CONSTRAINT fk_sales_date FOREIGN KEY (ordered_on)
        REFERENCES analytics.dim_date(date),
    CONSTRAINT fk_sales_promotion FOREIGN KEY (promo_id)
        REFERENCES analytics.dim_promotion(promo_id)
);
