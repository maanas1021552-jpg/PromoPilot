WITH revenue AS (
    SELECT coalesce(department, 'Unclassified') AS department, sum(sales_value) AS receipts
    FROM retail.sales GROUP BY 1
)
SELECT department, receipts,
       round(100 * receipts / nullif(sum(receipts) OVER (), 0), 2) AS share_pct
FROM revenue ORDER BY receipts DESC, department;
