-- The loader owns this schema. Temporary imports disappear at commit.
CREATE SCHEMA IF NOT EXISTS retail;
SET LOCAL search_path = retail, pg_temp;
CREATE TABLE IF NOT EXISTS product (
    product_id integer PRIMARY KEY, manufacturer integer NOT NULL,
    department text, brand text NOT NULL, commodity_desc text,
    sub_commodity_desc text, curr_size_of_product text
);
CREATE TABLE IF NOT EXISTS household (household_key integer PRIMARY KEY);
CREATE TABLE IF NOT EXISTS hh_demographic (
    age_desc text, marital_status_code text, income_desc text, homeowner_desc text,
    hh_comp_desc text, household_size_desc text, kid_category_desc text,
    household_key integer PRIMARY KEY REFERENCES household
);
CREATE TABLE IF NOT EXISTS campaign_desc (
    description text NOT NULL, campaign integer PRIMARY KEY,
    start_day integer NOT NULL, end_day integer NOT NULL CHECK (end_day >= start_day)
);
CREATE TEMP TABLE campaign_table (
    description text NOT NULL, household_key integer NOT NULL, campaign integer NOT NULL
) ON COMMIT DROP;
CREATE TABLE IF NOT EXISTS assignment (
    household_key integer REFERENCES household, campaign integer REFERENCES campaign_desc,
    PRIMARY KEY (household_key, campaign)
);
CREATE TEMP TABLE coupon (
    coupon_upc bigint NOT NULL, product_id integer NOT NULL, campaign integer NOT NULL
) ON COMMIT DROP;
CREATE TABLE IF NOT EXISTS offer (
    campaign integer REFERENCES campaign_desc, coupon_upc bigint,
    PRIMARY KEY (campaign, coupon_upc)
);
CREATE TABLE IF NOT EXISTS eligible_product (
    campaign integer, coupon_upc bigint, product_id integer REFERENCES product,
    PRIMARY KEY (campaign, coupon_upc, product_id),
    FOREIGN KEY (campaign, coupon_upc) REFERENCES offer
);
CREATE TABLE IF NOT EXISTS coupon_redempt (
    household_key integer, day integer, coupon_upc bigint, campaign integer,
    PRIMARY KEY (household_key, day, coupon_upc, campaign),
    FOREIGN KEY (household_key, campaign) REFERENCES assignment,
    FOREIGN KEY (campaign, coupon_upc) REFERENCES offer
);
CREATE TEMP TABLE transaction_data (
    household_key integer NOT NULL, basket_id bigint NOT NULL, day integer NOT NULL,
    product_id integer NOT NULL, quantity integer NOT NULL, sales_value numeric NOT NULL,
    store_id integer NOT NULL, retail_disc numeric NOT NULL, trans_time integer NOT NULL,
    week_no integer NOT NULL, coupon_disc numeric NOT NULL, coupon_match_disc numeric NOT NULL
) ON COMMIT DROP;
CREATE TABLE IF NOT EXISTS basket (
    basket_id bigint PRIMARY KEY, household_key integer NOT NULL REFERENCES household,
    day integer NOT NULL, store_id integer NOT NULL, week_no integer NOT NULL
);
CREATE TABLE IF NOT EXISTS receipt_line (
    basket_id bigint REFERENCES basket, product_id integer REFERENCES product,
    quantity integer NOT NULL, sales_value numeric(14,2) NOT NULL, retail_disc numeric(14,2) NOT NULL,
    trans_time integer NOT NULL CHECK (trans_time BETWEEN 0 AND 2359 AND trans_time % 100 < 60),
    coupon_disc numeric(14,2) NOT NULL, coupon_match_disc numeric(14,2) NOT NULL,
    PRIMARY KEY (basket_id, product_id)
);
CREATE INDEX IF NOT EXISTS basket_household_day ON basket(household_key, day);
CREATE INDEX IF NOT EXISTS line_product ON receipt_line(product_id);
CREATE TABLE IF NOT EXISTS causal_data (
    product_id integer NOT NULL, store_id integer NOT NULL, week_no integer NOT NULL,
    display text NOT NULL, mailer text NOT NULL
);
-- Refresh only named project tables, with rollback on any failure.
TRUNCATE causal_data, receipt_line, basket, coupon_redempt, eligible_product,
         offer, assignment, campaign_desc, hh_demographic, household, product;
ALTER TABLE causal_data DROP CONSTRAINT IF EXISTS causal_product;
ALTER TABLE causal_data DROP CONSTRAINT IF EXISTS causal_data_pkey;
