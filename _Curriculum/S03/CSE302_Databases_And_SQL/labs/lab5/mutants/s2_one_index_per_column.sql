-- Textbook advice taken literally: an index on every column that appears in a WHERE clause (and only three are allowed).
create index i1 on orders (customer_id);
create index i2 on orders (status);
create index i3 on orders (created_at);
