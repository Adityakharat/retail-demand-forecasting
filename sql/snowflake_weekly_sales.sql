-- OPTIONAL REFERENCE: not run against a live Snowflake account.
-- Assumes a reviewed, cleaned table with these columns; no DDL or credentials.
-- Monday alignment is explicit and does not depend on WEEK_START session state.
SELECT stock_code,
       DATEADD('day', 1 - DAYOFWEEKISO(invoice_date::DATE), invoice_date::DATE) AS week,
       SUM(quantity) AS units,
       SUM(quantity * unit_price) AS revenue
FROM cleaned_retail_transactions
GROUP BY stock_code, week
ORDER BY week, stock_code;
