#!/usr/bin/env python3
"""Demo for lecture L01 (relational model and algebra).  Usage:  python demo_l01.py <command>

Commands: file  redundancy  update  insertion  deletion  split  joinback  refuse  seat  ops  every
          db  independence  operators  pushdown  counterexample  bag  division  closure  sql-check
Uses the course server (pgcourse.py) for the SQL parts; the algebra parts need only the data loaded into database `l01`.
"""
import os
import random
import sys
import tempfile
import threading
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import pgcourse as pg            # noqa: E402
import algebra as A              # noqa: E402

DB = "l01"


def setup():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.run_file(os.path.join(HERE, "..", "data", "university.sql"), DB)


def uni():
    return A.load_university(DB)


def show(title, rel):
    print("\n" + title)
    print(rel.show())


# ------------------------------------------------------------------ 1. files and programs
HEAD = ["student", "major", "course", "title", "professor", "dept"]


def table(head, rows, indent="  ", mark=()):
    """Print rows as a small table; rows whose number is in `mark` get an arrow."""
    rows = [["" if x is None else str(x) for x in r] for r in rows]
    w = [max(len(str(x)) for x in col) for col in zip(head, *rows)] if rows else [len(h) for h in head]
    print((indent + "  ".join(h.ljust(k) for h, k in zip(head, w))).rstrip())
    print(indent + "  ".join("-" * k for k in w))
    for n, r in enumerate(rows):
        print((indent + "  ".join(x.ljust(k) for x, k in zip(r, w)) + ("   <--" if n in mark else "")).rstrip())


def registrations():
    """The one big file: one line per registration, everything we know written on that line."""
    setup()
    return [[x or "" for x in r] for r in pg.query("""select s.name, s.major, c.cid, c.title, p.name, p.dept
            from enrolment e join student s using (sid) join course c using (cid)
            left join professor p on p.pid = c.pid order by s.sid, c.cid""", DB)]


def cmd_file():
    data = registrations()
    print("registrations.csv: %d lines, one per registration" % len(data))
    table(HEAD, data)


def cmd_redundancy():
    data = registrations()
    c1 = [r for r in data if r[2] == "C1"]
    print("every line about course C1:")
    table(HEAD, c1)
    print("the fact 'C1 is called Programming' is written %d times" % len(c1))
    print("the fact 'Kern belongs to CS' is written %d times" % sum(r[4] == "Kern" for r in data))
    print("the whole file: %d lines, but only %d different courses" % (len(data), len({tuple(r[2:]) for r in data})))


def cmd_update():
    data = registrations()
    kern = [i for i, r in enumerate(data) if r[4] == "Kern"]
    print("Kern moves from CS to Informatics. Lines to change: %d" % len(kern))
    for i in kern[:3]:                               # the program is interrupted after three lines
        data[i][5] = "Informatics"
    print("the program stops after 3 of them. Kern's lines now:")
    table(HEAD, [data[i] for i in kern], mark=(0, 1, 2))
    print("which department is Kern in? the file answers:", " and ".join(sorted({data[i][5] for i in kern})))


def cmd_insertion():
    data = registrations()
    here = sorted({r[2] for r in data})
    print("courses the university offers:     C1 C2 C3 C4 C5 C6 C7")
    print("courses you can find in the file:  " + " ".join(here))
    print("the line we would have to write for C7:")
    table(HEAD, [["?", "?", "C7", "Compilers", "Lund", "CS"]])


def cmd_deletion():
    data = registrations()
    print("before: lines that mention course C3")
    table(HEAD, [r for r in data if r[2] == "C3"])
    left = [r for r in data if not (r[0] == "Ines" and r[2] == "C3")]
    print("Ines withdraws from C3, so her line is deleted.")
    print("after: lines that mention course C3: %d" % sum(r[2] == "C3" for r in left))
    print("after: lines that mention professor Lund: %d" % sum(r[4] == "Lund" for r in left))


def cmd_split():
    """The same four changes on four tables."""
    setup()
    q = lambda sql: pg.query(sql, DB)
    print("1. redundancy: how often is 'Kern belongs to CS' written?")
    table(["pid", "name", "dept"], q("select pid, name, dept from professor order by pid"))
    print("2. update: Kern moves to Informatics")
    print("   rows changed: %s" % len(q("update professor set dept = 'Informatics' where name = 'Kern' returning pid")))
    print("   departments of Kern now: %s" % [r[0] for r in q("select distinct dept from professor where name = 'Kern'")])
    print("3. insertion: a new course C8 that nobody has registered for")
    q("insert into course values ('C8', 'Networks', 5, 3)")
    table(["cid", "title", "registrations"], q("select c.cid, c.title, count(e.sid) from course c left join enrolment e using (cid) "
                                               "where c.cid in ('C7', 'C8') group by c.cid, c.title order by 1"))
    print("4. deletion: Ines withdraws from C3")
    q("delete from exam where sid = 1 and cid = 'C3'")
    q("delete from enrolment where sid = 1 and cid = 'C3'")
    table(["cid", "title", "taught by", "registrations"],
          q("select c.cid, c.title, p.name, (select count(*) from enrolment e where e.cid = c.cid) from course c join professor p using (pid) where cid = 'C3'"))


def cmd_joinback():
    setup()
    rows = pg.query("""select s.name, s.major, c.cid, c.title, p.name, p.dept from enrolment e
                       join student s on s.sid = e.sid join course c on c.cid = e.cid join professor p on p.pid = c.pid
                       order by s.sid, c.cid limit 4""", DB)
    table(HEAD, rows)


def cmd_refuse():
    """What keys, foreign keys and NOT NULL refuse."""
    setup()
    for what, sql in (("a second student with number 1", "insert into student values (1, 'Ivo', 'CS', 2025)"),
                      ("the same registration twice", "insert into enrolment values (1, 'C1', '2025W')"),
                      ("a course taught by professor 99", "insert into course values ('C8', 'Networks', 5, 99)"),
                      ("deleting a professor who still has courses", "delete from professor where pid = 1"),
                      ("a student without a name", "insert into student values (9, null, 'CS', 2025)"),
                      ("a course without a professor", "insert into course values ('C8', 'Networks', 5, null)")):
        try:
            pg.query(sql, DB)
            print("accepted  %s" % what)
        except pg.PgError as e:
            print("refused   %-44s %s" % (what, ("violates foreign key constraint " + str(e).split("foreign key constraint ")[1]) if "foreign key" in str(e) else e))


def cmd_seat():
    path = os.path.join(tempfile.mkdtemp(prefix="l01_"), "registrations.csv")
    # concurrent writers: two programs register a student for the last seat
    seats = os.path.join(os.path.dirname(path), "seats.txt")
    open(seats, "w").write("1")
    log, gate1, gate2 = [], threading.Event(), threading.Event()

    def register(who, wait_for, signal):
        free = int(open(seats).read())              # read
        log.append("%s read free=%d" % (who, free))
        signal.set()
        wait_for.wait()                             # the other program runs here: this is the unlucky interleaving
        if free > 0:                                # check
            open(seats, "w").write(str(free - 1))   # write
            log.append("%s wrote free=%d and told its user: registered" % (who, free - 1))

    t1 = threading.Thread(target=register, args=("program A", gate2, gate1))
    t2 = threading.Thread(target=register, args=("program B", gate1, gate2))
    t1.start(); t2.start(); t1.join(); t2.join()
    print("one seat is left, two programs run at the same time:")
    for l in sorted(log, key=lambda s: ("wrote" in s, s)):
        print("  " + l)
    print("  seats.txt now contains", open(seats).read(), "- two students hold the one seat")


def cmd_db():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query("create table seat (cid text primary key, free int not null check (free >= 0)); insert into seat values ('C3', 1)", DB)
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    a.run("begin")
    print("A: update seat set free = free - 1 where cid = 'C3' and free > 0 returning free  ->",
          a.run("update seat set free = free - 1 where cid = 'C3' and free > 0 returning free"))
    r = b.start("update seat set free = free - 1 where cid = 'C3' and free > 0 returning free")
    print("B sends the same statement; it waits for A's row lock:", r.blocked())
    a.run("commit")
    print("A commits.  B's statement finishes and returns", r.result(), "= zero rows: B can tell its user 'full'")
    print("seat table:", pg.query("select * from seat", DB))
    a.close(); b.close()


def cmd_independence():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query("create table big (id int, grp int, pad text); "
             "insert into big select i, i % 100, repeat('x', 50) from generate_series(1, 20000) i; analyze big", DB)
    q = "select id, pad from big where grp = 7 and id > 19000"
    before = pg.query(q + " order by id", DB)
    p1 = [n["Node Type"] for n in pg.plan_nodes(pg.explain(q, DB))]
    pg.query("create index big_grp_id on big (grp, id)", DB)
    pg.query("analyze big", DB)
    after = pg.query(q + " order by id", DB)
    p2 = [n["Node Type"] for n in pg.plan_nodes(pg.explain(q, DB))]
    print("query:", q)
    print("plan before the index:", p1)
    print("plan after  the index:", p2)
    print("result rows before/after:", len(before), len(after), " identical:", before == after)


# ------------------------------------------------------------------ 2. the operators
def cmd_operators():
    setup()
    U = uni()
    S, C, P, E, X, Q = (U[k] for k in ("student", "course", "professor", "enrolment", "exam", "prereq"))
    show("selection  sigma[start_year >= 2024](student)",
         A.select(S, lambda d: A.ge(d["start_year"], 2024)))
    show("projection  pi[major](student)   -- a SET: duplicates vanish, NULL stays", A.project(S, ["major"]))
    show("rename + product  student x professor  has |S|*|P| tuples; shown: its size only",
         A.Relation(["n"], [(len(A.product(A.prefix(S, "s"), A.prefix(P, "p")).rows),)]))
    show("natural join  course |><| professor   (shared attribute: pid; C6 has pid NULL and disappears)",
         A.project(A.natural_join(C, A.rename(P, {"name": "prof"})), ["cid", "title", "prof"]))
    show("left outer join  course =|>< professor  (C6 kept, padded with NULL)",
         A.project(A.outer_join(C, A.rename(P, {"name": "prof"}), "left"), ["cid", "title", "prof"]))
    show("full outer join  professor and course on pid: Ilves teaches nothing, C6 has no professor",
         A.project(A.outer_join(A.rename(P, {"name": "prof"}), C, "full"), ["pid", "prof", "cid"]))
    passed = A.select(X, lambda d: A.le(d["grade"], Decimal("4.0")))
    show("semijoin  student |>< pi[sid](passed exams)  -- students with at least one passing exam",
         A.project(A.semijoin(S, A.project(passed, ["sid"])), ["sid", "name"]))
    show("antijoin  student |> pi[sid](enrolment)  -- students without any enrolment",
         A.project(A.antijoin(S, A.project(E, ["sid"])), ["sid", "name"]))
    cs = A.project(A.select(S, lambda d: d["major"] == "CS"), ["sid"])
    ma = A.project(A.select(S, lambda d: d["major"] == "Math"), ["sid"])
    allx = A.project(S, ["sid"])
    show("union / intersection / difference:  CS or Math", A.union(cs, ma))
    show("  (all students) - CS - Math", A.difference(A.difference(allx, cs), ma))
    show("  intersection derived as R - (R - S):  CS and CS", A.difference(cs, A.difference(cs, cs)))
    kern = A.project(A.select(C, lambda d: d["pid"] == 1), ["cid"])
    done = A.project(A.select(passed, lambda d: True), ["sid", "cid"])
    show("division  pi[sid,cid](passed) / pi[cid](courses of Kern)  -- passed every course of Kern", A.divide(done, kern))
    gr = A.group(A.natural_join(E, A.project(C, ["cid", "credits"])), ["sid"],
                 {"n": ("count_star", "cid"), "credits": ("sum", "credits")})
    show("grouping  gamma[sid; n=count(*), credits=sum(credits)](enrolment |><| course)", gr)


def cmd_pushdown():
    setup()
    U = uni()
    S, X = U["student"], U["exam"]
    pred_course = lambda d: A.AND(A.eq(d["cid"], "C4"), A.le(d["grade"], Decimal("4.0")))

    def expr_a(S, X, label):
        A.METER.reset()
        s, x = A.prefix(A.base("student", S), "s"), A.prefix(A.base("exam", X), "x")
        j = A.select(A.product(s, x), lambda d: A.AND(A.eq(d["s.sid"], d["x.sid"]), pred_course(
            {"cid": d["x.cid"], "grade": d["x.grade"]})), "select (join + filter)")
        r = A.project(j, ["s.name"])
        return A.METER.total, len(r.rows), A.METER.report("A  pi(sigma(student x exam))" + label)

    def expr_b(S, X, label):
        A.METER.reset()
        s, x = A.base("student", S), A.base("exam", X)
        sx = A.select(x, pred_course, "select on exam (pushed down)")
        r = A.project(A.natural_join(s, A.project(sx, ["sid"])), ["name"])
        return A.METER.total, len(r.rows), A.METER.report("B  pi(student |><| pi(sigma(exam)))" + label)

    for label, (SS, XX) in (("  [university.sql]", (S, X)), ("  [generated: 400 students, 2400 exams]", generated(400, 2400))):
        ta, ra, ra_text = expr_a(SS, XX, label)
        tb, rb, rb_text = expr_b(SS, XX, label)
        print(ra_text + "\n")
        print(rb_text + "\n")
        print("same result size: %d = %d; intermediate tuples A:%d  B:%d  (A produces %.1f times more)\n"
              % (ra, rb, ta, tb, ta / tb))


def generated(n_students, n_exams, seed=1):
    rnd = random.Random(seed)
    S = A.Relation(["sid", "name", "major", "start_year"],
                   [(i, "s%d" % i, rnd.choice(["CS", "Math", None]), 2020 + i % 5) for i in range(n_students)])
    rows = set()
    while len(rows) < n_exams:
        rows.add((rnd.randrange(n_students), "C%d" % rnd.randrange(1, 8), 1, Decimal(rnd.choice(["1.0", "1.7", "2.3", "3.0", "5.0"]))))
    return S, A.Relation(["sid", "cid", "attempt", "grade"], sorted(rows))


def cmd_counterexample():
    setup()
    U = uni()
    S, X = U["student"], U["exam"]
    good = lambda d: A.le(d["grade"], Decimal("4.0"))
    left_after = A.project(A.select(A.outer_join(S, X, "left"), good), ["sid"])
    left_before = A.project(A.outer_join(S, A.select(X, good), "left"), ["sid"])
    print("claim:  sigma_p(S left-join X)  =  S left-join sigma_p(X)   with p = (grade <= 4.0)")
    print("left side  (filter after the join):  %d students  %s" % (len(left_after.rows), sorted(r[0] for r in left_after.rows)))
    print("right side (filter before the join): %d students  %s" % (len(left_before.rows), sorted(r[0] for r in left_before.rows)))
    print("only on the right:", sorted(set(left_before.rows) - set(left_after.rows)), "- students without a passing exam, kept with NULL")
    inner_after = A.project(A.select(A.natural_join(S, X), good), ["sid"])
    inner_before = A.project(A.natural_join(S, A.select(X, good)), ["sid"])
    print("\nfor the inner join the two sides agree:", inner_after.rows == inner_before.rows or sorted(inner_after.rows) == sorted(inner_before.rows))
    # selection through difference
    R = A.project(S, ["sid"])
    T = A.project(A.select(S, lambda d: d["major"] == "CS"), ["sid"])
    p = lambda d: A.ge(d["sid"], 4)
    print("\nsigma_p(R - T) = sigma_p(R) - T :", sorted(A.difference(A.select(R, p), T).rows) == sorted(A.select(A.difference(R, T), p).rows))
    print("sigma_p(R - T) = R - sigma_p(T) : ", sorted(A.difference(R, A.select(T, p)).rows) == sorted(A.select(A.difference(R, T), p).rows),
          "   (false: it is R minus fewer tuples)")


def cmd_bag():
    setup()
    U = uni()
    S = U["student"]
    print("pi[major](student) as a set:", len(A.project(S, ["major"]).rows), "tuples")
    Sb = A.Relation(S.attrs, S.rows, True)
    print("pi[major](student) as a bag:", len(A.project(Sb, ["major"]).rows), "tuples")
    print("SQL: select major from student ->", pg.value("select count(*) from (select major from student) t", DB), "rows;",
          "select distinct major ->", pg.value("select count(*) from (select distinct major from student) t", DB), "rows")
    R = A.Relation(["x"], [(1,), (1,), (1,), (2,)], True)
    T = A.Relation(["x"], [(1,), (1,), (3,)], True)
    print("\nbags R = {1,1,1,2}, T = {1,1,3}")
    print("  R union all T     :", sorted(r[0] for r in A.union(R, T).rows))
    print("  R intersect all T :", sorted(r[0] for r in A.intersect(R, T).rows))
    print("  R except all T    :", sorted(r[0] for r in A.difference(R, T).rows))
    print("  sets: union / intersect / except:", sorted(r[0] for r in A.union(A.Relation(["x"], R.rows), A.Relation(["x"], T.rows)).rows),
          sorted(r[0] for r in A.intersect(A.Relation(["x"], R.rows), A.Relation(["x"], T.rows)).rows),
          sorted(r[0] for r in A.difference(A.Relation(["x"], R.rows), A.Relation(["x"], T.rows)).rows))
    print("  SQL check:", pg.query("select x from (values (1),(1),(1),(2)) r(x) except all select x from (values (1),(1),(3)) t(x) order by x", DB))
    # an identity that holds for sets and fails for bags
    print("\nfor sets, intersection is a join on all attributes; with duplicates the counts differ:")
    j = A.natural_join(R, T)
    print("  R join T (bag) has", len(j.rows), "tuples, R intersect all T has", len(A.intersect(R, T).rows))


def cmd_division():
    setup()
    U = uni()
    C, X = U["course"], U["exam"]
    passed = A.project(A.select(X, lambda d: A.le(d["grade"], Decimal("4.0"))), ["sid", "cid"])
    for pid, who in ((1, "Kern"), (3, "Wu")):
        courses = A.project(A.select(C, lambda d, pid=pid: d["pid"] == pid), ["cid"])
        a = A.divide(passed, courses)
        b = A.divide_by_counting(passed, courses)
        sql = pg.query("""select s.sid from student s where not exists (
            select 1 from course c where c.pid = %d and not exists (
              select 1 from exam e where e.sid = s.sid and e.cid = c.cid and e.grade <= 4.0)) order by 1""" % pid, DB)
        print("passed every course of %s (courses %s): formula %s | counting %s | SQL double NOT EXISTS %s"
              % (who, sorted(r[0] for r in courses.rows), sorted(r[0] for r in a.rows), sorted(r[0] for r in b.rows), [int(r[0]) for r in sql]))
    print("\nNote: the algebra result only contains students who passed at least one course; the SQL has every student for an empty course set.")
    none = A.Relation(["cid"], [])
    print("professor without courses: algebra gives", sorted(r[0] for r in A.divide(passed, none).rows), "(students with a passed exam),",
          "SQL double NOT EXISTS gives all", pg.value("select count(*) from student s where not exists (select 1 from course c where c.pid = 4)", DB), "students")


def cmd_closure():
    setup()
    U = uni()
    Q = U["prereq"]
    print("prereq edges (cid requires req):", sorted(Q.rows))
    for k in (1, 2, 3):
        # a fixed expression with k joins finds paths of length <= k only
        reach = set(Q.rows)
        for _ in range(k - 1):
            step = A.project(A.natural_join(A.rename(Relation_of(reach, Q), {"req": "_m"}), A.rename(Q, {"cid": "_m"})), ["cid", "req"])
            reach |= set(step.rows)
        print("  expression with %d join(s): %d pairs" % (k - 1, len(reach)))
    full, rounds = A.closure(Q)
    print("fixpoint iteration: %d pairs after %d rounds (the last round adds nothing)" % (len(full.rows), rounds))
    print("longest chain needs:", rounds - 1, "joins - the number depends on the DATA, and no fixed algebra expression has that property")


def Relation_of(pairs, like):
    return A.Relation(like.attrs, sorted(pairs))


def cmd_sql_check():
    """Every algebra result of `operators` re-computed in SQL; prints OK when they agree."""
    setup()
    U = uni()
    S, C, P, X = U["student"], U["course"], U["professor"], U["exam"]
    pairs = [
        ("natural join course-professor", len(A.natural_join(C, A.rename(P, {"name": "prof"})).rows),
         "select count(*) from course c join professor p on p.pid = c.pid"),
        ("left outer join", len(A.outer_join(C, A.rename(P, {"name": "prof"}), "left").rows),
         "select count(*) from course c left join professor p on p.pid = c.pid"),
        ("full outer join", len(A.outer_join(A.rename(P, {"name": "prof"}), C, "full").rows),
         "select count(*) from professor p full join course c on p.pid = c.pid"),
        ("pi[major](student) as set", len(A.project(S, ["major"]).rows), "select count(*) from (select distinct major from student) t"),
        ("sigma[start_year>=2024]", len(A.select(S, lambda d: A.ge(d["start_year"], 2024)).rows),
         "select count(*) from student where start_year >= 2024"),
    ]
    ok = True
    for name, n, sql in pairs:
        m = int(pg.value(sql, DB))
        print("%-32s algebra %2d   SQL %2d   %s" % (name, n, m, "OK" if n == m else "DIFFERENT"))
        ok = ok and n == m
    print("RESULT:", "ALL AGREE" if ok else "MISMATCH")


def cmd_ops():
    """One operator at a time, each with its SQL and its result."""
    setup()

    def q(title, head, sql):
        rows = pg.query(sql, DB)
        print("%s\n  %s" % (title, sql))
        table(head, [["NULL" if x is None else x for x in r] for r in rows])
        print("  (%d rows)\n" % len(rows))
    q("selection: students who started in 2024 or later", ["sid", "name", "major", "start_year"],
      "select * from student where start_year >= 2024 order by sid")
    q("projection: only the column major", ["major"], "select distinct major from student order by major")
    q("union: students who are registered for C4 or for C5", ["sid"],
      "select sid from enrolment where cid = 'C4' union select sid from enrolment where cid = 'C5' order by sid")
    q("difference: registered for C4 but not for C5", ["sid"],
      "select sid from enrolment where cid = 'C4' except select sid from enrolment where cid = 'C5' order by sid")
    q("product: every course beside every professor (first 5 rows)", ["cid", "course.pid", "professor.pid", "name"],
      "select c.cid, c.pid, p.pid, p.name from course c, professor p order by c.cid, p.pid limit 5")
    print("  rows in the whole product: %s = 7 courses x 4 professors\n" % pg.value("select count(*) from course, professor", DB))
    q("join: only the pairs that belong together", ["cid", "title", "name"],
      "select c.cid, c.title, p.name from course c join professor p on p.pid = c.pid order by c.cid")
    q("left outer join: every course, with a professor or without", ["cid", "title", "name"],
      "select c.cid, c.title, p.name from course c left join professor p on p.pid = c.pid order by c.cid")
    q("semijoin: professors who teach something", ["name"],
      "select name from professor p where exists (select 1 from course c where c.pid = p.pid) order by pid")
    q("antijoin: professors who teach nothing", ["name"],
      "select name from professor p where not exists (select 1 from course c where c.pid = p.pid) order by pid")
    q("grouping: one line per course", ["cid", "registrations"], "select cid, count(*) from enrolment group by cid order by cid")


def cmd_every():
    """'Passed every course of Kern', one step at a time."""
    setup()
    q = lambda sql: pg.query(sql, DB)
    passed = "select distinct sid, cid from exam where grade <= 4.0"
    everyone = "select distinct sid from (%s) a" % passed
    kern = "select cid from course where pid = 1"
    wish = "select s.sid, k.cid from (%s) s, (%s) k" % (everyone, kern)
    missing = "(%s) except (%s)" % (wish, passed)
    print("step 1, who has passed anything:  ", " ".join(r[0] for r in q(everyone + " order by 1")))
    print("step 2, Kern's courses:           ", " ".join(r[0] for r in q(kern + " order by 1")))
    print("step 3, the wish list: %d pairs" % len(q(wish)))
    m = q("select * from (%s) m order by 1, 2" % missing)
    print("step 4, wishes that did not come true: %d pairs:  %s" % (len(m), "  ".join("%s-%s" % tuple(r) for r in m)))
    print("step 5, who appears there:        ", " ".join(sorted({r[0] for r in m})))
    print("step 6, everyone else:            ", " ".join(r[0] for r in q("(%s) except select sid from (%s) m order by 1" % (everyone, missing))))


COMMANDS = {"file": cmd_file, "redundancy": cmd_redundancy, "update": cmd_update, "insertion": cmd_insertion, "deletion": cmd_deletion,
            "split": cmd_split, "joinback": cmd_joinback, "refuse": cmd_refuse, "seat": cmd_seat, "ops": cmd_ops, "every": cmd_every, "db": cmd_db, "independence": cmd_independence, "operators": cmd_operators,
            "pushdown": cmd_pushdown, "counterexample": cmd_counterexample, "bag": cmd_bag,
            "division": cmd_division, "closure": cmd_closure, "sql-check": cmd_sql_check}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
