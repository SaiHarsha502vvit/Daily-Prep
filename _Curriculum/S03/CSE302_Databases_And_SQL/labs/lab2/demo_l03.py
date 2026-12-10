#!/usr/bin/env python3
"""Demo for lecture L03 (subqueries, recursion and window functions).  Usage:  python demo_l03.py <command>

Commands: subqueries  ctes  correlated  recursion  cycles  frames  ranking  islands  topn  lateral
Every command rebuilds database `l03` (or `l03big`, for `correlated`).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pgcourse as pg  # noqa: E402

DB = "l03"


def setup():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.run_file(os.path.join(HERE, "..", "data", "university.sql"), DB)


def table(sql, header, db=DB, indent="  "):
    rows = pg.query(sql, db)
    out = [header] + [["NULL" if x is None else x for x in r] for r in rows]
    w = [max(len(r[i]) for r in out) for i in range(len(header))]
    for k, r in enumerate(out):
        print(indent + " | ".join(x.ljust(w[i]) for i, x in enumerate(r)).rstrip())
        if k == 0:
            print(indent + "-+-".join("-" * x for x in w))


def show(sql):
    print("  " + sql.strip().replace("\n", "\n  "))


def cmd_subqueries():
    setup()
    print("scalar subquery: exams better than the average grade (avg of the 13 graded exams = 2.592)")
    q = "select sid, cid, grade from exam where grade < (select avg(grade) from exam) order by sid, cid"
    show(q); table(q, ["sid", "cid", "grade"])
    print("a scalar subquery that returns two rows is an error:")
    try:
        pg.query("select name, (select grade from exam where sid = student.sid) from student", DB)
    except pg.PgError as e:
        print("  ERROR:", e)
    print("EXISTS, IN and = ANY say the same thing (students with a failed exam, grade 4.0 < g):")
    for q in ("select name from student s where exists (select 1 from exam x where x.sid = s.sid and x.grade > 4.0) order by 1",
              "select name from student where sid in (select sid from exam where grade > 4.0) order by 1",
              "select name from student where sid = any (select sid from exam where grade > 4.0) order by 1"):
        print("  %-110s -> %s" % (q.split(" order")[0], [r[0] for r in pg.query(q, DB)]))
    print("> ALL on an empty set is true, > ALL with a NULL in the set is never true:")
    print("  courses with credits > all (credits of C9-courses, none):", pg.value("select count(*) from course where credits > all (select credits from course where cid = 'C9')", DB), "of 7")
    print("  exam grades > all (grades of student 1, which include NULL):", pg.value("select count(*) from exam where grade > all (select grade from exam where sid = 1)", DB))
    print("  same with the NULL removed:", pg.value("select count(*) from exam where grade > all (select grade from exam where sid = 1 and grade is not null)", DB))
    print("CTE: give a subquery a name, so that the main query reads top to bottom (students with at least 3 passed courses):")
    q = """with passed as (select distinct sid, cid from exam where grade <= 4.0)
select s.name, count(*) as passed_courses from student s join passed p on p.sid = s.sid group by s.name having count(*) >= 3 order by 1"""
    show(q); table(q, ["name", "passed_courses"])


def explain_rows(sql, db):
    """(node types, rows examined in total): for every node, (actual rows + rows removed by filter) * loops of leaf scans."""
    plan = pg.explain(sql, db)
    nodes = pg.plan_nodes(plan)
    examined = 0
    for n in nodes:
        if "Scan" in n["Node Type"]:
            examined += (n["Actual Rows"] + n.get("Rows Removed by Filter", 0) + n.get("Rows Removed by Index Recheck", 0)) * n["Actual Loops"]
    return [n["Node Type"] + (" x%d" % n["Actual Loops"] if n["Actual Loops"] > 1 else "") for n in nodes], examined


def cmd_ctes():
    pg.ensure_started()
    db = "l03big"
    pg.recreate_db(db)
    pg.query("""create table x (sid int not null, cid int not null, grade numeric(2,1));
                insert into x select (i * 7919) % 1000 + 1, i % 7, (array[1.0, 1.7, 2.3, 3.0, 5.0])[1 + i % 5] from generate_series(1, 5000) i;
                create index x_sid on x (sid); analyze x""", db)
    print("5000 rows in x with an index on x(sid); the same question written four ways: the exams of student 5")
    for label, sql in (
        ("subquery in FROM", "select * from (select * from x) t where sid = 5"),
        ("CTE, default", "with t as (select * from x) select * from t where sid = 5"),
        ("CTE, MATERIALIZED", "with t as materialized (select * from x) select * from t where sid = 5"),
        ("CTE used twice, default", "with t as (select * from x) select count(*) from t a join t b on b.sid = a.sid and b.cid = a.cid + 1 where a.sid = 5"),
    ):
        plan = pg.explain(sql, db)
        nodes = pg.plan_nodes(plan)
        leaf = [n for n in nodes if n["Node Type"] in ("Seq Scan", "Index Scan", "Bitmap Heap Scan", "Index Only Scan")]
        rows = sum(n["Actual Rows"] + n.get("Rows Removed by Filter", 0) for n in leaf)
        print("  %-24s nodes: %-72s rows read from x: %d" % (label, [n["Node Type"] for n in nodes], rows))


def cmd_correlated():
    pg.ensure_started()
    db = "l03big"
    pg.recreate_db(db)
    pg.query("""create table s (sid int primary key, name text);
                create table x (sid int not null, cid int not null, grade numeric(2,1));
                insert into s select i, 'n' || i from generate_series(1, 1000) i;
                insert into x select (i * 7919) % 1000 + 1, i % 7, (array[1.0, 1.7, 2.3, 3.0, 5.0])[1 + i % 5] from generate_series(1, 5000) i;
                analyze s; analyze x""", db)
    print("1000 students, 5000 exam rows, no index on x(sid).")
    corr = "select s.sid, (select count(*) from x where x.sid = s.sid) as n from s"
    nodes, ex = explain_rows(corr, db)
    print("correlated scalar subquery:\n  ", corr, "\n   plan nodes:", nodes, "\n   rows examined by scans of s and x together:", ex)
    dec = "select s.sid, coalesce(c.n, 0) as n from s left join (select sid, count(*) n from x group by sid) c on c.sid = s.sid"
    nodes, ex2 = explain_rows(dec, db)
    print("decorrelated by hand (aggregate once, join):\n  ", dec, "\n   plan nodes:", nodes, "\n   rows examined by scans of s and x together:", ex2)
    a = pg.query(corr + " order by 1", db)
    b = pg.query(dec + " order by 1", db)
    print("same result:", a == b, "; ratio of rows examined: %.0f" % (ex / ex2))
    ex_q = "select s.sid from s where exists (select 1 from x where x.sid = s.sid and x.grade = 5.0)"
    nodes, ex3 = explain_rows(ex_q, db)
    print("EXISTS is decorrelated by the planner itself:\n  ", ex_q, "\n   plan nodes:", nodes, "\n   rows examined by scans of s and x together:", ex3)
    pg.query("create index x_sid on x (sid); analyze x", db)
    nodes, ex4 = explain_rows(corr, db)
    print("the correlated subquery with an index on x(sid):\n   plan nodes:", nodes, "\n   rows examined by scans of s and x together:", ex4,
          "(1000 index probes, each reading about 5 rows)")


def cmd_recursion():
    setup()
    print("prereq: cid requires req.  Which courses does C7 need, directly or indirectly?")
    q = """with recursive need(cid, req) as (
         select cid, req from prereq
         union
         select n.cid, p.req from need n join prereq p on p.cid = n.req
       )
       select req from need where cid = 'C7' order by req"""
    show(q)
    print("  result:", [r[0] for r in pg.query(q, DB)])
    print("\nthe same computation by hand, iteration by iteration (working table = the rows found in the last round):")
    seen = {tuple(r) for r in pg.query("select cid, req from prereq", DB)}
    work = set(seen)
    it = 0
    print("  iteration 0 (the base query): %d rows %s" % (len(work), sorted(work)))
    while work:
        it += 1
        new = set()
        for (c, r) in work:
            for (r2,) in pg.query("select req from prereq where cid = '%s'" % r, DB):
                new.add((c, r2))
        new -= seen
        seen |= new
        work = new
        print("  iteration %d: join(working table, prereq) gives %d new rows %s" % (it, len(new), sorted(new)))
    print("  the working table is empty: stop.  total %d rows; SQL gives %d" % (len(seen), int(pg.value("""
        with recursive need(cid, req) as (select cid, req from prereq union select n.cid, p.req from need n join prereq p on p.cid = n.req)
        select count(*) from need""", DB))))
    print("\nhierarchy with depth: all requirements of C7 with the number of steps (UNION ALL is fine: this graph has no cycle)")
    q = """with recursive need(req, depth) as (
         select req, 1 from prereq where cid = 'C7'
         union all
         select p.req, n.depth + 1 from need n join prereq p on p.cid = n.req
       )
       select req, depth from need order by depth, req"""
    show(q); table(q, ["req", "depth"])
    print("  C1 is reached once because only one path leads to it; a diamond would reach a course twice with UNION ALL")


def cmd_cycles():
    setup()
    pg.query("insert into prereq values ('C1', 'C7')", DB)       # a mistake in the data: C1 now requires C7
    print("data error: C1 requires C7, and C7 needs C3 needs C2 needs C1: a cycle")
    base = "select cid, req from prereq"
    q_union = f"""with recursive need(cid, req) as ({base} union select n.cid, p.req from need n join prereq p on p.cid = n.req)
                  select count(*) from need"""
    print("  UNION  (a row that is already there is not added again): terminates, rows =", pg.value(q_union, DB))
    q_all = f"""with recursive need(cid, req) as ({base} union all select n.cid, p.req from need n join prereq p on p.cid = n.req)
                select count(*) from need"""
    try:
        pg.query(q_all, DB, settings={"statement_timeout": "3000"})
    except pg.PgError as e:
        print("  UNION ALL with a cycle: ERROR:", e)
    print("  UNION ALL with a depth limit shows what the iteration does (rows produced per depth, start C7):")
    q = """with recursive need(req, depth) as (
             select req, 1 from prereq where cid = 'C7'
             union all
             select p.req, n.depth + 1 from need n join prereq p on p.cid = n.req where n.depth < 8)
           select depth, count(*) from need group by depth order by depth"""
    table(q, ["depth", "rows"])
    print("  a path column makes the cycle visible, and CYCLE (PostgreSQL 14+) does the bookkeeping:")
    q = """with recursive need(cid, req) as (
             select cid, req from prereq where cid = 'C7'
             union all
             select n.req, p.req from need n join prereq p on p.cid = n.req
           ) cycle req set is_cycle using path
           select req, is_cycle, path from need order by array_length(path, 1), req"""
    rows = pg.query(q, DB)
    for r in rows:
        print("   ", r)


def cmd_frames():
    setup()
    print("13 graded exams sorted by grade; ties at 1.7 (4 times), 2.3 (4 times), 5.0 (twice).  Running count, frame = start .. current row:")
    q = """select sid, cid, grade, rows_run, range_run from (
       select sid, cid, grade,
       count(*) over (order by grade rows between unbounded preceding and current row) as rows_run,
       count(*) over (order by grade range between unbounded preceding and current row) as range_run
       from exam where grade is not null) t order by grade, rows_run"""
    show(q); table(q, ["sid", "cid", "grade", "ROWS", "RANGE"])
    print("  ROWS counts positions: among the four 1.7 rows the numbers 2..5 are handed out in an order nobody controls.")
    print("  RANGE counts the current row's peers (equal grade) as inside the frame: all four 1.7 rows see 5.")
    print("\nthe default frame when ORDER BY is present is RANGE, not ROWS.  Running sum of the grades up to 2.3:")
    q = """select sid, cid, grade, default_frame, rows_frame from (
       select sid, cid, grade, sum(grade) over (order by grade) as default_frame,
       sum(grade) over (order by grade, sid, cid rows between unbounded preceding and current row) as rows_frame
       from exam where grade is not null and grade <= 2.3) t order by grade, sid, cid"""
    table(q, ["sid", "cid", "grade", "sum, default frame", "sum, ROWS (ties by sid, cid)"])
    print("\nwindows that look back: 1 PRECEDING in three units (count of rows in the frame):")
    q = """select sid, cid, grade,
       count(*) over (order by grade rows between 1 preceding and current row) as rows_1,
       count(*) over (order by grade groups between 1 preceding and current row) as groups_1,
       count(*) over (order by grade range between 0.6 preceding and current row) as range_06
       from exam where grade is not null order by grade, sid, cid"""
    show(q); table(q, ["sid", "cid", "grade", "ROWS 1", "GROUPS 1", "RANGE 0.6"])
    print("  ROWS 1 = this row and the one before it (2, except at the very start).")
    print("  GROUPS 1 = this row's peer group and the whole previous peer group.  RANGE 0.6 = every row whose grade is within 0.6 below mine, plus peers.")


def cmd_ranking():
    setup()
    print("ranking the 13 graded exams by grade; ties!")
    q = """select sid, cid, grade,
       row_number() over (order by grade, sid, cid) as row_number,
       rank() over (order by grade) as rank,
       dense_rank() over (order by grade) as dense_rank,
       ntile(3) over (order by grade, sid, cid) as ntile3
       from exam where grade is not null order by grade, sid, cid"""
    show(q); table(q, ["sid", "cid", "grade", "row_number", "rank", "dense_rank", "ntile3"])
    print("\nrunning total of credits per student in the order of enrolment term:")
    q = """select e.sid, e.term, c.cid, c.credits, sum(c.credits) over (partition by e.sid order by e.term, c.cid) as running
           from enrolment e join course c using (cid) where e.sid in (1, 3) order by e.sid, e.term, c.cid"""
    table(q, ["sid", "term", "cid", "credits", "running"])
    print("\nlag: grade change from the previous exam of the same student (in course order):")
    q = """select sid, cid, grade, lag(grade) over w as prev, grade - lag(grade) over w as change
           from exam where sid in (1, 3) window w as (partition by sid order by cid, attempt) order by sid, cid"""
    table(q, ["sid", "cid", "grade", "prev", "change"])


def cmd_islands():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query("""create table visit (uid int, day int);
                insert into visit values (1,1),(1,2),(1,3),(1,5),(1,6),(1,9),(2,4),(2,4),(2,5);""", DB)
    print("visit(uid, day): user 1 came on days 1,2,3,5,6,9; user 2 on days 4,4,5 (a duplicate!)")
    print("gaps and islands: a run of consecutive days is an island.  day - row_number() is constant inside an island:")
    q = """select uid, day, row_number() over (partition by uid order by day) as rn,
                  day - row_number() over (partition by uid order by day) as grp
           from (select distinct uid, day from visit) v order by uid, day"""
    show(q); table(q, ["uid", "day", "rn", "day - rn"])
    q = """select uid, min(day) as first_day, max(day) as last_day, count(*) as days
           from (select uid, day, day - row_number() over (partition by uid order by day) as grp
                 from (select distinct uid, day from visit) v) t
           group by uid, grp order by uid, first_day"""
    print("the islands:"); table(q, ["uid", "first", "last", "days"])
    q = """select uid, prev + 1 as gap_start, day - 1 as gap_end
           from (select uid, day, lag(day) over (partition by uid order by day) as prev from (select distinct uid, day from visit) v) t
           where day - prev > 1 order by uid, gap_start"""
    print("the gaps (with lag):"); table(q, ["uid", "gap_start", "gap_end"])
    print("without DISTINCT, user 2's duplicate day 4 gives row_number 1,2,3 for days 4,4,5: day - rn = 3,2,2 and the island splits wrongly:")
    q = """select uid, min(day), max(day) from (select uid, day, day - row_number() over (partition by uid order by day) g from visit where uid = 2) t group by uid, g order by 2"""
    table(q, ["uid", "first", "last"])


def cmd_topn():
    setup()
    print("the two best exams per course (by grade), row_number() with a tie-break:")
    q = """select cid, sid, grade from (
             select cid, sid, grade, row_number() over (partition by cid order by grade, sid) as rn
             from exam where grade is not null) t where rn <= 2 order by cid, rn"""
    show(q); table(q, ["cid", "sid", "grade"])
    print("the best exam per course with rank(): ties are all kept (C1 and C5 each have two 1.7):")
    q = """select cid, sid, grade, rk from (
             select cid, sid, grade, rank() over (partition by cid order by grade) as rk
             from exam where grade is not null) t where rk <= 1 order by cid, sid"""
    table(q, ["cid", "sid", "grade", "rank"])
    print("the standard way to say it for one course: fetch first 1 row with ties:")
    q = "select sid, grade from exam where cid = 'C1' and grade is not null order by grade fetch first 1 row with ties"
    show(q); table(q, ["sid", "grade"])


def cmd_lateral():
    setup()
    print("top-2 per course with LATERAL: for every course, run a small LIMIT query that may refer to the course row")
    q = """select c.cid, t.sid, t.grade
           from course c cross join lateral (
               select sid, grade from exam x where x.cid = c.cid and x.grade is not null order by grade, sid limit 2) t
           order by c.cid, t.grade, t.sid"""
    show(q); table(q, ["cid", "sid", "grade"])
    print("courses without exams vanish with CROSS JOIN LATERAL; LEFT JOIN LATERAL ... ON true keeps them:")
    q = """select c.cid, t.sid, t.grade
           from course c left join lateral (
               select sid, grade from exam x where x.cid = c.cid and x.grade is not null order by grade, sid limit 1) t on true
           order by c.cid"""
    table(q, ["cid", "sid", "grade"])
    print("the window version of the first query:")
    q = """select cid, sid, grade from (select cid, sid, grade, row_number() over (partition by cid order by grade, sid) rn
             from exam where grade is not null) t where rn <= 2 order by cid, grade, sid"""
    print("  rows:", len(pg.query(q, DB)), "(the same 8 rows as the first LATERAL query)")


COMMANDS = {k[4:]: v for k, v in globals().items() if k.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
