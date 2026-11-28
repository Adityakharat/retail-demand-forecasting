-- Grain: one product and Monday-start week; unit sales, not latent demand.
SELECT stock_code, week,
       SUM(quantity) AS units,
       SUM(quantity * unit_price) AS revenue,
       COUNT(*) AS transaction_lines
FROM cleaned_transactions
GROUP BY stock_code, week
ORDER BY week, stock_code;
