#!/usr/bin/env python3
"""Seeded data generator of the ticket-office project. Provided: do not edit.

`staging` is the fixed shape in which the data arrives; your `load.sql` copies it into your own tables.
    staging.venue(id, name)
    staging.seat(id, venue_id, row_no, seat_no, category)             category is 'A', 'B' or 'C'
    staging.event(id, venue_id, title, starts_at)                      times are whole minutes
    staging.event_price(event_id, category, price_cents)
    staging.customer(id, name, email)
    staging.sale(order_id, customer_id, event_id, seat_id, price_cents, paid_at)    one row per sold ticket;
                                   tickets with the same order_id are one paid order (created 5 minutes before paid_at)
Usage:  python gen_data.py small|big [seed]     prints the sizes
"""
import os
import random
import sys

T0 = 1_000_000                    # the first minute of the story; "now" of every scenario is T0 plus something
STAGING = """
create schema staging;
create table staging.venue (id int, name text);
create table staging.seat (id int, venue_id int, row_no int, seat_no int, category text);
create table staging.event (id int, venue_id int, title text, starts_at int);
create table staging.event_price (event_id int, category text, price_cents int);
create table staging.customer (id int, name text, email text);
create table staging.sale (order_id int, customer_id int, event_id int, seat_id int, price_cents int, paid_at int);
"""
CATEGORY_PRICE = {"A": 8000, "B": 5000, "C": 2500}


def build(venues, rows, per_row, events_per_venue, customers, sold_share, seed):
    r = random.Random(seed)
    d = {"venue": [], "seat": [], "event": [], "event_price": [], "customer": [], "sale": []}
    sid = 0
    seats_of = {}
    for v in range(1, venues + 1):
        d["venue"].append((v, "Venue %d" % v))
        seats_of[v] = []
        for row in range(1, rows + 1):
            cat = "A" if row <= rows // 5 else ("B" if row <= rows * 3 // 5 else "C")
            for n in range(1, per_row + 1):
                sid += 1
                d["seat"].append((sid, v, row, n, cat))
                seats_of[v].append((sid, cat))
    eid = 0
    for v in range(1, venues + 1):
        for k in range(events_per_venue):
            eid += 1
            d["event"].append((eid, v, "Event %d" % eid, T0 + 20_000 + 700 * eid + 40_000 * (eid % 7)))
            for cat, p in CATEGORY_PRICE.items():
                d["event_price"].append((eid, cat, p + 100 * (eid % 5)))
    for c in range(1, customers + 1):
        domain = "uni.example" if c % 4 == 0 else "mail.example"
        d["customer"].append((c, "Customer %d" % c, "c%d@%s" % (c, domain)))
    price = {(e, c): p for e, c, p in d["event_price"]}
    oid = 0
    for e in d["event"]:
        ev, v = e[0], e[1]
        seats = list(seats_of[v])
        r.shuffle(seats)
        take = int(len(seats) * sold_share)
        i = 0
        while i < take:
            oid += 1
            n = min(r.choice([1, 2, 2, 3, 4]), take - i)
            cust = int(r.paretovariate(1.3)) % customers + 1
            paid = T0 - r.randint(1000, 90_000)
            for sidx, cat in seats[i:i + n]:
                d["sale"].append((oid, cust, ev, sidx, price[(ev, cat)], paid))
            i += n
    return d


def small(seed=1):
    d = build(2, 5, 6, 2, 40, 0.0, seed)
    d["event"][3] = (4, 2, "Event 4", T0 + 100)               # starts soon: only half is refunded
    d["sale"] = [(1, 1, 1, 1, 8100, T0 - 500), (1, 1, 1, 2, 8100, T0 - 500), (2, 2, 1, 3, 8100, T0 - 400)]
    return d


def big(seed=7):
    return build(10, 100, 50, 30, 150_000, 0.40, seed)


def sql_value(x):
    return "null" if x is None else ("'%s'" % x.replace("'", "''") if isinstance(x, str) else str(x))


def load_inserts(d):
    """SQL text that creates and fills the staging schema (for small data)."""
    out = [STAGING]
    for t, rows in d.items():
        for i in range(0, len(rows), 200):
            out.append("insert into staging.%s values %s;" % (t, ",".join("(%s)" % ",".join(sql_value(x) for x in row) for row in rows[i:i + 200])))
    return "\n".join(out)


def write_csv(d, folder):
    os.makedirs(folder, exist_ok=True)
    for t, rows in d.items():
        with open(os.path.join(folder, t + ".csv"), "w", encoding="utf-8", newline="") as f:
            for row in rows:
                f.write(",".join(("\"%s\"" % x) if isinstance(x, str) else str(x) for x in row) + "\n")


def load_copy_sql(folder):
    p = folder.replace("\\", "/")
    return STAGING + "\n".join("copy staging.%s from '%s/%s.csv' csv;" % (t, p, t) for t in ("venue", "seat", "event", "event_price", "customer", "sale"))


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "small"
    d = (small if kind == "small" else big)(*([int(sys.argv[2])] if len(sys.argv) > 2 else []))
    print({k: len(v) for k, v in d.items()})
