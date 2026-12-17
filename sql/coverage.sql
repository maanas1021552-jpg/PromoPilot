-- A match means the archive has a record. It does not prove shopper exposure.
SELECT has_causal_record, count(*) AS lines, sum(sales_value) AS receipts
FROM retail.sales_with_coverage GROUP BY has_causal_record ORDER BY has_causal_record;
