-- Wide covering indexes: every column the queries touch is copied into the index.
create index c1 on orders (customer_id, created_at) include (status, amount, region, email, note);
create index c2 on orders (lower(email)) include (customer_id, created_at, note);
create index c3 on orders (status, created_at) include (customer_id, amount, region, email);
