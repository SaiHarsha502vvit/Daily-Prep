"""Ticket office: reference solution (locks and retry).  Every function takes a session `s` with s.run(sql) -> rows of
text, and raises an exception with .sqlstate for a failed statement. The session is connected as the role ticket_app."""
import time

RESERVE_MINUTES = 15
MAX_SEATS = 4
FULL_REFUND_MINUTES = 2880


def lit(text):
    """An SQL string literal (quotes doubled)."""
    return "'" + str(text).replace("'", "''") + "'"


class _Stop(Exception):
    """Leave the transaction: roll back and return `value`."""
    def __init__(self, value=None):
        self.value = value


def tx(s, work, attempts=60):
    """One transaction with retry for serialisation failures and deadlocks. work() starts from nothing every time."""
    for n in range(attempts):
        s.run("begin")
        try:
            result = work()
            s.run("commit")
            return result
        except _Stop as stop:
            s.run("rollback")
            return stop.value
        except Exception as e:
            s.run("rollback")
            if getattr(e, "sqlstate", None) not in ("40001", "40P01"):
                raise
            time.sleep(0.002 * min(n + 1, 10))
    raise RuntimeError("gave up after %d attempts" % attempts)


def live_seats(s, customer_id, event_id):
    return int(s.run("select count(*) from hold h join orders o on o.id = h.order_id where o.customer_id = %d and h.event_id = %d"
                     % (customer_id, event_id))[0][0])


def register_customer(s, name, email):
    def work():
        created = s.run("insert into customer (name, email) values (%s, %s) on conflict (email) do nothing returning id"
                        % (lit(name), lit(email)))
        if created:
            return int(created[0][0])
        return int(s.run("select id from customer where email = %s" % lit(email))[0][0])
    return tx(s, work)


def reserve(s, customer_id, event_id, seat_ids, now):
    seats = sorted(set(seat_ids))
    if not seats or len(seats) != len(seat_ids) or len(seats) > MAX_SEATS:
        return None

    def work():
        if not s.run("select id from customer where id = %d for update" % customer_id):          # one customer at a time
            raise _Stop(None)
        ev = s.run("select venue_id from event where id = %d" % event_id)
        if not ev:
            raise _Stop(None)
        venue = int(ev[0][0])
        rows = s.run("select s.id, p.price_cents from seat s join event_price p on p.event_id = %d and p.category = s.category "
                     "where s.venue_id = %d and s.id in (%s) order by p.category, s.id for update of p"
                     % (event_id, venue, ",".join(map(str, seats))))
        if len(rows) != len(seats):
            raise _Stop(None)
        if live_seats(s, customer_id, event_id) + len(seats) > MAX_SEATS:
            raise _Stop(None)
        total = sum(int(r[1]) for r in rows)
        order = int(s.run("insert into orders (customer_id, event_id, state, created_at, expires_at, seats, total_cents) "
                          "values (%d, %d, 'reserved', %d, %d, %d, %d) returning id"
                          % (customer_id, event_id, now, now + RESERVE_MINUTES, len(seats), total))[0][0])
        values = ",".join("(%d, %d, %d, %d, %d)" % (event_id, venue, int(seat), order, int(price))
                          for seat, price in rows)
        taken = s.run("insert into hold (event_id, venue_id, seat_id, order_id, price_cents) values "
                      + values + " on conflict (event_id, seat_id) do nothing returning seat_id")
        if len(taken) != len(seats):
            raise _Stop(None)
        return order
    return tx(s, work)


def pay(s, order_id, ref, amount_cents, now):
    if not ref or ref.startswith("refund-"):
        return "invalid_reference"

    def work():
        o = s.run("select state, expires_at, total_cents from orders where id = %d for update" % order_id)
        if not o:
            return "not_found"
        state, expires, total = o[0][0], int(o[0][1]), int(o[0][2])
        seen = s.run("select order_id from payment where ref = %s" % lit(ref))
        if seen:
            return "already_paid" if int(seen[0][0]) == order_id else "reference_used"
        if state == "paid":
            return "already_paid"
        if state in ("cancelled", "expired"):
            return "closed"
        if now >= expires:
            return "expired"
        if amount_cents != total:
            return "wrong_amount"
        inserted = s.run("insert into payment (order_id, kind, ref, amount_cents, at) values (%d, 'paid', %s, %d, %d) "
                         "on conflict (ref) do nothing returning id" % (order_id, lit(ref), amount_cents, now))
        if not inserted:
            return "reference_used"
        s.run("update orders set state = 'paid' where id = %d" % order_id)
        return "paid"
    return tx(s, work)


def _release(s, order_id, event_id, new_state, now):
    """Give the seats of an order back and let the waiting list have them. Inside a transaction, order row locked."""
    cats = [r[0] for r in s.run("select distinct se.category from hold h join seat se on se.id = h.seat_id where h.order_id = %d order by 1" % order_id)]
    s.run("delete from hold where order_id = %d" % order_id)
    s.run("update orders set state = '%s' where id = %d" % (new_state, order_id))
    for cat in cats:
        _serve_waiting(s, event_id, cat, now)


def _serve_waiting(s, event_id, category, now):
    s.run("select 1 from event_price where event_id = %d and category = %s for update" % (event_id, lit(category)))     # one at a time
    venue = int(s.run("select venue_id from event where id = %d" % event_id)[0][0])
    while True:
        head = s.run("select customer_id, qty from waiting where event_id = %d and category = %s order by seq limit 1" % (event_id, lit(category)))
        if not head:
            return
        cust, qty = int(head[0][0]), int(head[0][1])
        free = s.run("select s.id, p.price_cents from seat s join event_price p on p.event_id = %d and p.category = s.category "
                     "where s.venue_id = %d and s.category = %s and not exists (select 1 from hold h where h.event_id = %d and h.seat_id = s.id) "
                     "order by s.id limit %d" % (event_id, venue, lit(category), event_id, qty))
        if len(free) < qty:
            return
        s.run("delete from waiting where event_id = %d and category = %s and customer_id = %d" % (event_id, lit(category), cust))
        s.run("select id from customer where id = %d for update" % cust)
        if live_seats(s, cust, event_id) + qty > MAX_SEATS:
            continue                                                       # the rule says: drop the entry, go on
        total = sum(int(r[1]) for r in free)
        order = int(s.run("insert into orders (customer_id, event_id, state, created_at, expires_at, seats, total_cents) "
                          "values (%d, %d, 'reserved', %d, %d, %d, %d) returning id" % (cust, event_id, now, now + RESERVE_MINUTES, qty, total))[0][0])
        for sid, price in free:
            s.run("insert into hold (event_id, venue_id, seat_id, order_id, price_cents) values (%d, %d, %s, %d, %s)" % (event_id, venue, sid, order, price))


def cancel(s, order_id, now):
    def work():
        o = s.run("select state, event_id, total_cents from orders where id = %d for update" % order_id)
        if not o or o[0][0] in ("cancelled", "expired"):
            return 0
        state, event_id, total = o[0][0], int(o[0][1]), int(o[0][2])
        refund = 0
        if state == "paid":
            starts = int(s.run("select starts_at from event where id = %d" % event_id)[0][0])
            refund = total if starts - now >= FULL_REFUND_MINUTES else total // 2
            if refund > 0:
                s.run("insert into payment (order_id, kind, ref, amount_cents, at) values (%d, 'refund', 'refund-%d', %d, %d)" % (order_id, order_id, refund, now))
        _release(s, order_id, event_id, "cancelled", now)
        return refund
    return tx(s, work)


def expire(s, now):
    ids = [int(r[0]) for r in s.run("select id from orders where state = 'reserved' and expires_at <= %d order by id" % now)]
    done = 0

    def one(oid):
        def work():
            o = s.run("select event_id from orders where id = %d and state = 'reserved' and expires_at <= %d for update skip locked" % (oid, now))
            if not o:
                return 0
            _release(s, oid, int(o[0][0]), "expired", now)
            return 1
        return tx(s, work)
    for oid in ids:
        done += one(oid)
    return done


def join_waiting_list(s, customer_id, event_id, category, qty, now):
    if not 1 <= qty <= MAX_SEATS:
        return None

    def work():
        if not s.run("select 1 from event_price where event_id = %d and category = %s for update" % (event_id, lit(category))):
            raise _Stop(None)
        if not s.run("select 1 from customer where id = %d" % customer_id):
            raise _Stop(None)
        venue = int(s.run("select venue_id from event where id = %d" % event_id)[0][0])
        free = int(s.run("select count(*) from seat s where s.venue_id = %d and s.category = %s and not exists "
                         "(select 1 from hold h where h.event_id = %d and h.seat_id = s.id)" % (venue, lit(category), event_id))[0][0])
        if free >= qty:
            raise _Stop(None)                                              # seats are free: reserve them instead
        if s.run("select 1 from waiting where event_id = %d and category = %s and customer_id = %d" % (event_id, lit(category), customer_id)):
            raise _Stop(None)
        s.run("insert into waiting (event_id, category, customer_id, qty) values (%d, %s, %d, %d)" % (event_id, lit(category), customer_id, qty))
        return int(s.run("select position from v_waiting where event_id = %d and category = %s and customer_id = %d" % (event_id, lit(category), customer_id))[0][0])
    return tx(s, work)


def daily_report(s, day):
    lo, hi = day * 1440, (day + 1) * 1440
    rows = s.run("select o.event_id, "
                 "coalesce(sum(o.seats) filter (where p.kind = 'paid'), 0), "
                 "coalesce(sum(p.amount_cents) filter (where p.kind = 'paid'), 0), "
                 "coalesce(sum(p.amount_cents) filter (where p.kind = 'refund'), 0) "
                 "from payment p join orders o on o.id = p.order_id where p.at >= %d and p.at < %d group by o.event_id order by o.event_id" % (lo, hi))
    return [tuple(int(x) for x in r) for r in rows]


def change_price(s, event_id, category, new_cents, now, who):
    def work():
        s.run("select set_config('ticket.now', '%d', true), set_config('ticket.who', %s, true)" % (now, lit(who)))
        s.run("select price_cents from event_price where event_id = %d and category = %s for update" % (event_id, lit(category)))
        s.run("update event_price set price_cents = %d where event_id = %d and category = %s" % (new_cents, event_id, lit(category)))
    tx(s, work)
