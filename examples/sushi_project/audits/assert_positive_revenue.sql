-- Audit: verify that total revenue is always positive.
--
-- This standalone audit runs during the CI/CD pipeline to catch
-- data quality issues before they reach production.

AUDIT (
    name assert_positive_revenue,
    dialect duckdb
);

SELECT *
FROM sushi.order_summary
WHERE total_revenue <= 0;
