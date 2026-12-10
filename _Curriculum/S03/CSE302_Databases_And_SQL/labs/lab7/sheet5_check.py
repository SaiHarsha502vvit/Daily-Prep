#!/usr/bin/env python3
"""Reproduces every computed answer of Exercise Sheet 5 (B3-DB, lectures L11 and L12).  Usage: python sheet5_check.py"""
import itertools
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg  # noqa: E402

DB = "sheet5"


def parse(text):
    return [(int(s[1]), s[0], s[3]) for s in text.split()]


def edges(s):
    return {(a[0], b[0]) for i, a in enumerate(s) for b in s[i + 1:] if a[0] != b[0] and a[2] == b[2] and "w" in (a[1], b[1])}


def orders(s):
    ts = sorted({t for t, _, _ in s})
    return [p for p in itertools.permutations(ts) if all(p.index(a) < p.index(b) for a, b in edges(s))]


def merges(a, b):
    for pos in itertools.combinations(range(len(a) + len(b)), len(a)):
        i, j = iter(a), iter(b)
        yield [next(i) if k in pos else next(j) for k in range(len(a) + len(b))]


def ex1():
    for name, t in (("a", "r1(A) r2(B) w1(A) r3(A) w2(B) r3(B) w3(C) r1(C)"), ("b", "r1(A) r2(B) w1(A) r3(A) w2(B) r3(B) r1(C) w3(C)")):
        s = parse(t)
        print("Ex1(%s) %s: edges %s, serial orders %s" % (name, t, sorted("%d->%d" % e for e in edges(s)), orders(s)))


def ex2():
    t1, t2 = parse("r1(A) w1(A)"), parse("r2(A) w2(A) w2(B)")
    al = list(merges(t1, t2))
    good = [s for s in al if orders(s)]
    print("Ex2 %d interleavings, %d conflict-serialisable: %s" % (len(al), len(good), [" ".join("%s%d(%s)" % (o, t, x) for t, o, x in s) for s in good]))


def ex4():
    low, high, running = 100, 106, {101, 104}
    status = {95: "committed", 97: "aborted", 101: "committed", 103: "committed", 104: "aborted", 105: "committed", 107: "committed"}

    def photo(x):
        return x < high and x not in running and status[x] == "committed"
    for n, (c, e) in enumerate([(95, None), (95, 101), (97, None), (95, 103), (103, 104), (101, None), (95, 97), (107, None)], 1):
        print("Ex4 version %d (%s, %s): created in the photo %s, ended in the photo %s -> visible %s"
              % (n, c, e, photo(c), e is not None and photo(e), photo(c) and not (e is not None and photo(e))))


def ex5():
    for level in ("read committed", "repeatable read"):
        pg.recreate_db(DB)
        pg.query("create table item (id int primary key, stock int); insert into item values (1, 5), (2, 0)", db=DB)
        a, b = pg.Session(DB), pg.Session(DB)
        out = []
        a.run("begin transaction isolation level " + level)
        out.append("S1=" + a.run("select sum(stock) from item")[0][0])
        b.run("update item set stock = stock + 10 where id = 2")
        out.append("S2=" + a.run("select sum(stock) from item")[0][0])
        try:
            a.run("update item set stock = stock + 1 where id = 2")
            out.append("S3=" + a.run("select stock from item where id = 2")[0][0])
            a.run("commit")
        except pg.PgError as e:
            out.append("S3=error %s" % e.sqlstate)
            a.run("rollback")
        out.append("final stock of item 2: " + pg.value("select stock from item where id = 2", db=DB))
        print("Ex5 %s: %s" % (level, ", ".join(out)))
        a.close(); b.close()


def ex6():
    pg.recreate_db(DB)
    pg.query("create table r (id int primary key, v int); insert into r values (1,0),(2,0),(3,0)", db=DB)
    s = [pg.Session(DB) for _ in range(3)]
    for k, x in enumerate(s):
        x.run("begin"); x.run("update r set v = v + 1 where id = %d" % (k + 1))
    ps = [s[0].start("update r set v = v + 1 where id = 2")]
    ps[0].blocked()
    ps.append(s[1].start("update r set v = v + 1 where id = 3"))
    ps[1].blocked()
    ps.append(s[2].start("update r set v = v + 1 where id = 1"))
    codes = [None, None, None]
    # the victim is one of the three; resolve in the order in which locks become free
    todo = [0, 1, 2]
    while todo:
        for k in list(todo):
            try:
                ps[k].result(2)
                codes[k] = "ok"
                s[k].run("commit")
                todo.remove(k)
            except TimeoutError:
                continue
            except pg.PgError as e:
                codes[k] = e.sqlstate
                s[k].run("rollback")
                todo.remove(k)
    print("Ex6 three sessions in a circle: %d ok, %d ended with 40P01; sum of v = %s" % (codes.count("ok"), codes.count("40P01"), pg.value("select sum(v) from r", db=DB)))
    for x in s:
        x.close()


def ex8():
    base = ("create table booking (room int, during int4range%s); insert into booking values (1, '[8,10)')")
    for title, extra, level in (("repeatable read", "", "repeatable read"), ("serializable", "", "serializable"),
                                ("exclusion constraint, read committed", ", exclude using gist (during with &&) where (room = 1)", "read committed")):
        pg.recreate_db(DB)
        pg.query(base % extra, db=DB)
        a, b = pg.Session(DB), pg.Session(DB)
        res = []
        for x in (a, b):
            x.run("begin transaction isolation level " + level)
        free = [x.run("select count(*) from booking where room = 1 and during && '%s'" % r)[0][0] for x, r in ((a, "[10,12)"), (b, "[11,13)"))]
        a.run("insert into booking values (1, '[10,12)')")
        p = b.start("insert into booking values (1, '[11,13)')")
        waits = p.blocked()
        for x, pend in ((a, None), (b, p)):
            try:
                if pend:
                    pend.result()
                x.run("commit")
                res.append("ok")
            except pg.PgError as e:
                res.append(e.sqlstate)
                x.run("rollback")
        n = pg.value("select count(*) from booking x join booking y on x.room = y.room and x.during && y.during and x.ctid < y.ctid", db=DB)
        print("Ex8 %s: both see %s overlapping bookings; B's insert waits: %s; results %s; overlapping pairs stored: %s" % (title, free, waits, res, n))
        a.close(); b.close()


def ex10():
    rows, per_page, rate, hours = 2_000_000, 80, 400, 3
    dead = rate * 3600 * hours
    print("Ex10 live pages %d (%.0f MB); dead versions in %d h: %d, %d pages (%.0f MB); a full scan reads %.1f times as many pages"
          % (rows // per_page, rows / per_page * 8 / 1024, hours, dead, dead // per_page, dead / per_page * 8 / 1024, (rows + dead) / rows))


if __name__ == "__main__":
    pg.ensure_started()
    for f in (ex1, ex2, ex4, ex5, ex6, ex8, ex10):
        f()
    pg.query("drop database %s with (force)" % DB, db="postgres")
    print("all sheet 5 answers reproduced")
