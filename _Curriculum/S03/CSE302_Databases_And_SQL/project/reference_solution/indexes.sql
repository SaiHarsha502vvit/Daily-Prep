-- at most five indexes (the primary keys and unique constraints of schema.sql do not count)
create index hold_by_order on hold (order_id);
create index orders_by_customer on orders (customer_id, created_at desc, id desc);
create index orders_open on orders (expires_at) where state = 'reserved';
create index payment_by_time on payment (at, kind);
create index seat_by_event_category on seat (venue_id, category, id);
