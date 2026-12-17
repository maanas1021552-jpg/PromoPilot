-- Reject meaningful fractional cents before the typed destination rounds CSV noise.
DO $$
BEGIN
    IF EXISTS (SELECT FROM transaction_data WHERE
        greatest(abs(sales_value - round(sales_value, 2)),
                 abs(retail_disc - round(retail_disc, 2)),
                 abs(coupon_disc - round(coupon_disc, 2)),
                 abs(coupon_match_disc - round(coupon_match_disc, 2))) > 0.00000001)
    THEN RAISE EXCEPTION 'Unexpected sub-cent amount in transaction_data';
    END IF;
END $$;
UPDATE product SET department = nullif(trim(department),''),
    commodity_desc = nullif(trim(commodity_desc),''),
    sub_commodity_desc = nullif(trim(sub_commodity_desc),''),
    curr_size_of_product = nullif(trim(curr_size_of_product),'');
INSERT INTO household SELECT DISTINCT household_key FROM transaction_data;
INSERT INTO basket
SELECT DISTINCT basket_id, household_key, day, store_id, week_no FROM transaction_data;
INSERT INTO receipt_line
SELECT basket_id, product_id, quantity, sales_value, retail_disc, trans_time,
       coupon_disc, coupon_match_disc FROM transaction_data;
INSERT INTO assignment SELECT household_key, campaign FROM campaign_table;
INSERT INTO offer SELECT DISTINCT campaign, coupon_upc FROM coupon;
INSERT INTO eligible_product SELECT DISTINCT campaign, coupon_upc, product_id FROM coupon;
