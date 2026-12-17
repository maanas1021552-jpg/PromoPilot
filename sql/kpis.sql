-- One row per basket before averaging, so large baskets get no extra weight.
WITH totals AS (
    SELECT basket_id, household_key, count(*) AS lines, sum(sales_value) AS receipts
    FROM retail.sales GROUP BY basket_id, household_key
)
SELECT sum(lines)::bigint AS receipt_lines, count(*) AS baskets,
       count(DISTINCT household_key) AS households, sum(receipts) AS revenue,
       round(avg(receipts), 2) AS average_basket
FROM totals;
