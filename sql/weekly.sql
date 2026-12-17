WITH weeks AS (
    SELECT week_no, count(DISTINCT day) AS observed_days, sum(sales_value) AS receipts
    FROM retail.sales GROUP BY week_no
), history AS (
    SELECT *, lag(receipts) OVER (ORDER BY week_no) AS previous_receipts,
           lag(week_no) OVER (ORDER BY week_no) AS previous_week
    FROM weeks
)
SELECT week_no, observed_days, receipts,
       CASE WHEN previous_week = week_no - 1
            THEN round(100 * (receipts - previous_receipts) / nullif(previous_receipts, 0), 2)
       END AS change_pct
FROM history ORDER BY week_no;
