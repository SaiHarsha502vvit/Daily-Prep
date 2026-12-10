-- The e-mail index is on the raw column; the query compares lower(email).
create index orders_cust_time on orders (customer_id, created_at);
create index orders_email on orders (email);
create index orders_status_time on orders (status, created_at);
