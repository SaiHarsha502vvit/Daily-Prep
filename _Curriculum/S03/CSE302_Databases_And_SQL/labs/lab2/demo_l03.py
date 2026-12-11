#!/usr/bin/env python3
"""Demo for lecture L03 (subqueries, recursion and window functions).  Usage:  python demo_l03.py <command>

Commands: subqueries  ctes  correlated  recursion  cycles  frames  ranking  islands  topn  lateral    (the first demos of the lecture)
          scalar  insets  allsteps  ctesteps  ctemeasure  corrsteps  corrcost  rounds  cyclesteps  windowintro  rankingsteps
          framesteps  runningsteps  islandsteps  topnsteps  lateralsteps
          (the step-by-step demos: they print every intermediate table of the lecture as a Markdown table)
Every command rebuilds database `l03` (or `l03big`, for the commands that need 1000 or 5000 rows).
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


# ---------------------------------------------------------------- step-by-step demos (every table of the lecture)
def md_rows(label, caption, header, rows):
    """Print one Markdown table.  The line [label] caption names it; the lecture copies these tables."""
    print("[%s] %s" % (label, caption))
    print("| " + " | ".join(header) + " |")
    print("| " + " | ".join("---" for _ in header) + " |")
    for r in rows:
        print("| " + " | ".join("NULL" if x is None else str(x) for x in r) + " |")
    print()
    return rows


def md(label, caption, sql, header, db=DB):
    return md_rows(label, caption, header, pg.query(sql, db))


def tv(cond):
    """SQL text that turns a condition into the words true / false / unknown."""
    return "case when (%s) then 'true' when not (%s) then 'false' else 'unknown' end" % (cond, cond)


def err(sql, db=DB, settings=None):
    try:
        pg.query(sql, db, settings=settings)
        print("  no error")
    except pg.PgError as e:
        print("  ERROR:", e)


def cmd_scalar():
    setup()
    md("avg", "the inner query on its own", "select count(grade), sum(grade), avg(grade), round(avg(grade), 4) from exam",
       ["count(grade)", "sum(grade)", "avg(grade)", "rounded"])
    md("compare", "every exam row against the average",
       "select sid, cid, attempt, grade, " + tv("grade < (select avg(grade) from exam)") + " from exam order by sid, cid, attempt",
       ["sid", "cid", "attempt", "grade", "grade < avg"])
    r = md("result", "select sid, cid, grade from exam where grade < (select avg(grade) from exam)",
           "select sid, cid, grade from exam where grade < (select avg(grade) from exam) order by sid, cid", ["sid", "cid", "grade"])
    print("rows:", len(r), "\n")
    md("exam_rows", "how many exam rows does each student have?", "select s.sid, s.name, (select count(*) from exam x where x.sid = s.sid) from student s order by s.sid",
       ["sid", "name", "exam rows"])
    print("select name, (select grade from exam where sid = student.sid) from student:")
    err("select name, (select grade from exam where sid = student.sid) from student")
    print()
    md("zero_rows", "a scalar subquery that finds exactly one row (sid, cid, attempt is the key), or none",
       "select s.sid, s.name, (select grade from exam x where x.sid = s.sid and x.cid = 'C4' and x.attempt = 1) from student s order by s.sid",
       ["sid", "name", "grade in C4, attempt 1"])


def cmd_insets():
    setup()
    md("failed", "the failed exams: select sid, cid, grade from exam where grade > 4.0", "select sid, cid, grade from exam where grade > 4.0 order by sid, cid", ["sid", "cid", "grade"])
    md("members", "is each student in the list? and what does EXISTS find for each student?",
       """select s.sid, s.name, """ + tv("s.sid in (select sid from exam where grade > 4.0)") + """,
          """ + tv("s.sid = any (select sid from exam where grade > 4.0)") + """,
          (select count(*) from exam x where x.sid = s.sid and x.grade > 4.0),
          case when exists (select 1 from exam x where x.sid = s.sid and x.grade > 4.0) then 'true' else 'false' end
          from student s order by s.sid""",
       ["sid", "name", "sid in (2, 4)", "sid = any (2, 4)", "failed exams of this student", "exists"])
    for q in ("select name from student s where exists (select 1 from exam x where x.sid = s.sid and x.grade > 4.0) order by 1",
              "select name from student where sid in (select sid from exam where grade > 4.0) order by 1",
              "select name from student where sid = any (select sid from exam where grade > 4.0) order by 1"):
        print("  %-112s -> %s" % (q.split(" order")[0], [r[0] for r in pg.query(q, DB)]))


def cmd_allsteps():
    setup()
    md("grades1", "the grades of student 1: select grade from exam where sid = 1", "select cid, grade from exam where sid = 1 order by cid", ["cid", "grade"])
    md("chain", "grade > all (1.7, 2.3, NULL): one comparison per grade, for three sample values",
       """select g, """ + tv("g > 1.7") + ", " + tv("g > 2.3") + ", " + tv("g > null") + ", " + tv("g > all (select grade from exam where sid = 1)") + ", " + tv("g > all (select grade from exam where sid = 1 and grade is not null)") + """
          from (values (1.0), (2.0), (5.0)) t(g) order by g""",
       ["g", "g > 1.7", "g > 2.3", "g > NULL", "g > all (the list with NULL)", "g > all (NULL removed)"])
    print("exam rows with grade > all (grades of student 1, which include NULL):", pg.value("select count(*) from exam where grade > all (select grade from exam where sid = 1)", DB))
    md("nonnull", "the same with the NULL removed", "select sid, cid, grade from exam where grade > all (select grade from exam where sid = 1 and grade is not null) order by sid, cid", ["sid", "cid", "grade"])
    md("empty", "the credits of the courses, and credits > all (credits of courses C9) where there is no C9",
       "select cid, credits, " + tv("credits > all (select credits from course where cid = 'C9')") + " from course order by cid", ["cid", "credits", "credits > all (empty list)"])


def cmd_ctesteps():
    setup()
    md("passed", "the CTE passed: select distinct sid, cid from exam where grade <= 4.0", "select distinct sid, cid from exam where grade <= 4.0 order by sid, cid", ["sid", "cid"])
    md("counted", "the main query before HAVING: passed courses per student",
       """with passed as (select distinct sid, cid from exam where grade <= 4.0)
          select s.name, count(*) as passed_courses from student s join passed p on p.sid = s.sid group by s.name order by s.name""", ["name", "passed_courses"])
    md("result", "after having count(*) >= 3", """with passed as (select distinct sid, cid from exam where grade <= 4.0)
          select s.name, count(*) as passed_courses from student s join passed p on p.sid = s.sid group by s.name having count(*) >= 3 order by 1""", ["name", "passed_courses"])


def cmd_ctemeasure():
    pg.ensure_started()
    db = "l03big"
    pg.recreate_db(db)
    pg.query("""create table x (sid int not null, cid int not null, grade numeric(2,1));
                insert into x select (i * 7919) % 1000 + 1, i % 7, (array[1.0, 1.7, 2.3, 3.0, 5.0])[1 + i % 5] from generate_series(1, 5000) i;
                create index x_sid on x (sid); analyze x""", db)
    rows = []
    for label, sql in (
        ("subquery in FROM", "select * from (select * from x) t where sid = 5"),
        ("CTE, default", "with t as (select * from x) select * from t where sid = 5"),
        ("CTE, MATERIALIZED", "with t as materialized (select * from x) select * from t where sid = 5"),
        ("CTE used twice, default", "with t as (select * from x) select count(*) from t a join t b on b.sid = a.sid and b.cid = a.cid + 1 where a.sid = 5"),
    ):
        nodes = pg.plan_nodes(pg.explain(sql, db))
        leaf = [n for n in nodes if n["Node Type"] in ("Seq Scan", "Index Scan", "Bitmap Heap Scan", "Index Only Scan")]
        reads = sum(n["Actual Rows"] + n.get("Rows Removed by Filter", 0) for n in leaf)
        rows.append([label, ", ".join(n["Node Type"] for n in nodes), reads])
    md_rows("measure", "the same question, four ways: the exams of student 5 in a table of 5000 rows with an index on x(sid)", ["written as", "plan nodes", "rows read from x"], rows)


def cmd_corrsteps():
    setup()
    outer = pg.query("select sid, name from student order by sid limit 3", DB)
    rows = []
    for sid, name in outer:
        found = pg.query("select cid || ' ' || attempt from exam where sid = %s order by cid, attempt" % sid, DB)
        n = pg.value("select count(*) from exam where sid = %s" % sid, DB)
        rows.append([sid, name, "select count(*) from exam where sid = %s" % sid, ", ".join(r[0] for r in found), n])
    md_rows("outer3", "the correlated subquery, run once per outer row (the first three rows)", ["outer row: sid", "name", "inner query with the value filled in", "exam rows (cid attempt) it finds", "result"], rows)
    corr = "select s.sid, s.name, (select count(*) from exam x where x.sid = s.sid) as n from student s order by s.sid"
    md("corr_all", "select s.sid, s.name, (select count(*) from exam x where x.sid = s.sid) from student s", corr, ["sid", "name", "n"])
    md("grp", "decorrelation, step 1: the inner query for every sid at once: select sid, count(*) from exam group by sid",
       "select sid, count(*) n from exam group by sid order by sid", ["sid", "n"])
    md("inner", "step 2: join it to student (inner join)", "select s.sid, s.name, c.n from student s join (select sid, count(*) n from exam group by sid) c on c.sid = s.sid order by s.sid", ["sid", "name", "n"])
    dec = "select s.sid, s.name, coalesce(c.n, 0) as n from student s left join (select sid, count(*) n from exam group by sid) c on c.sid = s.sid order by s.sid"
    md("left", "step 3: left join, and coalesce(n, 0) for the students without a group", dec, ["sid", "name", "n"])
    print("same result as the correlated query:", pg.query(corr, DB) == pg.query(dec, DB), "\n")
    md("ownavg", "challenge 2: every exam with the average of its own course",
       "select x.sid, x.cid, x.grade, (select round(avg(y.grade), 3) from exam y where y.cid = x.cid) as course_avg, " + tv("x.grade < (select avg(y.grade) from exam y where y.cid = x.cid)") + " from exam x order by x.cid, x.sid, x.attempt",
       ["sid", "cid", "grade", "average of the course", "grade < average"])
    a = pg.query("select x.sid, x.cid, x.attempt from exam x where x.grade < (select avg(y.grade) from exam y where y.cid = x.cid) order by 1, 2, 3", DB)
    b = pg.query("select x.sid, x.cid, x.attempt from exam x join (select cid, avg(grade) a from exam group by cid) t on t.cid = x.cid where x.grade < t.a order by 1, 2, 3", DB)
    print("correlated and decorrelated versions of challenge 2 agree:", a == b, "(%d rows)" % len(a))
    nodes, ex = explain_rows("select x.sid, x.cid from exam x where x.grade < (select avg(y.grade) from exam y where y.cid = x.cid)", DB)
    print("plan of the correlated version on the university data:", nodes)


def cmd_corrcost():
    pg.ensure_started()
    db = "l03big"
    pg.recreate_db(db)
    pg.query("""create table s (sid int primary key, name text);
                create table x (sid int not null, cid int not null, grade numeric(2,1));
                insert into s select i, 'n' || i from generate_series(1, 1000) i;
                insert into x select (i * 7919) % 1000 + 1, i % 7, (array[1.0, 1.7, 2.3, 3.0, 5.0])[1 + i % 5] from generate_series(1, 5000) i;
                analyze s; analyze x""", db)
    corr = "select s.sid, (select count(*) from x where x.sid = s.sid) as n from s"
    dec = "select s.sid, coalesce(c.n, 0) as n from s left join (select sid, count(*) n from x group by sid) c on c.sid = s.sid"
    ex_q = "select s.sid from s where exists (select 1 from x where x.sid = s.sid and x.grade = 5.0)"
    rows = []
    n1, e1 = explain_rows(corr, db)
    rows.append(["correlated, no index", ", ".join(n1), e1])
    n2, e2 = explain_rows(dec, db)
    rows.append(["decorrelated by hand", ", ".join(n2), e2])
    n3, e3 = explain_rows(ex_q, db)
    rows.append(["EXISTS (the planner decorrelates)", ", ".join(n3), e3])
    pg.query("create index x_sid on x (sid); analyze x", db)
    n4, e4 = explain_rows(corr, db)
    rows.append(["correlated, with an index on x(sid)", ", ".join(n4), e4])
    md_rows("cost", "1000 students, 5000 exam rows: rows examined by the scans of s and x together", ["query", "plan nodes (x1000 = run 1000 times)", "rows examined"], rows)
    print("ratio of rows examined, correlated without index / decorrelated: %.0f" % (e1 / e2))
    print("same result:", pg.query(corr + " order by 1", db) == pg.query(dec + " order by 1", db))


def run_rounds(base_sql, step_sql_for, label_prefix):
    """The working-table iteration by hand.  Returns the list of rounds."""
    seen = {tuple(r) for r in pg.query(base_sql, DB)}
    work = sorted(seen)
    rounds = [("base", work, [], len(seen))]
    while work:
        detail = []
        new = set()
        for (c, r) in work:
            nxt = pg.query("select cid, req from prereq where cid = '%s' order by req" % r, DB)
            produced = [(c, q[1]) for q in nxt]
            detail.append(((c, r), nxt, produced))
            for p in produced:
                new.add(p)
        fresh = sorted(new - seen)
        seen |= set(fresh)
        rounds.append((detail, fresh, new, len(seen)))
        work = fresh
    return rounds, seen


def cmd_rounds():
    setup()
    md("prereq", "prereq: to take cid you need req first", "select cid, req from prereq order by cid, req", ["cid", "req"])
    rounds, seen = run_rounds("select cid, req from prereq", None, "")
    base = rounds[0]
    md_rows("round0", "round 0 (the base rule): the working table and the result so far", ["cid", "req"], [list(x) for x in base[1]])
    summary = [["0", "(base rule)", len(base[1]), len(base[1]), base[3]]]
    for k, (detail, fresh, produced, size) in enumerate(rounds[1:], 1):
        rows = []
        for (w, nxt, prod) in detail:
            rows.append(["(%s, %s)" % w, ", ".join("(%s, %s)" % tuple(q) for q in nxt) or "none", ", ".join("(%s, %s)" % p for p in prod) or "none"])
        md_rows("round%d" % k, "round %d: every row of the working table joined with the prereq rows whose cid equals its req" % k,
                ["working row (cid, req)", "prereq rows with cid = req", "pairs produced"], rows)
        md_rows("new%d" % k, "round %d: the new rows (they become the next working table)" % k, ["cid", "req"], [list(x) for x in fresh])
        summary.append([str(k), "%d rows" % len(detail), sum(len(p) for _, _, p in detail), len(fresh), size])
    md_rows("summary", "the working table round by round", ["round", "working table", "pairs produced", "new rows", "rows in the result"], summary)
    q = """with recursive need(cid, req) as (
         select cid, req from prereq
         union
         select n.cid, p.req from need n join prereq p on p.cid = n.req)
       select cid, req from need order by cid, req"""
    sql_rows = pg.query(q, DB)
    print("the server's recursive query returns %d rows; the hand computation %d; equal: %s\n" % (len(sql_rows), len(seen), sorted(map(tuple, sql_rows)) == sorted(seen)))
    md("answer", "select req from need where cid = 'C7'", "with recursive need(cid, req) as (select cid, req from prereq union select n.cid, p.req from need n join prereq p on p.cid = n.req) select cid, req from need where cid = 'C7' order by req", ["cid", "req"])
    dq = """with recursive need(req, depth) as (
         select req, 1 from prereq where cid = 'C7'
         union all
         select p.req, n.depth + 1 from need n join prereq p on p.cid = n.req)
       select req, depth from need order by depth, req"""
    md("depth", "the requirements of C7 with the number of steps (UNION ALL)", dq, ["req", "depth"])
    pg.query("insert into prereq values ('C7', 'C2')", DB)
    md("diamond", "the same query after insert into prereq values ('C7', 'C2'): C7 now also needs C2 directly", dq, ["req", "depth"])
    print("with UNION ALL: %s rows; select distinct req: %s rows\n" % (pg.value("select count(*) from (%s) t" % dq, DB), pg.value("select count(distinct req) from (%s) t" % dq, DB)))
    md("diamond_union", "the same with UNION (depth is part of the row, so UNION cannot merge rows with different depths)", dq.replace("union all", "union"), ["req", "depth"])


def cmd_cyclesteps():
    setup()
    pg.query("insert into prereq values ('C1', 'C7')", DB)
    md("prereq", "prereq with the data error (C1, C7)", "select cid, req from prereq order by cid, req", ["cid", "req"])
    rounds, seen = run_rounds("select cid, req from prereq", None, "")
    summary = [["0", len(rounds[0][1]), len(rounds[0][1]), rounds[0][3]]]
    for k, (detail, fresh, produced, size) in enumerate(rounds[1:], 1):
        summary.append([str(k), sum(len(p) for _, _, p in detail), len(fresh), size])
    md_rows("summary", "UNION with the cycle: round by round", ["round", "pairs produced", "new rows", "rows in the result"], summary)
    print("final rows:", len(seen), "; the server says:", pg.value("""with recursive need(cid, req) as (select cid, req from prereq union select n.cid, p.req from need n join prereq p on p.cid = n.req) select count(*) from need""", DB))
    q = """with recursive need(cid, req) as (select cid, req from prereq union all select n.cid, p.req from need n join prereq p on p.cid = n.req) select count(*) from need"""
    print("UNION ALL with the cycle:")
    err(q, settings={"statement_timeout": "3000"})
    q = """with recursive need(req, depth) as (
             select req, 1 from prereq where cid = 'C7'
             union all
             select p.req, n.depth + 1 from need n join prereq p on p.cid = n.req where n.depth < 8)
           select depth, req from need order by depth, req"""
    md("depth", "UNION ALL, start C7, with a depth limit (where n.depth < 8)", q, ["depth", "req"])
    q = """with recursive need(cid, req) as (
             select cid, req from prereq where cid = 'C7'
             union all
             select n.req, p.req from need n join prereq p on p.cid = n.req
           ) cycle req set is_cycle using path
           select req, is_cycle, path from need order by array_length(path, 1), req"""
    md("path", "the CYCLE clause: req, is_cycle, path", q, ["req", "is_cycle", "path"])


def cmd_windowintro():
    setup()
    md("group_by", "group by: one row per course", "select cid, count(*) from exam group by cid order by cid", ["cid", "count(*)"])
    md("window", "count(*) over (partition by cid): every exam keeps its row",
       "select sid, cid, attempt, grade, count(*) over (partition by cid) from exam order by cid, sid, attempt", ["sid", "cid", "attempt", "grade", "exams in this course"])
    md("window_order", "count(*) over (partition by cid order by sid, attempt): a running count inside each course",
       "select sid, cid, attempt, grade, count(*) over (partition by cid order by sid, attempt) from exam where cid in ('C1', 'C2') order by cid, sid, attempt",
       ["sid", "cid", "attempt", "grade", "running count in the course"])


def cmd_rankingsteps():
    setup()
    md("ranking", "the 13 graded exams sorted by grade, with four numberings",
       """select sid, cid, grade, row_number() over (order by grade, sid, cid), rank() over (order by grade), dense_rank() over (order by grade), ntile(3) over (order by grade, sid, cid)
          from exam where grade is not null order by grade, sid, cid""", ["sid", "cid", "grade", "row_number", "rank", "dense_rank", "ntile(3)"])
    md("why", "where rank and dense_rank come from, one row per distinct grade",
       """select grade, count(*) as rows_with_this_grade, (select count(*) from exam y where y.grade < x.grade) as rows_with_smaller_grade,
                 1 + (select count(*) from exam y where y.grade < x.grade) as rank,
                 (select count(distinct y.grade) from exam y where y.grade <= x.grade) as dense_rank
          from exam x where grade is not null group by grade order by grade""",
       ["grade", "rows with this grade", "rows with a smaller grade", "1 + rows with a smaller grade = rank", "different grades up to this one = dense_rank"])
    md("ntile", "ntile(3): the size of each bucket", "select b, count(*) from (select ntile(3) over (order by grade, sid, cid) b from exam where grade is not null) t group by b order by b", ["bucket", "rows"])


def cmd_framesteps():
    setup()
    base = "select row_number() over (order by grade, sid, cid) as pos, sid, cid, grade from exam where grade is not null"
    md("pos", "the 13 graded exams in a fixed order (grade, sid, cid), with their positions", base + " order by pos", ["pos", "sid", "cid", "grade"])
    q = """select pos, sid, cid, grade,
        array_agg(pos) over (order by grade, pos rows between 1 preceding and current row),
        array_agg(pos) over (order by grade groups between 1 preceding and current row),
        array_agg(pos) over (order by grade range between 0.6 preceding and current row)
        from (%s) t order by pos""" % base
    data = pg.query(q, DB)
    for cur in (3, 6, 10):
        row = data[cur - 1]
        sets = [set(int(x) for x in cell.strip("{}").split(",")) for cell in row[4:7]]
        rows = [[r[0], r[1], r[2], r[3], "current" if int(r[0]) == cur else "",
                 "X" if int(r[0]) in sets[0] else "", "X" if int(r[0]) in sets[2 - 1] else "", "X" if int(r[0]) in sets[2] else ""] for r in data]
        md_rows("draw%d" % cur, "the frames of the current row at position %d (sid %s, cid %s, grade %s)" % (cur, row[1], row[2], row[3]),
                ["pos", "sid", "cid", "grade", "current row", "ROWS 1 PRECEDING", "GROUPS 1 PRECEDING", "RANGE 0.6 PRECEDING"], rows)
        print("frame sizes at position %d: ROWS %d, GROUPS %d, RANGE %d\n" % (cur, len(sets[0]), len(sets[1]), len(sets[2])))
        if cur == 3:
            for k, kind in enumerate(("rows", "groups", "range")):
                md_rows("%s3" % kind, "the rows of the %s frame of position 3" % kind.upper(), ["pos", "sid", "cid", "grade"], [r[:4] for r in data if int(r[0]) in sets[k]])
    md("groups", "the tie groups of the sorted exams (rows with equal grade are peers)",
       "select dense_rank() over (order by grade) as grp, grade, count(*), string_agg(pos::text, ', ' order by pos) from (%s) t group by grade order by grade" % base,
       ["group", "grade", "rows", "positions"])
    sizes = pg.query("""select pos, sid, cid, grade, count(*) over (order by grade, pos rows between 1 preceding and current row),
        count(*) over (order by grade groups between 1 preceding and current row), count(*) over (order by grade range between 0.6 preceding and current row)
        from (%s) t order by pos""" % base, DB)
    md_rows("sizes", "the size of the three frames for every row", ["pos", "sid", "cid", "grade", "ROWS 1", "GROUPS 1", "RANGE 0.6"], sizes)
    md("running", "running count: frame from the start to the current row",
       """select pos, sid, cid, grade, count(*) over (order by grade, pos rows between unbounded preceding and current row),
          count(*) over (order by grade range between unbounded preceding and current row) from (%s) t order by pos""" % base,
       ["pos", "sid", "cid", "grade", "ROWS (order by grade, sid, cid)", "RANGE (order by grade)"])
    md("default", "sum(grade) over (order by grade): the default frame, next to an explicit ROWS frame (grades up to 2.3)",
       """select pos, sid, cid, grade, sum(grade) over (order by grade), sum(grade) over (order by grade, pos rows between unbounded preceding and current row)
          from (%s) t where grade <= 2.3 order by pos""" % base.replace("where grade is not null", "where grade is not null"),
       ["pos", "sid", "cid", "grade", "sum, default frame", "sum, ROWS"])


def cmd_runningsteps():
    setup()
    md("running", "running total of credits per student, in the order of enrolment term",
       """select e.sid, e.term, c.cid, c.credits, sum(c.credits) over (partition by e.sid order by e.term, c.cid) as running
          from enrolment e join course c using (cid) where e.sid in (1, 3) order by e.sid, e.term, c.cid""", ["sid", "term", "cid", "credits", "running"])
    md("lag", "lag and the change from the previous exam of the same student (in course order)",
       """select sid, cid, grade, lag(grade) over w as prev, grade - lag(grade) over w as change
          from exam where sid in (1, 3) window w as (partition by sid order by cid, attempt) order by sid, cid""", ["sid", "cid", "grade", "prev", "change"])
    md("attempts", "challenge 7: the previous attempt of the same course (partition by sid, cid order by attempt)",
       """select sid, cid, attempt, grade, prev, case when grade < prev then 'improved' else 'not improved' end from (
          select sid, cid, attempt, grade, lag(grade) over (partition by sid, cid order by attempt) prev from exam) t where prev is not null order by sid, cid, attempt""",
       ["sid", "cid", "attempt", "grade", "previous grade", "verdict"])
    md("lead", "lead: the next exam's grade", """select sid, cid, grade, lead(grade) over (partition by sid order by cid, attempt) from exam where sid = 1 order by cid""", ["sid", "cid", "grade", "next"])


def cmd_islandsteps():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query("""create table visit (uid int, day int);
                insert into visit values (1,1),(1,2),(1,3),(1,5),(1,6),(1,9),(2,4),(2,4),(2,5);""", DB)
    md("visit", "visit(uid, day) as stored", "select uid, day from visit order by uid, day", ["uid", "day"])
    md("distinct", "step 1: select distinct uid, day", "select distinct uid, day from visit order by uid, day", ["uid", "day"])
    d = "(select distinct uid, day from visit) v"
    md("rn", "step 2: row_number() over (partition by uid order by day)", "select uid, day, row_number() over (partition by uid order by day) rn from %s order by uid, day" % d, ["uid", "day", "rn"])
    md("diff", "step 3: day - rn", "select uid, day, row_number() over (partition by uid order by day) rn, day - row_number() over (partition by uid order by day) grp from %s order by uid, day" % d,
       ["uid", "day", "rn", "day - rn"])
    t = "(select uid, day, day - row_number() over (partition by uid order by day) as grp from %s) t" % d
    md("islands", "step 4: group by uid, day - rn", "select uid, grp, min(day), max(day), count(*) from %s group by uid, grp order by uid, min(day)" % t,
       ["uid", "day - rn", "first", "last", "days"])
    md("gaps", "gaps: lag(day) and the jump to the day before", "select uid, day, lag(day) over (partition by uid order by day) prev from %s order by uid, day" % d, ["uid", "day", "prev"])
    md("gaps2", "keep the rows where day - prev > 1; the gap is prev + 1 .. day - 1",
       "select uid, prev + 1, day - 1, day - prev from (select uid, day, lag(day) over (partition by uid order by day) prev from %s) t where day - prev > 1 order by uid, prev" % d,
       ["uid", "gap start", "gap end", "day - prev"])
    md("dup", "without DISTINCT, user 2: row_number counts the duplicate", "select uid, day, row_number() over (partition by uid order by day) rn, day - row_number() over (partition by uid order by day) grp from visit where uid = 2 order by day",
       ["uid", "day", "rn", "day - rn"])
    md("dup_islands", "the islands that result (one island split in two)", "select uid, min(day), max(day) from (select uid, day, day - row_number() over (partition by uid order by day) g from visit where uid = 2) t group by uid, g order by 2", ["uid", "first", "last"])
    md("dense", "with dense_rank instead (no DISTINCT): the island is right, but count(*) and count(distinct day) differ",
       """select uid, min(day), max(day), count(*), count(distinct day) from (select uid, day, day - dense_rank() over (partition by uid order by day) g from visit where uid = 2) t group by uid, g order by 2""",
       ["uid", "first", "last", "count(*)", "count(distinct day)"])


def cmd_topnsteps():
    setup()
    md("ranked", "step 1: number the exams inside each course, best grade first (partition by cid order by grade, sid, attempt)",
       """select cid, sid, attempt, grade, row_number() over (partition by cid order by grade, sid, attempt) rn from exam where grade is not null order by cid, rn""",
       ["cid", "sid", "attempt", "grade", "rn"])
    print("a window function in WHERE:")
    err("select cid, sid from exam where row_number() over (partition by cid order by grade) <= 2")
    print()
    md("top2", "step 2: wrap the query and keep rn <= 2", """select cid, sid, grade from (
          select cid, sid, attempt, grade, row_number() over (partition by cid order by grade, sid, attempt) rn from exam where grade is not null) t where rn <= 2 order by cid, rn""", ["cid", "sid", "grade"])
    md("ties", "the three ranking functions on course C1 (grades 1.7, 1.7, 2.3, 2.3)",
       """select sid, grade, row_number() over (order by grade, sid, attempt), rank() over (order by grade), dense_rank() over (order by grade)
          from exam where cid = 'C1' and grade is not null order by grade, sid""", ["sid", "grade", "row_number", "rank", "dense_rank"])
    rows = []
    for fn, n in (("row_number", 1), ("rank", 1), ("row_number", 2), ("rank", 2), ("dense_rank", 2)):
        rows.append(["%s <= %d" % (fn, n), pg.value("select count(*) from (select %s() over (partition by cid order by grade%s) r from exam where grade is not null) t where r <= %d"
                                                   % (fn, ", sid, attempt" if fn == "row_number" else "", n), DB)])
    md_rows("cut", "how many rows (all four courses together) each function keeps", ["filter", "rows returned"], rows)
    md("best", "the best exam per course with rank() <= 1 (ties kept)", """select cid, sid, grade, rk from (
          select cid, sid, grade, rank() over (partition by cid order by grade) as rk from exam where grade is not null) t where rk <= 1 order by cid, sid""", ["cid", "sid", "grade", "rank"])
    q = "select sid, grade from exam where cid = 'C1' and grade is not null order by grade fetch first 1 row with ties"
    md("fetch", q, q + "", ["sid", "grade"])


def cmd_lateralsteps():
    setup()
    md("inner_c1", "the inner query for one course, c.cid = 'C1': order by grade, sid, attempt limit 2",
       "select sid, grade from exam x where x.cid = 'C1' and x.grade is not null order by grade, sid, attempt limit 2", ["sid", "grade"])
    q = """select c.cid, t.sid, t.grade
           from course c cross join lateral (
               select sid, grade from exam x where x.cid = c.cid and x.grade is not null order by grade, sid, attempt limit 2) t
           order by c.cid, t.grade, t.sid"""
    md("cross", "cross join lateral: for every course, run the inner query", q, ["cid", "sid", "grade"])
    q = """select c.cid, t.sid, t.grade
           from course c left join lateral (
               select sid, grade from exam x where x.cid = c.cid and x.grade is not null order by grade, sid, attempt limit 1) t on true
           order by c.cid"""
    md("left", "left join lateral (... limit 1) on true keeps courses without a result", q, ["cid", "sid", "grade"])
    q = """select cid, sid, grade from (select cid, sid, grade, row_number() over (partition by cid order by grade, sid, attempt) rn
             from exam where grade is not null) t where rn <= 2 order by cid, grade, sid"""
    a = pg.query("""select c.cid, t.sid, t.grade from course c cross join lateral (select sid, grade from exam x where x.cid = c.cid and x.grade is not null order by grade, sid, attempt limit 2) t order by 1, 3, 2""", DB)
    print("the window version returns the same rows as the cross join lateral version:", pg.query(q, DB) == a, "(%d rows)" % len(a))


COMMANDS = {k[4:]: v for k, v in globals().items() if k.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
