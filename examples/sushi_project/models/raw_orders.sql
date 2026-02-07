-- Raw orders model: source data for the sushi restaurant.
--
-- This FULL model is re-created on every run, loading all order data.
-- It serves as the base table that downstream incremental models read from.

MODEL (
    name sushi.raw_orders,
    kind FULL,
    grain order_id,
    audits (
        not_null(columns := (order_id, customer_id, order_date, total_amount))
    )
);

SELECT
    order_id::INT AS order_id,
    customer_id::INT AS customer_id,
    order_date::DATE AS order_date,
    total_amount::DOUBLE AS total_amount,
    status::TEXT AS status
FROM (
    VALUES
        (1, 101, '2024-01-15', 25.50, 'completed'),
        (2, 102, '2024-01-15', 42.00, 'completed'),
        (3, 101, '2024-01-16', 18.75, 'completed'),
        (4, 103, '2024-01-16', 55.20, 'cancelled'),
        (5, 102, '2024-01-17', 33.90, 'completed')
) AS t(order_id, customer_id, order_date, total_amount, status);
