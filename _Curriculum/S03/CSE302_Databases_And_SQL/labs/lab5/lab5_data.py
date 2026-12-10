#!/usr/bin/env python3
"""Data and queries for Lab 5, Part B (shared by the lab steps and the grader).

    python lab5_data.py load            create database lab5 with the 300,000-row table `orders` (dataset 1)
    python lab5_data.py report [FILE]   (re)build lab5, run FILE (default lab5_indexes.sql), print the pages of every query
                                        and the cost of the insert batch, with the budgets
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg

ROWS = 300000
MAX_INDEXES = 3


def h(i, seed, k):
    """a deterministic pseudo-random non-negative integer from row number i (SQL expression text)"""
    return "abs(('x' || substr(md5(%s::text || ':%d:%d'), 1, 8))::bit(32)::int)" % (i, seed, k)


def load(db, seed=1):
    """Create database `db` with the table orders: 300,000 rows, primary key on id, no other index. Statistics are gathered."""
    pg.ensure_started()
    pg.recreate_db(db)
    pg.query("""create table orders (
        id bigint generated always as identity primary key,
        customer_id int not null,
        status text not null,
        created_at timestamp not null,
        amount int not null,
        region int not null,
        email text not null,
        note text not null)""", db=db)
    cols = "customer_id, status, created_at, amount, region, email, note"
    pg.query("""insert into orders (%s)
        select 1 + %s %% 5000,
               case when %s %% 1000 < 3 then 'open' when %s %% 1000 < 50 then 'refunded' else 'done' end,
               timestamp '2025-01-01' + i * interval '1 minute',
               %s %% 10000,
               %s %% 20,
               'User' || (%s %% 10000000) || '@Example.com',
               repeat('n', 40)
        from generate_series(1, %d) i""" % (cols, h("i", seed, 1), h("i", seed, 2), h("i", seed, 2), h("i", seed, 3), h("i", seed, 4), h("i", seed, 5), ROWS), db=db)
    pg.query("analyze orders", db=db)


def new_rows_sql(seed=1, n=1000):
    """INSERT ... SELECT of n new orders (ids continue, created_at after the existing rows)"""
    return """insert into orders (customer_id, status, created_at, amount, region, email, note)
        select 1 + %s %% 5000, case when %s %% 1000 < 3 then 'open' else 'done' end,
               timestamp '2025-01-01' + i * interval '1 minute', %s %% 10000, %s %% 20,
               'User' || (%s %% 10000000) || '@Example.com', repeat('n', 40)
        from generate_series(%d, %d) i""" % (h("i", seed, 11), h("i", seed, 12), h("i", seed, 13), h("i", seed, 14), h("i", seed, 15), ROWS + 1, ROWS + n)


def queries(db):
    """The six queries with the parameters this dataset needs, and each page budget. Returns [(name, sql, budget)]."""
    cust = pg.value("select customer_id from orders group by 1 having count(*) = 60 order by 1 limit 1", db=db)
    email = pg.value("select email from orders where id = 4242", db=db)
    last = pg.value("select max(created_at) from orders", db=db)
    heap = int(pg.value("select pg_relation_size('orders') / 8192", db=db))
    return [
        ("Q1 all orders of one customer", "select * from orders where customer_id = %s" % cust, 100),
        ("Q2 the 3 newest orders of that customer", "select * from orders where customer_id = %s order by created_at desc limit 3" % cust, 12),
        ("Q3 the 20 newest open orders", "select * from orders where status = 'open' order by created_at desc limit 20", 40),
        ("Q4 find an order by e-mail, any capitalisation", "select * from orders where lower(email) = lower('%s')" % email.upper(), 12),
        ("Q5 open orders in the last 3 days", "select count(*) from orders where status = 'open' and created_at >= timestamp '%s' - interval '3 days'" % last, 30),
        ("Q6 revenue per region (touches every row)", "select region, count(*), sum(amount) from orders group by region", heap + 50),
    ]


# budgets for the insert batch of 1,000 rows after a CHECKPOINT (measured with EXPLAIN (ANALYZE, BUFFERS, WAL))
DIRTY_BUDGET = 1700
WAL_BUDGET = 13_000_000


def pages_of(db, sql, settings=None):
    plan = pg.explain(sql, db=db, settings=settings)["Plan"]
    return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"], plan


def insert_cost(db, seed=1, n=1000):
    pg.query("checkpoint", db=db)
    sql = "explain (analyze, buffers, wal, timing off, format json) " + new_rows_sql(seed, n)
    plan = json.loads("\n".join(r[0] for r in pg.query(sql, db=db)))[0]["Plan"]
    return int(plan["Shared Dirtied Blocks"]), int(plan["WAL Bytes"])


def statements(text):
    """the SQL statements of a file, comments removed"""
    text = re.sub(r"--[^\n]*", "", text)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return [s.strip() for s in text.split(";") if s.strip()]


def apply_indexes(db, path):
    """Run the student's file after checking that it holds only CREATE INDEX statements; returns the number of indexes created."""
    stmts = statements(open(path, encoding="utf-8").read())
    for s in stmts:
        if not re.match(r"create\s+(unique\s+)?index\b", s, re.I):
            raise ValueError("only CREATE INDEX statements are allowed, found: %s" % s[:60].replace("\n", " "))
    for s in stmts:
        pg.query(s, db=db)
    pg.query("analyze orders", db=db)
    return int(pg.value("select count(*) from pg_index i join pg_class c on c.oid = i.indrelid where c.relname = 'orders' and not i.indisprimary", db=db))


def report(path):
    db = "lab5"
    load(db)
    n = apply_indexes(db, path)
    print("indexes created: %d (at most %d allowed)" % (n, MAX_INDEXES))
    for name, sql, budget in queries(db):
        pages, plan = pages_of(db, sql)
        print("%-48s %6d pages (budget %6d)  %s" % (name, pages, budget, "ok" if pages <= budget else "OVER"))
    dirt, wal = insert_cost(db)
    print("%-48s %6d pages (budget %6d)  %s" % ("insert of 1,000 rows: pages dirtied", dirt, DIRTY_BUDGET, "ok" if dirt <= DIRTY_BUDGET else "OVER"))
    print("%-48s %6d bytes (budget %6d)  %s" % ("insert of 1,000 rows: WAL written", wal, WAL_BUDGET, "ok" if wal <= WAL_BUDGET else "OVER"))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "load":
        load("lab5")
        print("database lab5 ready: %s rows" % pg.value("select count(*) from orders", db="lab5"))
    elif len(sys.argv) >= 2 and sys.argv[1] == "report":
        report(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "lab5_indexes.sql"))
    else:
        print(__doc__)
        sys.exit(2)
