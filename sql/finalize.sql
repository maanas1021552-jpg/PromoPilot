-- Validate in bulk to avoid holding millions of deferred trigger events.
ALTER TABLE causal_data ADD PRIMARY KEY (product_id, store_id, week_no, display, mailer);
ALTER TABLE causal_data ADD CONSTRAINT causal_product FOREIGN KEY (product_id) REFERENCES product;
ANALYZE causal_data;
ANALYZE basket;
ANALYZE receipt_line;
ANALYZE product;
CREATE OR REPLACE VIEW sales AS
SELECT b.basket_id, b.household_key, b.day, b.store_id, b.week_no,
       l.product_id, l.quantity, l.sales_value, l.retail_disc, l.trans_time,
       l.coupon_disc, l.coupon_match_disc, p.department
FROM basket b JOIN receipt_line l USING (basket_id) JOIN product p USING (product_id);
CREATE OR REPLACE VIEW sales_with_coverage AS
SELECT s.*, EXISTS (
    SELECT 1 FROM causal_data c WHERE c.product_id = s.product_id
    AND c.store_id = s.store_id AND c.week_no = s.week_no
) AS has_causal_record FROM sales s;
