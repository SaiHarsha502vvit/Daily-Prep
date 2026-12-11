#!/usr/bin/env python3
"""Demo for lecture L09 (query execution).  Usage: python demo_l09.py COMMAND

Engine part (no database needed; two tiny tables on numbered pages, then bigger ones):
    iterator   the iterator model, one next() call at a time
    pipeline   LIMIT through a pipeline and through a sort: count the tuples and pages
    sort       external merge sort: the runs after every pass
    sortcost   the sort formula against counted transfers
    nlj        tuple nested loop join, step by step      bnl   block nested loop      inlj  index nested loop
    smj        sort-merge join with duplicates on both sides, step by step
    hash       hash join in memory, with the bucket contents
    grace      grace hash join: the partitions        hybrid   hybrid hash join
    costs      every join against its formula for several memory sizes, and which one wins
    variants   semi, anti and outer joins; NOT IN and NULL
    agg        aggregation by sorting and by hashing
PostgreSQL part (uses the course server; database l09):
    pgload     build the tables used below
    pgjoins    one query, three join methods, forced
    pgread     read an EXPLAIN (ANALYZE, BUFFERS) plan line by line
    pgbatches  a hash join and a sort that do not fit in work_mem: batches and temp blocks
    pgagg      HashAggregate and GroupAggregate
"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, ".."))
import random  # noqa: E402

from engine import Engine  # noqa: E402
import volcano as v  # noqa: E402

STUDENT = [(1, "Ines", 22), (2, "Jonas", 19), (3, "Kira", 24), (4, "Lukas", 20), (5, "Mara", 23), (6, "Nils", 25)]
REG = [(2, "C1"), (1, "C2"), (3, "C1"), (1, "C1"), (5, "C2"), (2, "C2"), (6, "C1"), (1, "C3")]


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")


def pages_of(eng, name):
    return ["%s[%d] = %s" % (name, i, " ".join(str(t[0]) if len(t) > 2 else "%s:%s" % t for t in p)) for i, p in enumerate(eng.files[name])]


# ------------------------------------------------------------------------------------------------ iterator model
def cmd_iterator():
    eng = Engine(2, 4)
    eng.load("student", STUDENT)
    print("student, 3 pages of 2 rows: " + "; ".join("page %d = %s" % (i, [t[1] for t in p]) for i, p in enumerate(eng.files["student"])))
    scan = v.Scan(eng, "student")
    flt = v.Filter(scan, lambda t: t[2] > 20, "age > 20")
    lim = v.Limit(flt, 2)
    root = v.Project(lim, [1])
    print("\nselect name from student where age > 20 limit 2\n")
    for line in root.tree():
        pass
    root.open()
    rows, reads_seen = [], 0
    call = 0
    while True:
        call += 1
        before = (scan.produced, flt.produced, lim.produced)
        r0 = eng.reads
        t = root.next()
        rows.append((call, "next() on Project", eng.reads - r0, scan.produced - before[0], flt.produced - before[1],
                     "%s" % (t,) if t else "None (done)"))
        if t is None:
            break
    root.close()
    table(["call", "asked", "pages read in this call", "rows Scan handed up", "rows Filter handed up", "answer"], rows)
    print("\ntotal: %d page reads; Scan produced %d of 6 rows" % (eng.reads, scan.produced))


def cmd_pipeline():
    eng = Engine(10, 4)
    rnd = random.Random(5)
    eng.load("t", [(i, rnd.randrange(1000), "x" * 5) for i in range(1000)])
    print("t: 1000 rows, 100 pages. Frames held at the end: checked.")
    rows = []
    for name, build in (
        ("Limit 3 over Filter over Scan", lambda: v.Limit(v.Filter(v.Scan(eng, "t"), lambda t: t[1] < 500, "col1 < 500"), 3)),
        ("Limit 3 over Sort over Scan", lambda: v.Limit(v.SortOp(v.Scan(eng, "t"), 1), 3)),
    ):
        eng.reads = 0
        root = build()
        out = v.run(root)
        tree = root.tree()
        rows.append((name, eng.reads, "; ".join(x.strip() for x in tree)))
        assert eng.frames == 0
    table(["plan", "pages read", "tuples produced per operator (top first)"], rows)


# ------------------------------------------------------------------------------------------------ external sort
def cmd_sort():
    eng = Engine(2, 3)
    keys = [7, 3, 9, 1, 12, 5, 8, 2, 11, 4, 10, 6]
    eng.load("T", [(k,) for k in keys])
    print("T has 12 tuples on 6 pages of 2; memory B = 3 frames")
    print("T = " + "  ".join("page%d%s" % (i, [t[0] for t in p]) for i, p in enumerate(eng.files["T"])))
    log = []
    eng.reads = eng.writes = 0
    v.ext_sort(eng, "T", "T_sorted", 0, log)
    rows = []
    for i, runs in enumerate(log):
        rows.append((i, len(runs), "  ".join("[" + " ".join(str(t[0]) for t in r) + "]" for r in runs)))
    table(["after pass", "runs", "contents of the runs"], rows)
    print("\npasses = %d, reads = %d, writes = %d, total = %d; formula 2 * N * passes = 2 * 6 * %d = %d" % (
        v.passes(6, 3), eng.reads, eng.writes, eng.transfers, v.passes(6, 3), v.sort_cost(6, 3)))
    print("sorted: " + " ".join(str(t[0]) for t in eng.tuples("T_sorted")))


def cmd_sortcost():
    rnd = random.Random(3)
    rows = []
    for n, b in ((100, 101), (100, 100), (100, 20), (100, 11), (100, 5), (100, 3), (1000, 11), (1000, 32), (1000, 101)):
        eng = Engine(10, b)
        eng.load("T", [(rnd.randrange(10 ** 6),) for _ in range(n * 10)])
        v.ext_sort(eng, "T", "S", 0)
        assert eng.tuples("S") == sorted(eng.tuples("T"))
        rows.append((n, b, v.passes(n, b), v.sort_cost(n, b), eng.transfers, "yes" if eng.transfers == v.sort_cost(n, b) else "NO"))
    table(["N pages", "B frames", "passes", "formula 2N*passes", "counted", "equal"], rows)


# ------------------------------------------------------------------------------------------------ joins on the tiny tables
def tiny(memory):
    eng = Engine(2, memory)
    eng.load("student", [(a, b) for a, b, _ in STUDENT])
    eng.load("reg", REG)
    return eng


def show_trace(eng, gen, extra=None):
    """Run a join, grouping the trace by what was read, and list output rows."""
    eng.trace = []
    out = list(gen)
    return out


def cmd_nlj():
    eng = tiny(3)
    print("student R (3 pages): " + "  ".join(pages_of(eng, "student")))
    print("reg S (4 pages):     " + "  ".join(pages_of(eng, "reg")))
    eng.trace = []
    out = list(v.nested_loop_join(eng, "student", "reg", 0, 0))
    print()
    table(["#", "transfer"], list(enumerate(eng.trace, 1))[:14])
    print("... (%d transfers in all)" % len(eng.trace))
    print("\noutput rows: %d; reads = %d; formula N_R + t_R * N_S = 3 + 6 * 4 = %d" % (len(out), eng.reads, v.cost_nested_loop(3, 6, 4)))


def cmd_bnl():
    for b in (3, 4):
        eng = tiny(b)
        eng.trace = []
        out = list(v.block_nested_loop_join(eng, "student", "reg", 0, 0))
        print("B = %d (block of %d pages of R in memory):  trace: %s" % (b, b - 1, ", ".join(x.split()[1] for x in eng.trace)))
        print("  reads = %d; formula N_R + ceil(N_R / (B-1)) * N_S = 3 + %d * 4 = %d; output rows %d" % (
            eng.reads, v.ceil_div(3, b - 1), v.cost_block_nested_loop(3, 4, b), len(out)))


def cmd_inlj():
    eng = tiny(4)
    idx = v.Index(eng, "reg", 0)
    print("index on reg.student_id: %d levels; leaf pages: %s" % (idx.height, "  ".join("leaf%d=%s" % (i, p) for i, p in enumerate(eng.files[idx.levels[-1]]))))
    print("root page: %s" % eng.files[idx.levels[0]][0])
    eng.trace = []
    eng.reads = 0
    rows = []
    out = []
    for i in range(3):
        pr = eng.read("student", i)
        for t in pr:
            n0 = eng.reads
            got = list(idx.lookup(t[0]))
            rows.append((t[0], t[1], eng.reads - n0, idx.lookup_cost(t[0]), len(got)))
            out += got
        eng.release(pr)
    table(["student id", "name", "pages read by the lookup", "from the formula", "matches"], rows)
    print("\ntotal reads = %d = N_R + sum of lookups = 3 + %d" % (eng.reads, sum(r[2] for r in rows)))


def cmd_smj():
    eng = tiny(3)
    # a version of the tables with duplicates on both sides, sorted by key
    eng.load("A", [(1, "a1"), (2, "a2"), (2, "a3"), (2, "a4"), (3, "a5"), (5, "a6")])
    eng.load("B", [(2, "b1"), (2, "b2"), (3, "b3"), (3, "b4"), (4, "b5"), (5, "b6")])
    print("A (3 pages): " + "  ".join(pages_of(eng, "A")))
    print("B (3 pages): " + "  ".join(pages_of(eng, "B")))
    eng.trace = []
    out = list(v.merge_join(eng, "A", "B", 0, 0))
    print()
    table(["#", "transfer"], list(enumerate(eng.trace, 1)))
    print("\noutput (%d rows): %s" % (len(out), "  ".join("%s%s" % (t[1], t[3]) for t in out)))
    print("reads = %d; N_A + N_B = 6; extra reads = %d (the group of key 2 in A has 3 tuples, each rewinds B)" % (eng.reads, eng.reads - 6))


def cmd_hash():
    eng = tiny(5)
    print("build side student (3 pages) fits in B - 1 = 4 frames. Hash function: key mod 3 (the demo's own, for a readable table).")
    buckets = {}
    for t in eng.tuples("student"):
        buckets.setdefault(t[0] % 3, []).append(t[1])
    table(["bucket", "build tuples (student)"], [(b, buckets[b]) for b in sorted(buckets)])
    eng.trace = []
    out = list(v.in_memory_hash_join(eng, "student", "reg", 0, 0))
    print("\ntransfers: " + ", ".join(x.split()[1] for x in eng.trace))
    rows = []
    for t in eng.tuples("reg"):
        b = t[0] % 3
        rows.append((t[0], t[1], b, buckets[b], [n for n in buckets[b] if any(s[1] == n and s[0] == t[0] for s in STUDENT)]))
    table(["reg row", "course", "bucket", "bucket holds", "matches"], rows)
    print("\nreads = %d = N_R + N_S = 3 + 4; output rows %d" % (eng.reads, len(out)))


def grace_demo(b, nr_tuples=18, ns_tuples=24):
    rnd = random.Random(11)
    eng = Engine(2, b)
    eng.load("R", [(rnd.randrange(30), "r%d" % i) for i in range(nr_tuples)])
    eng.load("S", [(rnd.randrange(30), "s%d" % i) for i in range(ns_tuples)])
    return eng


def cmd_grace():
    eng = grace_demo(4)
    print("R: 18 tuples = 9 pages, S: 24 tuples = 12 pages, B = 4, so R does not fit (9 > B - 1 = 3). 3 partitions.")
    tr = []
    eng.trace = []
    out = list(v.grace_hash_join(eng, "R", "S", 0, 0, trace=tr))
    t0 = [x for x in tr if x[0] == 0][0]
    table(["partition", "R pages", "S pages"], [(i, t0[1][i], t0[2][i]) for i in range(3)])
    levels = {}
    for lv, rp, sp in tr:
        levels[lv] = levels.get(lv, 0) + 1
    print("\npartitioning calls per level: %s (a level-1 call means a partition of R was still larger than 3 pages)" % levels)
    exp = sum(1 for a in eng.tuples("R") for b in eng.tuples("S") if a[0] == b[0])
    print("output rows %d (nested loops give %d); transfers: %d reads + %d writes = %d" % (len(out), exp, eng.reads, eng.writes, eng.transfers))
    # one level only with more memory
    eng = grace_demo(6)
    tr = []
    out = list(v.grace_hash_join(eng, "R", "S", 0, 0, trace=tr))
    r_t, s_t = eng.tuples("R"), eng.tuples("S")
    print("\nB = 6: the same R and S, 5 partitions (hash of the key, mod 5), one level is enough. What each partition holds:")
    rows = []
    for i in range(5):
        rk = sorted(t[0] for t in r_t if Engine.h(t[0], 0) % 5 == i)
        sk = sorted(t[0] for t in s_t if Engine.h(t[0], 0) % 5 == i)
        rows.append((i, rk, v.ceil_div(len(rk), 2), sk, v.ceil_div(len(sk), 2)))
    table(["partition", "keys of R", "R pages", "keys of S", "S pages"], rows)
    wr = sum(a + b for _, _, a, _, b in rows)
    rb = sum(a + b for _, _, a, _, b in rows if a and b)
    print("\nreads of the inputs: 9 + 12 = 21; partition writes: %d; reads of the pairs that have both sides: %d" % (wr, rb))
    print("total 21 + %d + %d = %d; counted: %d reads + %d writes = %d" % (wr, rb, 21 + wr + rb, eng.reads, eng.writes, eng.transfers))


def cmd_hybrid():
    rows = []
    for b in (6, 8, 12, 16, 20, 30):
        res = []
        for fn in (v.grace_hash_join, v.hybrid_hash_join):
            rnd = random.Random(4)
            eng = Engine(10, b)
            eng.load("R", [(i, "r") for i in rnd.sample(range(400), 400)])
            eng.load("S", [(rnd.randrange(400), "s") for _ in range(1200)])
            n = sum(1 for _ in fn(eng, "R", "S", 0, 0))
            assert n == 1200 and eng.frames == 0
            res.append(eng.transfers)
        rows.append((b, 40, 120, 3 * 160, res[0], res[1]))
    table(["B", "N_R", "N_S", "ideal grace 3(N_R+N_S)", "grace counted", "hybrid counted"], rows)


def cmd_costs():
    P = 10

    def data(b):
        rnd = random.Random(4)
        eng = Engine(P, b)
        eng.load("R", [(i, "r") for i in rnd.sample(range(400), 400)])
        eng.load("S", [(rnd.randrange(400), "s") for _ in range(1200)])
        return eng
    rows, names = [], ["tuple NLJ", "block NLJ", "index NLJ", "sort-merge", "hash (grace)", "hybrid hash"]
    wins = []
    for b in (3, 5, 11, 21, 41, 61):
        e0 = data(b)
        idx = v.Index(e0, "S", 0)
        keys = [t[0] for t in e0.tuples("R")]
        formulas = [v.cost_nested_loop(40, 400, 120), v.cost_block_nested_loop(40, 120, b),
                    40 + sum(idx.lookup_cost(k) for k in keys), v.cost_sort_merge(40, 120, b)]
        counted = []
        for fn in ("nested", "bnl", "index", "smj", "ghj", "hyb"):
            e = data(b)
            if fn == "nested" and b != 3:
                counted.append(None)
                continue
            if fn == "nested":
                g = v.nested_loop_join(e, "R", "S", 0, 0)
            elif fn == "bnl":
                g = v.block_nested_loop_join(e, "R", "S", 0, 0)
            elif fn == "index":
                g = v.index_nested_loop_join(e, "R", "S", 0, 0, v.Index(e, "S", 0))
            elif fn == "smj":
                g = v.sort_merge_join(e, "R", "S", 0, 0)
            elif fn == "ghj":
                g = v.grace_hash_join(e, "R", "S", 0, 0)
            else:
                g = v.hybrid_hash_join(e, "R", "S", 0, 0)
            n = sum(1 for _ in g)
            assert n == 1200 and e.frames == 0, (fn, b, n)
            counted.append(e.transfers if fn != "index" else e.reads)
        rows.append((b, counted[0] if counted[0] else "-", counted[1], counted[2], counted[3], counted[4], counted[5]))
        cand = {k: c for k, c in zip(names, counted) if c}
        best = min(cand.values())
        wins.append((b, " and ".join(k for k, c in cand.items() if c == best), best))
    print("R = 40 pages (400 tuples, unique keys), S = 120 pages (1200 tuples), 10 tuples per page. Counted page transfers:")
    table(["B", "tuple NLJ", "block NLJ", "index NLJ", "sort-merge", "grace hash", "hybrid hash"], rows)
    print("\nwinner per B:")
    table(["B", "cheapest", "transfers"], wins)
    print("\nthe formulas for the same B (those that are exact):")
    frows = []
    for b in (3, 5, 11, 21, 41, 61):
        frows.append((b, v.cost_nested_loop(40, 400, 120) if b == 3 else "-", v.cost_block_nested_loop(40, 120, b), v.cost_sort_merge(40, 120, b),
                      v.cost_hash_in_memory(40, 120) if 40 <= b - 1 else "needs partitioning"))
    table(["B", "tuple NLJ", "block NLJ", "sort-merge (+ re-reads)", "hash in memory"], frows)


def cmd_variants():
    eng = tiny(5)
    eng.load("course_taker", [(1,), (2,), (4,), (7,)])
    print("left = student ids [1, 2, 4, 7] (4 and 7 have no registration; 7 is not even a student); right = reg")
    left = [(1, "Ines"), (2, "Jonas"), (4, "Lukas"), (7, "Zoe")]
    eng.load("L", left)
    rows = []
    for kind in ("inner", "left", "semi", "anti"):
        eng.reads = 0
        res = list(v.hash_join_variant(eng, "L", "reg", 0, 0, kind, rwidth=2))
        rows.append((kind, len(res), "  ".join(str(t) for t in res)))
    table(["join", "rows", "result"], rows)
    print("\nNOT IN versus NOT EXISTS when the right side has a NULL key")
    eng.load("R2", [(1,), (None,)])
    eng.load("L2", [(1,), (2,), (3,)])
    ne = list(v.hash_join_variant(eng, "L2", "R2", 0, 0, "anti"))
    ni = list(v.hash_join_variant(eng, "L2", "R2", 0, 0, "anti", null_aware=True))
    table(["query", "rows"], [("NOT EXISTS (anti join): left ids [1,2,3], right [1, NULL]", ne), ("NOT IN (null-aware anti): same data", ni)])


def cmd_agg():
    eng = Engine(2, 3)
    data = [(g, v_) for g, v_ in [(3, 10), (1, 5), (2, 7), (3, 1), (1, 2), (2, 2), (3, 4), (1, 1), (4, 9), (4, 1)]]
    eng.load("t", data)
    print("t(group, value), 5 pages of 2:  " + "  ".join("page%d%s" % (i, p) for i, p in enumerate(eng.files["t"])))
    eng.reads = eng.writes = 0
    s = list(v.sort_aggregate(eng, "t", 0, 1))
    print("by sorting: %s; transfers %d = sort(5, B=3) %d + read 5 = %d" % (s, eng.transfers, v.sort_cost(5, 3), v.sort_cost(5, 3) + 5))
    eng2 = Engine(2, 4)
    eng2.load("t", data)
    h = list(v.hash_aggregate(eng2, "t", 0, 1))
    print("by hashing, 4 groups fit in (B-1)*P = 6 entries: %s; transfers %d = N = 5" % (h, eng2.transfers))
    rnd = random.Random(2)
    big = [(rnd.randrange(60), rnd.randrange(10)) for _ in range(200)]
    rows = []
    for b in (3, 5, 11, 21):
        e1, e2 = Engine(10, b), Engine(10, b)
        e1.load("t", big)
        e2.load("t", big)
        a = sorted(v.sort_aggregate(e1, "t", 0, 1))
        c = sorted(v.hash_aggregate(e2, "t", 0, 1))
        assert a == c
        rows.append((b, 20, 60, e1.transfers, e2.transfers))
    print("\n200 tuples (20 pages), 60 groups; table holds (B-1)*10 groups:")
    table(["B", "pages N", "groups", "sort-based transfers", "hash-based transfers"], rows)


# ------------------------------------------------------------------------------------------------ PostgreSQL part
DB = "l09"


def pg():
    import pgcourse
    pgcourse.ensure_started()
    return pgcourse


def h(i, k):
    return "abs(('x' || substr(md5(%s::text || ':%d'), 1, 8))::bit(32)::int)" % (i, k)


def cmd_pgload():
    p = pg()
    p.recreate_db(DB)
    p.query("""create table customer (id int primary key, region int not null, name text not null)""", db=DB)
    p.query("""create table orders (id int primary key, customer_id int not null, amount int not null, note text not null)""", db=DB)
    p.query("insert into customer select i, i % 20, 'customer ' || i from generate_series(1, 2000) i", db=DB)
    p.query("""insert into orders select i, 1 + %s %% 2000, %s %% 1000, repeat('o', 50)
               from generate_series(1, 30000) i""" % (h("i", 1), h("i", 2)), db=DB)
    p.query("create index orders_customer on orders (customer_id)", db=DB)
    p.query("analyze", db=DB)
    print(p.query("select relname, relpages, reltuples::int from pg_class where relname in ('customer','orders','orders_pkey','orders_customer','customer_pkey') order by 1", db=DB))


def explain_text(sql, settings=None, analyze=True):
    """EXPLAIN as text.  The statement runs once first, so that every page is in the buffer pool and the plan shows
    `shared hit` only; the Planning lines (catalog pages, different on every run) are left out."""
    p = pg()
    if analyze:
        p.query(sql, db=DB, settings=settings)
    opts = "analyze, buffers, timing off, summary off" if analyze else "costs"
    lines = [r[0] for r in p.query("explain (%s) %s" % (opts, sql), db=DB, settings=settings)]
    if "Planning:" in lines:
        lines = lines[:lines.index("Planning:")]
    return lines


JOIN = "select c.name, o.amount from customer c join orders o on o.customer_id = c.id where c.region = 3"


def cmd_pgjoins():
    for label, st in (("as the planner chooses", {}),
                      ("no hash join", {"enable_hashjoin": "off"}),
                      ("no hash join, no merge join", {"enable_hashjoin": "off", "enable_mergejoin": "off"}),
                      ("only merge join", {"enable_hashjoin": "off", "enable_nestloop": "off"})):
        print("-- %s: %s" % (label, st or "default settings"))
        for line in explain_text(JOIN, st):
            print(line)
        print()


def cmd_pgread():
    for line in explain_text(JOIN, {"enable_mergejoin": "off", "enable_nestloop": "off"}):
        print(line)


def cmd_pgbatches():
    st = {"work_mem": "64kB", "hash_mem_multiplier": "1"}
    q1 = "select o.id, c.name from orders o join customer c on c.id = o.customer_id"
    print("-- hash join, work_mem 4MB (default)")
    for line in explain_text(q1, {"enable_mergejoin": "off", "enable_nestloop": "off"}):
        print(line)
    print("\n-- hash join, work_mem 64kB, hash_mem_multiplier 1")
    for line in explain_text(q1, dict(st, enable_mergejoin="off", enable_nestloop="off")):
        print(line)
    print("\n-- sort, work_mem 4MB")
    q2 = "select * from orders order by amount, id"
    for line in explain_text(q2):
        print(line)
    print("\n-- sort, work_mem 64kB")
    for line in explain_text(q2, st):
        print(line)


def cmd_pgagg():
    q = "select customer_id, count(*), sum(amount) from orders group by customer_id"
    noidx = {"enable_indexscan": "off", "enable_bitmapscan": "off"}
    for label, st in (("default", {}),
                      ("sort-based: hash aggregate and index scans off", dict(noidx, enable_hashagg="off")),
                      ("hash aggregate with work_mem 64kB, hash_mem_multiplier 1, sorting off", dict(noidx, work_mem="64kB", hash_mem_multiplier="1", enable_sort="off"))):
        print("-- " + label)
        for line in explain_text(q, st):
            print(line)
        print()


def main():
    cmds = {k[4:]: f for k, f in globals().items() if k.startswith("cmd_")}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        return 2
    cmds[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
