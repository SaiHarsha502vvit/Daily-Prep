#!/usr/bin/env python3
"""Data, queries and budgets for Lab 6, Part C (shared by the lab steps and the grader).

    python lab6_data.py load [1|2]      build database lab6 (dataset 1, the one in the lab text, or dataset 2)
    python lab6_data.py originals       run the four original queries on dataset 1 and print their pages
    python lab6_data.py report [FILE]   build dataset 1, apply FILE (default lab6_tuning.sql), print results and pages per query

The tables (dataset 1):
    place(id, country, city, name)       30,000 rows;  10 cities, 2 per country: the city decides the country
    visit(id, place_id, day, amount)     400,000 rows; indexes: primary key and visit(place_id); vacuumed after loading
    refund(id, visit_id, amount)         600 rows; visit_id may be NULL
Statistics were gathered for visit and refund after loading, but never for place.  Autovacuum is off, as everywhere in this course.
"""
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, ".."))
import pgcourse as pg  # noqa: E402

# Everything that differs between the two datasets: sizes, seeds, and the constants the queries use.
DATASETS = {
    1: dict(seed=1, places=30000, visits=400000, refunds=600, nulls=7, country=3, city=5, month="2026-03-01", offset=150000),
    2: dict(seed=2, places=28000, visits=360000, refunds=540, nulls=11, country=2, city=3, month="2025-11-01", offset=120000),
}
MAX_INDEXES = 2
QUERY_NAMES = ("q1", "q2", "q3", "q4")

# The four slow queries.  :name is replaced by the constant of the dataset the grader is using.
ORIGINAL = {
    "q1": """select count(*), sum(v.amount)
from visit v join place p on p.id = v.place_id
where p.country = :country and p.city = :city""",
    "q2": """select count(*), sum(amount)
from visit
where date_trunc('month', day) = date ':month'""",
    "q3": """select id, day, amount
from visit
order by day, id
offset :offset limit 20""",
    "q4": """select count(*)
from refund r
where r.visit_id not in (select id from visit)""",
}

# What a correct rewrite looks like; the grader uses these to know the right answer for q4 (the original is too slow to run).
REFERENCE_Q4 = """select count(*) from refund r
where r.visit_id is not null and not exists (select 1 from visit v where v.id = r.visit_id)"""

# Page budgets (shared + temp blocks read or written, from EXPLAIN (ANALYZE, BUFFERS)), measured with a margin
BUDGET = {"q1": 9000, "q2": 900, "q3": 1500, "q4": 12000}


def h(i, k, seed):
    return "abs(('x' || substr(md5(%s::text || ':%d:%d'), 1, 8))::bit(32)::int)" % (i, k, seed)


def load(db, dataset=1):
    p = DATASETS[dataset]
    s = p["seed"]
    pg.ensure_started()
    pg.recreate_db(db)
    pg.query("create table place (id int primary key, country int not null, city int not null, name text not null)", db=db)
    pg.query("create table visit (id int primary key, place_id int not null, day date not null, amount int not null)", db=db)
    pg.query("create table refund (id int primary key, visit_id int, amount int not null)", db=db)
    # 10 cities, 2 per country: the city decides the country
    pg.query("""insert into place select i, (c - 1) / 2 + 1, c, 'place ' || i
                from (select i, 1 + %s %% 10 as c from generate_series(1, %d) i) q""" % (h("i", 1, s), p["places"]), db=db)
    pg.query("""insert into visit select i, 1 + %s %% %d, date '2024-01-01' + (%s %% 1095)::int, 1 + %s %% 500
                from generate_series(1, %d) i""" % (h("i", 2, s), p["places"], h("i", 3, s), h("i", 4, s), p["visits"]), db=db)
    # refunds: most point at a visit that exists; about a third point at a visit id that does not; a few have no visit at all
    pg.query("""insert into refund select i,
                  case when i <= %d then null when %s %% 3 = 0 then %d + i else 1 + %s %% %d end, 1 + %s %% 100
                from generate_series(1, %d) i""" % (p["nulls"], h("i", 5, s), p["visits"], h("i", 6, s), p["visits"], h("i", 7, s), p["refunds"]), db=db)
    pg.query("create index visit_place on visit (place_id)", db=db)
    pg.query("analyze visit", db=db)
    pg.query("analyze refund", db=db)
    pg.query("vacuum visit", db=db)


def substitute(sql, dataset):
    p = DATASETS[dataset]
    return re.sub(r"(?<!:):([a-z_]+)", lambda m: str(p[m.group(1)]), sql)


def pages(db, sql):
    """Shared plus temp blocks touched by the statement, and the rows it returns (from EXPLAIN ANALYZE)."""
    plan = pg.explain(sql, db=db)["Plan"]
    return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"] + plan["Temp Read Blocks"] + plan["Temp Written Blocks"]


def statements(text):
    text = re.sub(r"--[^\n]*", "", text)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return [s.strip() for s in text.split(";") if s.strip()]


def parse_file(path):
    """Returns (setup statements, {query name: SQL text}).  The file has the sections `-- @setup`, `-- @q1` ... `-- @q4`."""
    sections, cur = {}, None
    for line in open(path, encoding="utf-8").read().splitlines():
        m = re.match(r"\s*--\s*@(\w+)\s*$", line)
        if m:
            cur = m.group(1).lower()
            sections.setdefault(cur, [])
        elif cur:
            sections[cur].append(line)
    unknown = set(sections) - {"setup"} - set(QUERY_NAMES)
    if unknown:
        raise ValueError("unknown section(s) in the file: %s" % ", ".join("-- @" + u for u in sorted(unknown)))
    setup = statements("\n".join(sections.get("setup", [])))
    queries = {}
    for name in QUERY_NAMES:
        if name not in sections:
            raise ValueError("the file has no section -- @%s" % name)
        qs = statements("\n".join(sections[name]))
        if len(qs) != 1:
            raise ValueError("section -- @%s must hold exactly one statement, found %d" % (name, len(qs)))
        queries[name] = qs[0]
    return setup, queries


def check_setup(setup):
    """Only CREATE INDEX, CREATE STATISTICS and ANALYZE are allowed, and at most MAX_INDEXES indexes."""
    n = 0
    for s in setup:
        if re.match(r"create\s+(unique\s+)?index\b", s, re.I):
            n += 1
        elif not re.match(r"(create\s+statistics\b|analy[sz]e\b)", s, re.I):
            raise ValueError("only CREATE INDEX, CREATE STATISTICS and ANALYZE are allowed in -- @setup, found: %s" % s[:60].replace("\n", " "))
    if n > MAX_INDEXES:
        raise ValueError("%d indexes created, at most %d are allowed" % (n, MAX_INDEXES))


def check_query(name, sql):
    if not re.match(r"(select|with)\b", sql, re.I):
        raise ValueError("%s must be a SELECT (or WITH ... SELECT), it starts with: %s" % (name, sql[:30]))
    if re.search(r"\b(insert|update|delete|truncate|drop|alter|create|grant|copy|vacuum|analy[sz]e)\b", sql, re.I):
        raise ValueError("%s contains a word that changes the database" % name)


RO = {"default_transaction_read_only": "on"}


def run_query(db, sql):
    """Result rows of a query, as a list of tuples of text, in the order the server returns them."""
    return [tuple(r) for r in pg.query(sql, db=db, timeout=300, settings=RO)]


def apply_setup(db, setup):
    for s in setup:
        pg.query(s, db=db)


def report(path):
    db = "lab6"
    load(db, 1)
    setup, queries = parse_file(path)
    check_setup(setup)
    apply_setup(db, setup)
    for name in QUERY_NAMES:
        check_query(name, queries[name])
        sql = substitute(queries[name], 1)
        ref = substitute(ORIGINAL[name] if name != "q4" else REFERENCE_Q4, 1)
        same = run_query(db, sql) == run_query(db, ref)
        n = pages(db, sql)
        print("%s  %7d pages (budget %6d)  %s  %s" % (name, n, BUDGET[name], "ok  " if n <= BUDGET[name] else "OVER", "same result" if same else "DIFFERENT RESULT"))


def originals():
    db = "lab6"
    load(db, 1)
    for name in QUERY_NAMES:
        sql = substitute(ORIGINAL[name], 1)
        if name == "q4":
            print("q4 (the original is slow: run once)")
        print("%s  %7d pages  budget %d" % (name, pages(db, sql), BUDGET[name]))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "load":
        ds = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        load("lab6", ds)
        print("database lab6 ready (dataset %d): %s places, %s visits, %s refunds" % (ds, *[pg.value("select count(*) from " + t, db="lab6") for t in ("place", "visit", "refund")]))
    elif len(sys.argv) >= 2 and sys.argv[1] == "originals":
        originals()
    elif len(sys.argv) >= 2 and sys.argv[1] == "report":
        report(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "lab6_tuning.sql"))
    else:
        print(__doc__)
        sys.exit(2)
