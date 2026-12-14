# PromoPilot | Phase 1

## What did the panel buy?

Across study days 1–711 (weeks 1–102), 2,500 households
made 276,484 distinct baskets containing 92,339 distinct products.
Retailer receipts totaled **$8,057,463.08**, averaging $29.14 per basket.
Households recorded a median of 79 baskets (mean 110.6).
GROCERY led with $4,093,814.14 (50.8%).

Following the [dunnhumby user guide](https://raw.githubusercontent.com/Lanbig/CSC465-visualization-project/master/Dataset/dunnhumby%20-%20The%20Complete%20Journey%20User%20Guide.pdf#page=4), sum SALES_VALUE once per receipt line.
Manufacturer reimbursement can make receipts differ from shopper spending. These figures
measure neither profit nor incremental promotion effects. Weekly totals reflect panel activity.
The first and last weeks include 5 and 6 observed days respectively.

![Weekly sales](weekly.png)
![Department receipts](departments.png)
![Household basket counts](frequency.png)

## Transaction checks

- 14,466 nonpositive quantities, maximum quantity 89,638. Check units before comparing products.
- 18,850 zero and 0 negative sales lines.
- 0 times outside strict HHMM.
- 0 baskets span multiple households, days or stores.
- Exact repeat lines beyond the first account for $0.00. Retain all lines because no receipt line identifier establishes accidental duplication.

| Signed discount | Nonzero lines | Positive lines | Sum ($) |
|---|---:|---:|---:|
| retail_disc | 1,303,062 | 36 | -1,398,334.84 |
| coupon_disc | 36,422 | 0 | -42,611.54 |
| coupon_match_disc | 17,449 | 0 | -7,575.81 |

## File audit

Counts beyond the first occurrence. Candidate keys test uniqueness. Empty fields and single spaces count as missing.

| Table | Rows | Exact repeats | Candidate key | Key repeats | Missing by field |
|---|---:|---:|---|---:|---|
| product | 92,353 | 0 | product_id | 0 | department 15, commodity_desc 15, sub_commodity_desc 15, curr_size_of_product 30,607 |
| hh_demographic | 801 | 0 | household_key | 0 | 0 |
| campaign_desc | 30 | 0 | campaign | 0 | 0 |
| campaign_table | 7,208 | 0 | campaign, household_key | 0 | 0 |
| coupon | 124,548 | 5,164 | campaign, coupon_upc, product_id | 5,164 | 0 |
| coupon_redempt | 2,318 | 0 | campaign, coupon_upc, household_key, day | 0 | 0 |
| transaction_data | 2,595,732 | 0 | basket_id, product_id | 0 | 0 |
| causal_data | 36,786,524 | 0 | product_id, store_id, week_no | 15,245 | 0 |

## Join checks

Only 801 of 2,500 purchasing households (32.0%) have demographics.
An inner join would exclude the rest and could bias segment comparisons.
Multiple display or mailer records can match one product/store/week. Aggregate exposure
indicators to that grain before joining to avoid multiplying sales.

Unmatched source rows (store and household checks measure panel overlap)

- Promotion rows without products 0, with stores absent from transactions 0
- transaction_data → product (product_id) 0
- coupon → product (product_id) 0
- coupon → campaign_desc (campaign) 0
- campaign_table → campaign_desc (campaign, description) 0
- campaign_table → transaction_data (household_key) 0
- hh_demographic → transaction_data (household_key) 0
- coupon_redempt → coupon (campaign, coupon_upc) 0
- coupon_redempt → campaign_table (household_key, campaign) 0
- Redemptions outside inclusive campaign dates or missing dates 0

## Pandas schema (first batch for causal_data)

- **product** `product_id` int64, `manufacturer` int64, `department` str, `brand` str, `commodity_desc` str, `sub_commodity_desc` str, `curr_size_of_product` str
- **hh_demographic** `age_desc` str, `marital_status_code` str, `income_desc` str, `homeowner_desc` str, `hh_comp_desc` str, `household_size_desc` str, `kid_category_desc` str, `household_key` int64
- **campaign_desc** `description` str, `campaign` int64, `start_day` int64, `end_day` int64
- **campaign_table** `description` str, `household_key` int64, `campaign` int64
- **coupon** `coupon_upc` int64, `product_id` int64, `campaign` int64
- **coupon_redempt** `household_key` int64, `day` int64, `coupon_upc` int64, `campaign` int64
- **transaction_data** `household_key` int64, `basket_id` int64, `day` int64, `product_id` int64, `quantity` int64, `sales_value` float64, `store_id` int64, `retail_disc` float64, `trans_time` int64, `week_no` int64, `coupon_disc` float64, `coupon_match_disc` float64
- **causal_data** `product_id` int64, `store_id` int64, `week_no` int64, `display` string, `mailer` string
