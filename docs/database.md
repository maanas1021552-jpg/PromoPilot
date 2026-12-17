# Phase 2 | Retail database

A retailer needs to compare receipts across departments and weeks without counting a sale twice. Start by asking what one row represents. A basket with two lines worth $3 and $5 contributes $8 to revenue and one observation to average basket value. Averaging its lines would give $4.

## Run locally

Use the Phase 1 Python environment and archive layout. Install the updated requirements.
The helper defaults to the installed macOS PostgreSQL 19 binaries. For another installation
set PG_BIN to the directory containing initdb, pg_ctl, createdb and psql. Use the same
PostgreSQL major version for an existing cluster.

```sh
.venv/bin/python -m pip install -r requirements.txt
sh src/local_db.sh start
.venv/bin/python -m src.database
sh src/local_db.sh sql -f sql/kpis.sql
sh src/local_db.sh sql -f sql/departments.sql
sh src/local_db.sh sql -f sql/weekly.sql
sh src/local_db.sh sql -f sql/coverage.sql
PROMOPILOT_DB_TESTS=1 .venv/bin/python -m pytest -q
sh src/local_db.sh stop
```

After a successful load the tables persist across stops. To explore them later run start,
then `sh src/local_db.sh sql` and use qualified names such as `retail.sales`.
The project runs its own server under the current OS account. It accepts connections
through a private Unix socket inside ignored data/processed, with TCP disabled.
Local trust means anyone with access to that socket can act as the database owner.
Keep the directory private. This setup is for one developer. It avoids storing passwords
and touching other PostgreSQL installations or services.

## Design

```mermaid
erDiagram
    household ||--o| hh_demographic : describes
    household ||--o{ basket : shops
    basket ||--|{ receipt_line : contains
    product ||--o{ receipt_line : identifies
    product ||--o{ causal_data : features
    household ||--o{ assignment : receives
    campaign_desc ||--o{ assignment : targets
    campaign_desc ||--o{ offer : includes
    offer ||--|{ eligible_product : covers
    product ||--o{ eligible_product : qualifies
    offer ||--o{ coupon_redempt : redeemed
    assignment ||--o{ coupon_redempt : permits
```

A primary key identifies a row. A foreign key requires a matching parent. Composite keys
use several columns together. The diagram shows those enforced relationships. A product,
store and week match between sales and promotion records is optional and can yield several rows.

| Table | One row per | Reason |
|---|---|---|
| household | purchasing household | All 2,500 buyers remain eligible for analysis. |
| hh_demographic | profiled household | Only 801 have profiles. Use LEFT JOIN for optional attributes. |
| product | product ID | Descriptions live once. Blank size and department become NULL. |
| basket | basket ID | Household, store, day and week must agree across all lines. |
| receipt_line | basket and product | Phase 1 verified uniqueness. A new archive with split lines would require a line identifier. Preserve time and signed discounts here. |
| campaign_desc | campaign | Store dates and type once. Reject reversed dates. |
| assignment | household and campaign | A household can receive several campaigns and a campaign can target many households. |
| offer | campaign and coupon UPC | A redemption can reference a coupon without claiming which product was purchased. |
| eligible_product | offer and product | Collapse 5,164 repeated mappings. One coupon may cover many different products. |
| coupon_redempt | household, day and offer | Require both a valid assignment and offer. No basket identifier is supplied. |
| causal_data | product, store, week, display and mailer combination | Keep all codes. The first three columns alone repeat. |

The raw sales strings sum to $8,057,463.080000000000016209255. PostgreSQL NUMERIC
retains these tiny residuals exactly in staging. The transform rejects any of the four
money fields farther than $0.00000001 from its nearest cent. This tolerance is a
project choice based on inspecting the archive. Accepted values become NUMERIC(14,2)
on receipt lines, giving exact cent totals without changing the original CSVs. BIGINT fits large basket
and coupon identifiers. Text preserves display and mailer codes. Study days and weeks stay
as integers because the archive provides relative time. Zero quantities and unusual discount
signs remain available for investigation. No unit-price calculation assumes they are ordinary units.

## Refresh and failure behavior

The CSVs remain the source of record. Python checks column order and streams COPY FROM STDIN
in 1 MiB blocks so the server never needs to open source paths. The three files requiring
restructuring use temporary tables. Other files load directly into their destination.
The largest file loads once, with its primary key and product reference validated in bulk.

The loader replaces the contents of the named retail tables on each run. It holds exclusive
locks during refresh, so run it between analyses. A failed constraint or reconciliation
rolls back the transaction. This is a full refresh for a fixed historical archive. It trades
temporary disk space and reader downtime for simple reruns without duplicate imports.
The schema script initializes missing tables. Future column changes will need migrations.

Primary keys create indexes automatically. The promotion key starts with product, store and
week for matching sales. Additional indexes support household history by day and product
lookups across baskets. Full-table revenue reports may still scan the tables because they
need every row. Extra indexes would add storage and import time.

## Reading the queries

- [Sales views](../sql/finalize.sql) join each line to exactly one basket and product. The coverage view uses EXISTS to give a single yes/no result even when several promotions match. A matching record cannot establish that the shopper saw a promotion.
- [Basket KPIs](../sql/kpis.sql) use a common table expression (CTE), a named intermediate result, to sum each basket before averaging. SALES_VALUE already represents retailer receipts.
- [Departments](../sql/departments.sql) use SUM OVER to put the grand total beside each department without collapsing those rows. Missing labels remain in the denominator.
- [Weekly sales](../sql/weekly.sql) use LAG to retrieve the prior week's total. Missing prior weeks and zero denominators yield NULL. Check observed days before interpreting changes, especially weeks 1 and 102.
- [Coverage](../sql/coverage.sql) splits receipts by presence of a product/store/week record. This is a join audit. Estimating incremental lift requires a separate comparison design.

The loader checks total lines, receipts, campaign descriptions and redemption dates before
commit. Integration tests then compare the SQL outputs with the [Phase 1 audit](../reports/quality.md).
Ordinary pytest runs skip the database tests to keep unit tests independent of a running server.

## Verified results on the local archive

The SQL queries returned 2,595,732 lines, 276,484 baskets, 2,500 households,
$8,057,463.08 in receipts and $29.14 per basket. Grocery contributed $4,093,814.14.
Week 92 led with $113,192.87. There were 1,397 distinct campaign and coupon pairs.

| Matching product, store and week in causal_data | Receipt lines | Receipts |
|---|---:|---:|
| Yes | 563,774 | $1,557,750.83 |
| No | 2,031,958 | $6,499,712.25 |

Both groups together reproduce the full line count and revenue. Missing coverage does
not establish an absence of promotions. The database occupied 3,006 MB at verification.
Allow additional space for temporary files, indexes and the PostgreSQL transaction log.
