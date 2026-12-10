-- The right three plus a fourth for good measure.
create index orders_cust_time on orders (customer_id, created_at);
create index orders_email_lower on orders (lower(email));
create index orders_open_time on orders (created_at) where status = 'open';
create index orders_region on orders (region, amount);
