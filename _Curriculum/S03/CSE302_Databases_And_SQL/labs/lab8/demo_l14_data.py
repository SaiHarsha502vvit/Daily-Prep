"""Single-server and simulated parts of lecture L14: partitions, sharding, quorum, column store, documents."""
import hashlib
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clusters as cl  # noqa: E402
pg = cl.pg
DB = "l14"


def q(sql, db=DB):
    return pg.query(sql, db=db)


def table(rows, head):
    rows = [[str(x) for x in r] for r in rows]
    widths = [max(len(c) for c in col) for col in zip(head, *rows)]
    line = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |"
    print(line(head))
    print("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for r in rows:
        print(line(r))


def fresh():
    pg.ensure_started()
    pg.recreate_db(DB)


def pages(sql):
    plan = pg.explain(sql, db=DB)["Plan"]
    return plan.get("Shared Hit Blocks", 0) + plan.get("Shared Read Blocks", 0)


def wal_bytes():
    return int(pg.value("select wal_bytes::bigint from pg_stat_wal", db=DB))


# ------------------------------------------------------------------------------------------------ partitions

def cmd_partition():
    fresh()
    q("""create table sale (id bigint, sold date not null, amount int) partition by range (sold)""")
    for m in range(1, 7):
        q("create table sale_2026_%02d partition of sale for values from ('2026-%02d-01') to ('2026-%02d-01')" % (m, m, m + 1))
    q("insert into sale select g, date '2026-01-01' + (g % 181), (g * 7919) % 1000 from generate_series(1, 60000) g")
    q("create index on sale (sold)")
    q("analyze sale")
    print("partitions: six months, 60000 rows")
    table(q("select p::text, count(*), pg_relation_size(p) / 8192 from (select tableoid::regclass p from sale) x group by p order by p::text"), ["partition", "rows", "pages"])
    # pruning
    for label, where in (("one day", "sold = date '2026-03-10'"), ("one month", "sold >= date '2026-03-01' and sold < date '2026-04-01'"), ("no condition on the key", "amount = 7")):
        plan = pg.explain("select count(*) from sale where " + where, db=DB, analyze=False)
        names = sorted({n["Relation Name"] for n in pg.plan_nodes(plan) if "Relation Name" in n and n["Relation Name"].startswith("sale_")})
        print("%-26s scans %d of 6 partitions: %s" % (label, len(names), ", ".join(n[5:] for n in names)))
    # dropping old data
    n_del = q("select count(*) from sale where sold < date '2026-02-01'")[0][0]
    before = wal_bytes()
    q("delete from sale where sold < date '2026-02-01'")
    d_wal = wal_bytes() - before
    dead = q("select n_dead_tup from pg_stat_all_tables where relname = 'sale_2026_01'")
    q("vacuum sale_2026_01")
    q("drop table sale_2026_01")           # restore the shape for the detach test
    q("create table sale_2026_01 partition of sale for values from ('2026-01-01') to ('2026-02-01')")
    q("insert into sale select g, date '2026-01-01' + (g % 31), 1 from generate_series(1, 10000) g")
    n_rows = q("select count(*) from sale_2026_01")[0][0]
    before = wal_bytes()
    q("alter table sale detach partition sale_2026_01")
    q("drop table sale_2026_01")
    a_wal = wal_bytes() - before
    print("removing one month of data: DELETE of %s rows wrote %d bytes of WAL; DETACH and DROP of %s rows wrote %d bytes"
          % (n_del, d_wal, n_rows, a_wal))
    print("DETACH writes less than a hundredth of the DELETE log: %s" % ("yes" if a_wal * 100 < d_wal else "no"))


# ------------------------------------------------------------------------------------------------ sharding

def h(key):
    return int(hashlib.md5(str(key).encode()).hexdigest(), 16)


def cmd_shardkey():
    rnd = random.Random(7)
    # 100,000 orders: customer ids are skewed (a few customers order a lot), order ids are sequential
    customers = [int(rnd.paretovariate(1.2)) % 5000 for _ in range(100000)]
    n = 4
    rows = []
    by_hash_cust = [0] * n
    by_hash_order = [0] * n
    by_range_order = [0] * n
    by_range_cust = [0] * n
    for oid, c in enumerate(customers):
        by_hash_cust[h(c) % n] += 1
        by_hash_order[h(oid) % n] += 1
        by_range_order[min(oid * n // 100000, n - 1)] += 1
        by_range_cust[min(c * n // 5000, n - 1)] += 1
    # new orders arrive: the last 10,000 orders only (what is hot right now)
    recent_range_order = [0] * n
    for oid in range(90000, 100000):
        recent_range_order[min(oid * n // 100000, n - 1)] += 1
    table([["hash(customer)", *by_hash_cust], ["hash(order id)", *by_hash_order], ["range(customer id)", *by_range_cust], ["range(order id)", *by_range_order]],
          ["key", "shard 0", "shard 1", "shard 2", "shard 3"])
    print("the 10,000 newest orders, by range(order id): %s" % recent_range_order)
    top = max(set(customers), key=customers.count)
    print("the busiest customer has %d of 100000 orders (%.1f%%) and they all sit on one shard under hash(customer)" % (customers.count(top), 100 * customers.count(top) / 100000))


def ring(nodes, vnodes=64):
    pts = sorted((h("%s#%d" % (nd, v)), nd) for nd in nodes for v in range(vnodes))
    return pts


def lookup(pts, key):
    import bisect
    i = bisect.bisect(pts, (h(key), "~"))
    return pts[i % len(pts)][1]


def cmd_reshard():
    keys = range(100000)
    old, new = list(range(4)), list(range(5))
    moved_mod = sum(1 for k in keys if h(k) % 4 != h(k) % 5)
    r4, r5 = ring(["n%d" % i for i in range(4)]), ring(["n%d" % i for i in range(5)])
    moved_ring = sum(1 for k in keys if lookup(r4, k) != lookup(r5, k))
    counts = {}
    for k in keys:
        counts[lookup(r5, k)] = counts.get(lookup(r5, k), 0) + 1
    table([["hash(key) mod N, 4 -> 5 shards", moved_mod, "%.1f%%" % (moved_mod / 1000)],
           ["consistent hashing (64 points per shard), 4 -> 5 shards", moved_ring, "%.1f%%" % (moved_ring / 1000)],
           ["the least that is possible (the new shard's fair share)", 20000, "20.0%"]],
          ["method", "keys that change shard (of 100000)", "share"])
    print("keys per shard on the 5-shard ring: %s" % ", ".join(str(counts[k]) for k in sorted(counts)))


# ------------------------------------------------------------------------------------------------ quorum

def cmd_quorum():
    n = 5
    print("five boxes: A B C D E.  A network cut splits them into {A, B} and {C, D, E}.")
    rows = []
    for name, groups in (("cut 2 + 3", [2, 3]), ("cut 1 + 4", [1, 4]), ("three groups 2 + 2 + 1", [2, 2, 1])):
        maj = n // 2 + 1
        who = ["%d box(es): %s" % (g, "may decide" if g >= maj else "must wait") for g in groups]
        rows.append([name, "; ".join(who), sum(g >= maj for g in groups)])
    table(rows, ["failure", "what each side may do (majority = 3)", "sides that may decide"])
    print("without a majority rule (each side picks its own leader): sides that decide = number of sides")
    rows = []
    for nn in (3, 4, 5, 6, 7):
        maj = nn // 2 + 1
        rows.append([nn, maj, nn - maj, "yes" if 2 * maj > nn else "no"])
    table(rows, ["boxes N", "majority", "boxes that may fail while it still works", "two majorities always share a box"])
    rows = []
    for w, r in ((5, 1), (3, 3), (2, 2), (1, 5), (4, 2), (3, 2)):
        rows.append([w, r, "yes" if w + r > 5 else "no", "the %d box(es) of a read always include one that saw the newest write" % r if w + r > 5 else "a read may miss the newest write"])
    table(rows, ["write to W boxes", "read from R boxes", "W + R > 5", "meaning"])


# ------------------------------------------------------------------------------------------------ column store

def cmd_colstore():
    rows, cols, regions = 1_000_000, 12, 20
    page = 8192
    row_bytes = 24 + 4 * cols             # header + 12 int4 columns
    per_page_row = page // (row_bytes + 4)
    row_pages = -(-rows // per_page_row)
    # column store: values only, 4 bytes each; the region column sorted gives runs
    per_page_col = page // 4
    col_pages = -(-rows // per_page_col)
    # run-length coding of a sorted low-cardinality column: (value, run length) pairs, 8 bytes each
    run_pages = max(1, -(-(regions * 8) // page))
    # compressing the amount column: 10 bits instead of 32
    comp_pages = -(-(rows * 10) // (page * 8))
    print("SIMULATION: %d rows, %d int columns; query: sum(amount) group by region" % (rows, cols))
    table([["row store: whole rows on every page", row_pages],
           ["column store: columns amount and region only (2 columns)", 2 * col_pages],
           ["column store, region sorted and run-length coded, amount packed in 10 bits", run_pages + comp_pages]],
          ["layout", "pages read"])
    print("fetching one whole row: row store 1 page, column store %d pages (one per column)" % cols)


# ------------------------------------------------------------------------------------------------ documents

def cmd_docs():
    fresh()
    rnd = random.Random(11)
    q("create table customer (id int primary key, name text)")
    q("create table orders (id int primary key, customer_id int references customer, placed date)")
    q("create table order_item (order_id int references orders, line int, product text, qty int, primary key (order_id, line))")
    q("create table orders_doc (id int primary key, doc jsonb)")
    q("insert into customer select g, 'customer ' || g from generate_series(1, 1000) g")
    products = ["p%02d" % i for i in range(40)]
    ords, items, docs = [], [], []
    for oid in range(1, 20001):
        cid = rnd.randint(1, 1000)
        n = rnd.randint(1, 5)
        lines = [(oid, i + 1, rnd.choice(products), rnd.randint(1, 9)) for i in range(n)]
        ords.append("(%d,%d,date '2026-01-01' + %d)" % (oid, cid, oid % 300))
        items += ["(%d,%d,'%s',%d)" % l for l in lines]
        docs.append("(%d, '%s'::jsonb)" % (oid, '{"customer": %d, "placed": %d, "items": [%s]}' % (cid, oid % 300, ",".join('{"product": "%s", "qty": %d}' % (l[2], l[3]) for l in lines))))
    q("insert into orders values " + ",".join(ords))
    q("insert into order_item values " + ",".join(items))
    q("insert into orders_doc values " + ",".join(docs))
    q("create index on orders_doc using gin (doc jsonb_path_ops)")
    q("analyze")
    size = lambda t: int(pg.value("select pg_relation_size('%s')" % t, db=DB)) // 8192
    print("pages: orders %d, order_item %d, orders_doc %d (+ TOAST %s)" % (size("orders"), size("order_item"), size("orders_doc"),
          pg.value("select pg_relation_size(reltoastrelid) / 8192 from pg_class where relname = 'orders_doc'", db=DB)))
    tests = [
        ("one order with its items",
         "select o.id, o.placed, i.product, i.qty from orders o join order_item i on i.order_id = o.id where o.id = 777",
         "select doc from orders_doc where id = 777"),
        ("total quantity of product p07 over all orders",
         "select sum(qty) from order_item where product = 'p07'",
         "select sum((i->>'qty')::int) from orders_doc d, jsonb_array_elements(d.doc->'items') i where i->>'product' = 'p07'"),
        ("all orders of customer 5 (the relational side has an index)",
         "select o.id from orders o where o.customer_id = 5",
         "select id from orders_doc where doc @> '{\"customer\": 5}'"),
    ]
    q("create index on orders (customer_id)")
    q("analyze")
    rows = []
    for name, rel, doc in tests:
        rows.append([name, pages(rel), pages(doc)])
    table(rows, ["question", "pages read, relational", "pages read, document"])
    # one change: raise the quantity of one item by one: bytes of log
    b = wal_bytes()
    q("update order_item set qty = qty + 1 where order_id = 777 and line = 1")
    rel_wal = wal_bytes() - b
    b = wal_bytes()
    q("update orders_doc set doc = jsonb_set(doc, '{items,0,qty}', ((doc->'items'->0->>'qty')::int + 1)::text::jsonb) where id = 777")
    doc_wal = wal_bytes() - b
    print("changing the quantity of one item: relational wrote %d bytes of WAL, document wrote %d bytes" % (rel_wal, doc_wal))
