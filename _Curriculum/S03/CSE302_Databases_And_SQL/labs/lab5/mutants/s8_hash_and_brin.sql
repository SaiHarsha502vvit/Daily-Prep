-- Hash and BRIN indexes: right tools for other workloads.
create index orders_cust_hash on orders using hash (customer_id);
create index orders_email_hash on orders using hash (lower(email));
create index orders_time_brin on orders using brin (created_at);
