-- Wrong column order in the multicolumn indexes: the equality column comes second.
create index orders_time_cust on orders (created_at, customer_id);
create index orders_email_lower on orders (lower(email));
create index orders_time_status on orders (created_at, status);
