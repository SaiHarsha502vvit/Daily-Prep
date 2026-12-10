#!/usr/bin/env python3
"""Reproduces every computed answer of exercise sheet 1 (run: python sheet1_check.py).  Prints one block per exercise."""
import os
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import pgcourse as pg  # noqa: E402
import algebra as A    # noqa: E402

DB = "sheet1"


def q(sql):
    return pg.query(sql, DB)


def col(sql):
    return [r[0] if r[0] is not None else "NULL" for r in q(sql)]


def main():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.run_file(os.path.join(HERE, "..", "data", "university.sql"), DB)
    pg.query("""create table boss (emp text, mgr text);
        insert into boss values ('B','A'), ('C','A'), ('D','B'), ('E','B'), ('F','C'), ('G','F'), ('E','C');
        create table vals (v int);
        insert into vals values (1), (2), (2), (4), (5), (5), (5), (9)""", DB)
    U = A.load_university(DB)
    S, C, P, E, X = (U[k] for k in ("student", "course", "professor", "enrolment", "exam"))
    D4 = Decimal("4.0")

    print("== Exercise 1: pi[name](sigma[credits>=5](course |><| professor))")
    r = A.project(A.natural_join(A.select(C, lambda d: d["credits"] >= 5), A.rename(P, {"name": "prof"})), ["prof"])
    print("   set:", sorted(x[0] for x in r.rows))
    rb = A.project(A.natural_join(A.select(A.Relation(C.attrs, C.rows, True), lambda d: d["credits"] >= 5), A.rename(P, {"name": "prof"})), ["prof"])
    print("   bag size:", len(rb.rows), sorted(x[0] for x in rb.rows))
    print("   SQL select distinct p.name:", col("select distinct p.name from course c join professor p on p.pid = c.pid where c.credits >= 5 order by 1"))

    print("== Exercise 2: pi[sid](student) - pi[sid](sigma[grade<=4.0](exam))")
    r = A.difference(A.project(S, ["sid"]), A.project(A.select(X, lambda d: A.le(d["grade"], D4)), ["sid"]))
    print("   algebra:", sorted(x[0] for x in r.rows))
    print("   SQL except:", col("select sid from student except select sid from exam where grade <= 4.0 order by 1"))
    print("   SQL not exists:", col("select sid from student s where not exists (select 1 from exam e where e.sid = s.sid and e.grade <= 4.0) order by 1"))
    print("   SQL not in:", col("select sid from student where sid not in (select sid from exam where grade <= 4.0) order by 1"))

    print("== Exercise 3: select s.name from student s join enrolment e using (sid) join course c using (cid) where c.credits = 6 group by s.name")
    r = A.project(A.natural_join(A.natural_join(S, E), A.select(C, lambda d: d["credits"] == 6)), ["name"])
    print("   algebra:", sorted(x[0] for x in r.rows))
    print("   SQL:", col("select s.name from student s join enrolment e using (sid) join course c using (cid) where c.credits = 6 group by s.name order by 1"))
    print("   without group by: rows =", len(q("select s.name from student s join enrolment e using (sid) join course c using (cid) where c.credits = 6")))

    print("== Exercise 4: NULL predictions")
    for label, sql in [
        ("a", "select count(*) from student where major <> 'CS'"),
        ("b", "select count(*) from student where not (major = 'CS' or start_year = 2023)"),
        ("c", "select count(*) from course where pid not in (select pid from course where cid = 'C6')"),
        ("d", "select sum(grade) from exam where cid = 'C3'"),
        ("e", "select count(*) from (select major from student union select null) t"),
        ("f", "select count(*) from course c left join professor p on p.pid = c.pid where p.dept <> 'CS'"),
        ("g", "select count(*) from course c left join professor p on p.pid = c.pid and p.dept <> 'CS'"),
    ]:
        print("   (%s) %s -> %s" % (label, sql, q(sql)[0][0]))

    print("== Exercise 5: pi_A(R u S) = pi_A(R) u pi_A(S) holds; pi_A(R - S) = pi_A(R) - pi_A(S) fails")
    R = A.Relation(["a", "b"], [(1, "x"), (2, "y")])
    T = A.Relation(["a", "b"], [(1, "z"), (2, "y")])
    lhs = A.project(A.difference(R, T), ["a"])
    rhs = A.difference(A.project(R, ["a"]), A.project(T, ["a"]))
    print("   R=%s S=%s" % (R.rows, T.rows))
    print("   pi_a(R - S) =", sorted(lhs.rows), "  pi_a(R) - pi_a(S) =", sorted(rhs.rows))
    print("   union identity on the example:", sorted(A.project(A.union(R, T), ["a"]).rows) == sorted(A.union(A.project(R, ["a"]), A.project(T, ["a"])).rows))

    print("== Exercise 6: intermediate tuples, names of students enrolled in a 6-credit course")
    A.METER.reset()
    s_, e_, c_ = (A.base(n, r) for n, r in (("student", S), ("enrolment", E), ("course", C)))
    se = A.theta_join(A.prefix(s_, "s"), A.prefix(e_, "e"), lambda d: A.eq(d["s.sid"], d["e.sid"]), "join student, enrolment")
    sec = A.theta_join(se, A.prefix(c_, "c"), lambda d: A.eq(d["e.cid"], d["c.cid"]), "join with course")
    res1 = A.project(A.select(sec, lambda d: d["c.credits"] == 6), ["s.name"])
    print("   plan 1 (join, join, then select): total tuples produced =", A.METER.total, " result", sorted(x[0] for x in res1.rows))
    print("   plan 1 detail:", A.METER.log)
    A.METER.reset()
    s_, e_, c_ = (A.base(n, r) for n, r in (("student", S), ("enrolment", E), ("course", C)))
    c6 = A.project(A.select(c_, lambda d: d["credits"] == 6), ["cid"])
    res2 = A.project(A.natural_join(s_, A.natural_join(e_, c6)), ["name"])
    print("   plan 2 (select first, project early):  total =", A.METER.total, " result", sorted(x[0] for x in res2.rows))
    print("   plan 2 detail:", A.METER.log)
    A.METER.reset()
    s_, e_, c_ = (A.base(n, r) for n, r in (("student", S), ("enrolment", E), ("course", C)))
    big = A.select(A.product(A.product(A.prefix(s_, "s"), A.prefix(e_, "e")), A.prefix(c_, "c")),
                   lambda d: A.AND(A.eq(d["s.sid"], d["e.sid"]), A.eq(d["e.cid"], d["c.cid"]), A.eq(d["c.credits"], 6)))
    big = A.project(big, ["s.name"])
    print("   plan 0 (product of three tables, then select, then project): products =", [n for op, n in A.METER.log if op == "product"], "total =", A.METER.total)
    print("   plan 0 detail:", A.METER.log)

    print("== Exercise 7: students enrolled in every course of professor 3")
    courses = A.project(A.select(C, lambda d: d["pid"] == 3), ["cid"])
    r = A.divide(A.project(E, ["sid", "cid"]), courses)
    print("   algebra:", sorted(x[0] for x in r.rows))
    print("   SQL double not exists:", col("select sid from student s where not exists (select 1 from course c where c.pid = 3 and not exists (select 1 from enrolment e where e.sid = s.sid and e.cid = c.cid)) order by 1"))
    print("   SQL counting:", col("select e.sid from enrolment e join course c on c.cid = e.cid where c.pid = 3 group by e.sid having count(*) = (select count(*) from course where pid = 3) order by 1"))
    print("   professor 4 (no courses): double not exists gives", len(col("select sid from student s where not exists (select 1 from course c where c.pid = 4 and not exists (select 1 from enrolment e where e.sid = s.sid and e.cid = c.cid))")), "students; counting gives",
          len(col("select e.sid from enrolment e join course c on c.cid = e.cid where c.pid = 4 group by e.sid having count(*) = (select count(*) from course where pid = 4)")))

    print("== Exercise 8: fan-out")
    bad = """select s.sid, sum(c.credits) from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid
             join exam x on x.sid = s.sid group by s.sid order by 1"""
    good = """select s.sid, sum(c.credits) from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid group by s.sid order by 1"""
    print("   wrong:", q(bad))
    print("   right:", q(good))
    print("   exam rows per student:", q("select sid, count(*) from exam group by sid order by 1"))

    print("== Exercise 9: org chart, everyone below A")
    seen, work, it, rows_all = set(), [("B",), ("C",)], 0, []
    base_rows = [r[0] for r in q("select emp from boss where mgr = 'A' order by 1")]
    print("   iteration 0:", base_rows)
    work = base_rows
    allrows = list(base_rows)
    while work:
        it += 1
        new = sorted(r[0] for w in work for r in q("select emp from boss where mgr = '%s'" % w))
        print("   iteration %d:" % it, new)
        allrows += new
        work = new
    print("   UNION ALL rows:", allrows, "count", len(allrows))
    print("   SQL union all:", col("with recursive t(emp) as (select emp from boss where mgr = 'A' union all select b.emp from t join boss b on b.mgr = t.emp) select emp from t order by 1"))
    print("   SQL union:", col("with recursive t(emp) as (select emp from boss where mgr = 'A' union select b.emp from t join boss b on b.mgr = t.emp) select emp from t order by 1"))
    pg.query("insert into boss values ('A', 'G')", DB)
    try:
        pg.query("with recursive t(emp) as (select emp from boss where mgr = 'A' union all select b.emp from t join boss b on b.mgr = t.emp) select count(*) from t", DB, settings={"statement_timeout": "2000"})
    except pg.PgError as e:
        print("   after adding (A, G): union all ->", e)
    print("   after adding (A, G): union ->", col("with recursive t(emp) as (select emp from boss where mgr = 'A' union select b.emp from t join boss b on b.mgr = t.emp) select emp from t order by 1"))

    print("== Exercise 10: frames over v = 1, 2, 2, 4, 5, 5, 5, 9")
    sql = """select v,
        sum(v) over (order by v rows between 1 preceding and 1 following) as rows_1,
        sum(v) over (order by v range between 1 preceding and 1 following) as range_1,
        sum(v) over (order by v groups between 1 preceding and current row) as groups_1,
        rank() over (order by v desc) as rk_desc, dense_rank() over (order by v desc) as drk_desc
        from vals order by v, rows_1"""
    print("   v | rows_1 | range_1 | groups_1 | rank desc | dense_rank desc")
    for r in q(sql):
        print("   " + " | ".join(r))
    print("   default frame sum(v) over (order by v):", [r[0] for r in q("select sum(v) over (order by v) from vals order by v")])


main()
