-- RetailPulse | 03 - Load transaction-item rows into the sales fact table
-- Grain: one row per transaction item (line_id).
-- Upsert prevents duplicate line IDs if the pipeline is rerun.

INSERT INTO analytics.fact_sales (
    line_id, order_id, customer_id, channel, segment, status,
    product_id, store_id, ordered_on, promo_id,
    quantity, unit_price_usd, unit_cost_usd, discount_usd,
    returned_qty, refund_usd
)
SELECT
    TRIM(ti.line_id),
    TRIM(ti.order_id),
    t.customer_id,
    t.channel,
    t.segment,
    t.status,
    TRIM(ti.product_id),
    TRIM(t.store_id),
    t.ordered_on,
    NULLIF(TRIM(ti.promo_id), ''),
    ti.quantity,
    ti.unit_price_usd,
    p.unit_cost_usd,
    ti.discount_usd,
    ti.returned_qty,
    ti.refund_usd
FROM raw.transaction_items ti
JOIN raw.transactions t
    ON t.order_id = ti.order_id
JOIN analytics.dim_product p
    ON p.product_id = TRIM(ti.product_id)
ON CONFLICT (line_id) DO UPDATE SET
    order_id = EXCLUDED.order_id,
    customer_id = EXCLUDED.customer_id,
    channel = EXCLUDED.channel,
    segment = EXCLUDED.segment,
    status = EXCLUDED.status,
    product_id = EXCLUDED.product_id,
    store_id = EXCLUDED.store_id,
    ordered_on = EXCLUDED.ordered_on,
    promo_id = EXCLUDED.promo_id,
    quantity = EXCLUDED.quantity,
    unit_price_usd = EXCLUDED.unit_price_usd,
    unit_cost_usd = EXCLUDED.unit_cost_usd,
    discount_usd = EXCLUDED.discount_usd,
    returned_qty = EXCLUDED.returned_qty,
    refund_usd = EXCLUDED.refund_usd;
