-- Order summary model: aggregated daily revenue metrics.
--
-- This INCREMENTAL_BY_TIME_RANGE model processes data incrementally,
-- only computing new intervals as they become available.

MODEL (
    name sushi.order_summary,
    kind INCREMENTAL_BY_TIME_RANGE (
        time_column order_date
    ),
    grain (order_date),
    audits (
        not_null(columns := (order_date, total_orders, total_revenue))
    )
);

SELECT
    order_date,
    COUNT(*) AS total_orders,
    COUNT(DISTINCT customer_id) AS unique_customers,
    SUM(total_amount) AS total_revenue,
    AVG(total_amount) AS avg_order_value
FROM sushi.raw_orders
WHERE
    order_date BETWEEN @start_date AND @end_date
    AND status = 'completed'
GROUP BY order_date;
