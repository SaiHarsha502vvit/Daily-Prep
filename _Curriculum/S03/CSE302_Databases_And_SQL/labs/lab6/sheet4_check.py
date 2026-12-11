#!/usr/bin/env python3
"""Reproduces every computed answer of Exercise Sheet 4 (B3-DB, lectures L09 and L10).  Usage: python sheet4_check.py [exercise number]

Needs the course server for exercises 9 and 10 only.
"""
import itertools
import math
import os
import random
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, ".."))
from engine import Engine  # noqa: E402
import volcano as v  # noqa: E402
from optimiser import Model, dp_left_deep, dp_table, exhaustive_left_deep, plan_cost  # noqa: E402


def fr(x):
    return str(int(x)) if x == int(x) else str(float(x))


def ex1():
    n, b = 600, 21
    print("Ex1 (a) N = %d, B = %d: runs after pass 0 = %d, passes = %d, transfers = %d" % (n, b, -(-n // b), v.passes(n, b), v.sort_cost(n, b)))
    print("Ex1 (b) smallest B with 2 passes:", next(B for B in range(3, 200) if v.passes(n, B) == 2), " (B = 24 gives %d passes)" % v.passes(n, 24))
    print("Ex1 (c) last pass streamed to the parent: %d" % (v.sort_cost(n, b) - n))
    rnd = random.Random(1)
    eng = Engine(10, b)
    eng.load("T", [(rnd.randrange(10 ** 6),) for _ in range(6000)])
    v.ext_sort(eng, "T", "S", 0)
    print("Ex1 counted on the engine: %d transfers" % eng.transfers)


def data_ex2(b):
    rnd = random.Random(7)
    eng = Engine(10, b)
    eng.load("R", [(i, "r") for i in rnd.sample(range(500), 500)])
    eng.load("S", [(rnd.randrange(500), "s") for _ in range(2000)])
    return eng


def ex2():
    nr, ns, b = 50, 200, 12
    print("Ex2 R = %d pages, S = %d pages, B = %d, 10 tuples per page" % (nr, ns, b))
    print("  tuple nested loop, R outer:  %d" % v.cost_nested_loop(nr, 500, ns))
    print("  block nested loop, R outer:  %d   (S outer: %d)" % (v.cost_block_nested_loop(nr, ns, b), v.cost_block_nested_loop(ns, nr, b)))
    print("  sort-merge: sort(R) %d + sort(S) %d + %d + %d = %d   (passes %d and %d)" % (v.sort_cost(nr, b), v.sort_cost(ns, b), nr, ns, v.cost_sort_merge(nr, ns, b), v.passes(nr, b), v.passes(ns, b)))
    print("  grace hash, ideal 3 (N_R + N_S) = %d" % v.cost_grace_ideal(nr, ns))
    for name, fn in (("block nested loop", v.block_nested_loop_join), ("sort-merge", v.sort_merge_join), ("grace hash", v.grace_hash_join), ("hybrid hash", v.hybrid_hash_join)):
        e = data_ex2(b)
        n = sum(1 for _ in fn(e, "R", "S", 0, 0))
        print("  counted %-18s %d transfers (%d output rows)" % (name, e.transfers, n))


def ex3():
    nr, ns, b = 30, 300, 40
    print("Ex3 R = %d, S = %d, B = %d: build on R fits (%d <= %d): %d;  build on S: ideal %d" % (nr, ns, b, nr, b - 1, nr + ns, 3 * (nr + ns)))
    rnd = random.Random(8)
    for build, label in (("R", "build on R"), ("S", "build on S")):
        e = Engine(10, b)
        e.load("R", [(i, "r") for i in range(300)])
        e.load("S", [(rnd.randrange(300), "s") for _ in range(3000)])
        other = "S" if build == "R" else "R"
        n = sum(1 for _ in v.grace_hash_join(e, build, other, 0, 0))
        print("  counted, %s: %d transfers, %d rows" % (label, e.transfers, n))


def ex4():
    eng = Engine(2, 3)
    keys = [9, 4, 13, 1, 7, 12, 3, 10, 6, 14, 2, 8, 5, 11]
    eng.load("T", [(k,) for k in keys])
    log = []
    v.ext_sort(eng, "T", "S", 0, log)
    print("Ex4 input pages:", [[t[0] for t in p] for p in eng.files["T"]])
    for i, runs in enumerate(log):
        print("  after pass %d: %s" % (i, ["".join(" %d" % t[0] for t in r).strip() for r in runs]))
    print("  passes %d, transfers %d (reads %d, writes %d); formula %d" % (v.passes(7, 3), eng.transfers, eng.reads, eng.writes, v.sort_cost(7, 3)))


def ex5():
    eng = Engine(2, 3)
    eng.load("A", [(1, "a1"), (2, "a2"), (2, "a3"), (4, "a4"), (4, "a5"), (4, "a6"), (6, "a7")])
    eng.load("B", [(2, "b1"), (2, "b2"), (4, "b3"), (5, "b4"), (6, "b5"), (6, "b6")])
    print("Ex5 A pages:", eng.files["A"], "\n    B pages:", eng.files["B"])
    eng.trace = []
    out = list(v.merge_join(eng, "A", "B", 0, 0))
    print("  trace:", ", ".join(x.replace("read  ", "") for x in eng.trace))
    print("  %d output pairs, %d page reads (N_A + N_B = %d)" % (len(out), eng.reads, 4 + 3))
    print("  pairs:", " ".join(t[1] + t[3] for t in out))


class ModEngine(Engine):
    h = staticmethod(lambda key, level=0: key)          # hash(k) = k, so partition = k mod 3 (B - 1 = 3 partitions)


def ex6():
    eng = ModEngine(2, 4)
    r = [3, 5, 6, 8, 9, 11, 12, 14]
    s = [3, 3, 5, 6, 9, 9, 11, 12, 12, 14, 15, 17]
    eng.load("R", [(k, "r") for k in r])
    eng.load("S", [(k, "s") for k in s])
    tr = []
    eng.trace = []
    out = list(v.grace_hash_join(eng, "R", "S", 0, 0, trace=tr))
    print("Ex6 R pages %d, S pages %d, B = 4" % (eng.num_pages("R"), eng.num_pages("S")))
    print("  partition pages of R: %s, of S: %s" % tr[0][1:])
    print("  %d reads + %d writes = %d transfers; %d output rows" % (eng.reads, eng.writes, eng.transfers, len(out)))
    print("  by hand: read 4 + 6 = 10; write 2+0+2 + 4+0+2 = 10; read back (2+4) + (2+2) = 10; total 30")


def ex7():
    n = 50000
    print("Ex7 table of %d rows" % n)
    mcv = {"A": 0.30, "B": 0.20, "C": 0.10}
    s = sum(mcv.values())
    nd, null = 40, 0.05
    print("  status = 'B': %.2f x %d = %d" % (mcv["B"], n, mcv["B"] * n))
    other = (1 - null - s) / (nd - len(mcv))
    print("  status = 'Z': (1 - %.2f - %.2f) / (%d - %d) = %.6f x %d = %.1f -> %d" % (null, s, nd, len(mcv), other, n, other * n, round(other * n)))
    bounds = [0, 100, 250, 400, 700, 1000]
    price_nd = 800
    v_ = 325
    i = max(j for j in range(5) if bounds[j] <= v_)
    frac = (v_ - bounds[i]) / (bounds[i + 1] - bounds[i])
    pos = (i + frac) / 5
    sel = pos - 1 / price_nd
    print("  price < 325: bin %d, %.3f of it; (%d + %.3f)/5 = %.4f; minus 1/%d = %.5f; x %d = %.1f -> %d" % (i + 1, frac, i, frac, pos, price_nd, sel, n, sel * n, round(sel * n)))
    a = mcv["A"] * n
    print("  status = 'A' and price < 325: %.2f x %.5f x %d = %.1f -> %d" % (mcv["A"], sel, n, mcv["A"] * sel * n, round(mcv["A"] * sel * n)))


def ex7b():
    import pgcourse as pg
    pg.ensure_started()
    for sql in ("select * from item where status = 'done' or status = 'open'",):
        line = pg.query("explain " + sql, db="l10")[0][0]
        print("Ex7 check on real data: %s -> %s; true %s" % (sql, line.split("rows=")[1].split()[0], pg.query("select count(*) from (%s) s" % sql, db="l10")[0][0]))
    print("   (an OR of two equalities on one column: (0.9016333 + 0.059866667) x 30000 = %.0f by hand; the planner prints a little less, it combines OR as p + q - p*q)" % ((0.9016333 + 0.059866667) * 30000))


def ex8():
    m = Model([200, 50, 1000, 20], [(0, 1, 100, 50), (1, 2, 50, 200), (2, 3, 200, 20)])
    names = "ABCD"
    print("Ex8 A=200, B=50, C=1000, D=20; A-B 100/50, B-C 50/200, C-D 200/20")
    for k in (2, 3, 4):
        for s in map(frozenset, itertools.combinations(range(4), k)):
            print("  size(%s) = %s" % ("".join(names[i] for i in sorted(s)), fr(m.size(s))))
    for s, size, options, order, cost in dp_table(m):
        if len(s) >= 2:
            print("  S=%s: %s -> best %s cost %s" % ("".join(names[i] for i in s), "; ".join("%s: best(%s)=%s + %s" % (names[o[1]], "".join(names[i] for i in o[0]), fr(o[2] - m.size(frozenset(s))), fr(m.size(frozenset(s)))) for o in options), "".join(names[i] for i in order), fr(cost)))
    c, o = dp_left_deep(m)
    print("  best: %s cost %s; brute force %s" % ("".join(names[i] for i in o), fr(c), fr(exhaustive_left_deep(m)[0])))
    from optimiser import greedy_left_deep
    gc, go = greedy_left_deep(m)
    print("  greedy: %s cost %s" % ("".join(names[i] for i in go), fr(gc)))
    print("  all 24 orders:", sorted((fr(plan_cost(m, p)), "".join(names[i] for i in p)) for p in itertools.permutations(range(4)))[:6])


def ex9():
    import pgcourse as pg
    db = "l10"
    pg.ensure_started()
    sql = ("select count(*) from item i join line l on l.item_id = i.id join dim d on d.id = l.dim_id "
           "where i.city = 7 and i.country = 1")
    pg.query("drop statistics if exists item_cc", db=db)
    pg.query("analyze item", db=db)
    lines = [r[0] for r in pg.query("explain (analyze, timing off, summary off) " + sql, db=db)]
    print("Ex9 plan:\n" + "\n".join(lines))
    pg.query("create statistics item_cc (dependencies, mcv) on city, country from item", db=db)
    pg.query("analyze item", db=db)
    lines = [r[0] for r in pg.query("explain (analyze, timing off, summary off) " + sql, db=db)]
    print("Ex9 plan after create statistics:\n" + "\n".join(lines))
    pg.query("drop statistics item_cc", db=db)
    pg.query("analyze item", db=db)


def ex10():
    import pgcourse as pg
    db = "sheet4"
    pg.ensure_started()
    pg.recreate_db(db)
    pg.query("create table a (x int); create table b (y int)", db=db)
    pg.query("insert into a values (1), (2), (null)", db=db)
    pg.query("insert into b values (1)", db=db)
    q1 = "select x from a where x not in (select y from b) order by x"
    q2 = "select x from a where not exists (select 1 from b where b.y = a.x) order by x"
    print("Ex10 b = {1}:      NOT IN ->", pg.query(q1, db=db), " NOT EXISTS ->", pg.query(q2, db=db))
    pg.query("insert into b values (null)", db=db)
    print("Ex10 b = {1,NULL}: NOT IN ->", pg.query(q1, db=db), " NOT EXISTS ->", pg.query(q2, db=db))
    pg.query("delete from a where x is null", db=db)
    print("Ex10 a without NULL, b = {1,NULL}: NOT IN ->", pg.query(q1, db=db), " NOT EXISTS ->", pg.query(q2, db=db))
    q3 = "select x from a where x not in (select y from b where y is not null) order by x"
    print("Ex10 NOT IN with 'y is not null' ->", pg.query(q3, db=db))
    gen = "select x from a where not exists (select 1 from b where b.y = a.x or a.x is null or b.y is null) order by x"
    for label, a_rows, b_rows in (("b = {1}, a has NULL", "(1), (2), (null)", "(1)"), ("b = {1, NULL}", "(1), (2), (null)", "(1), (null)"), ("b empty", "(1), (2), (null)", None), ("a has no NULL, b = {1, NULL}", "(1), (2)", "(1), (null)")):
        pg.query("truncate a; truncate b", db=db)
        pg.query("insert into a values " + a_rows, db=db)
        if b_rows:
            pg.query("insert into b values " + b_rows, db=db)
        print("Ex10 %-28s NOT IN %-22s general NOT EXISTS %s" % (label, pg.query(q1, db=db), pg.query(gen, db=db)))


def main():
    allx = [ex1, ex2, ex3, ex4, ex5, ex6, ex7, ex8, ex9, ex10]
    allx[6] = lambda: (ex7(), ex7b())
    if len(sys.argv) > 1:
        allx[int(sys.argv[1]) - 1]()
    else:
        for f in allx:
            f()
    return 0


if __name__ == "__main__":
    sys.exit(main())
