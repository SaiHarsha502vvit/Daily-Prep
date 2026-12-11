-- staging -> your tables. Runs once, as the database owner, after schema.sql.
insert into venue select id, name from staging.venue;
insert into seat select id, venue_id, row_no, seat_no, category from staging.seat;
insert into event select id, venue_id, title, starts_at from staging.event;
insert into event_price select event_id, category, price_cents from staging.event_price;
insert into customer (id, name, email) overriding system value select id, name, email from staging.customer;
insert into orders (id, customer_id, event_id, state, created_at, expires_at, seats, total_cents) overriding system value
select order_id, min(customer_id), min(event_id), 'paid', min(paid_at) - 5, min(paid_at) + 10, count(*), sum(price_cents)
from staging.sale group by order_id;
insert into hold select s.event_id, e.venue_id, s.seat_id, s.order_id, s.price_cents
from staging.sale s join event e on e.id = s.event_id;
insert into payment (order_id, kind, ref, amount_cents, at)
select order_id, 'paid', 'H-' || order_id, sum(price_cents), min(paid_at) from staging.sale group by order_id;
-- the identity counters must continue after the loaded rows
select setval(pg_get_serial_sequence('customer', 'id'), greatest((select max(id) from customer), 1));
select setval(pg_get_serial_sequence('orders', 'id'), greatest((select coalesce(max(id), 1) from orders), 1));
analyze;
