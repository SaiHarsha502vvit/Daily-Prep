-- A single-column index on customer_id: finds the customer's rows but cannot give the newest three without visiting all of them.
create index orders_cust on orders (customer_id);
create index orders_email_lower on orders (lower(email));
create index orders_status_time on orders (status, created_at);
